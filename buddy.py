"""Draw a Python project as tiles and arrows in the browser.

    python buddy.py your_project                  only parse it, never run it
    python buddy.py your_project main.py stats    also run `python main.py stats` and show the calls
"""

import ast
import json
import os
import signal
import subprocess
import sys
import tempfile
import webbrowser
from pathlib import Path

PYTHON = "Python {}.{}".format(*sys.version_info)
SKIP_DIRS = {"__pycache__", "node_modules", "site-packages", "build", "dist"}


def find_files(root):
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(
            d for d in dirs
            if d not in SKIP_DIRS
            and not d.startswith(".")
            and not Path(folder, d, "pyvenv.cfg").exists()  # virtualenvs
        )
        for name in sorted(files):
            if name.endswith(".py"):
                yield Path(folder, name)


def dotted(node):
    """`a.b.C` as a string, or None if the expression is not a plain dotted name."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        left = dotted(node.value)
        return left and f"{left}.{node.attr}"
    if isinstance(node, ast.Subscript):  # Generic[T] -> Generic
        return dotted(node.value)
    return None


def parse_module(path, base):
    """Collect the classes, functions and imports of one file."""
    parts = list(path.relative_to(base).with_suffix("").parts)
    if parts[0] == "src" and len(parts) > 1:
        parts = parts[1:]
    is_package = parts[-1] == "__init__"
    if is_package and len(parts) > 1:
        parts = parts[:-1]
    module = {
        "name": ".".join(parts),
        "path": path.relative_to(base).as_posix(),
        "classes": [],
        "functions": [],
        "error": None,
        "bindings": {},  # local name -> dotted target, e.g. Dog -> shelter.models.Dog
        "imports": [],   # every dotted target imported
    }
    try:
        tree = ast.parse(path.read_bytes())
    except (SyntaxError, ValueError) as exc:
        module["error"] = f"{PYTHON} cannot read this file: {exc}"
        return module

    functions = (ast.FunctionDef, ast.AsyncFunctionDef)
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            module["classes"].append({
                "name": node.name,
                "bases": [b for b in map(dotted, node.bases) if b],
                "methods": [n.name for n in node.body if isinstance(n, functions)],
            })
        elif isinstance(node, functions):
            module["functions"].append(node.name)

    package = parts if is_package else parts[:-1]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                module["imports"].append(alias.name)
                if alias.asname:
                    module["bindings"][alias.asname] = alias.name
                else:
                    top = alias.name.split(".")[0]
                    module["bindings"][top] = top
        elif isinstance(node, ast.ImportFrom):
            prefix = package[:len(package) - node.level + 1] if node.level else []
            source_name = ".".join(prefix + ([node.module] if node.module else []))
            for alias in node.names:
                if alias.name == "*":
                    module["imports"].append(source_name)
                else:
                    target = f"{source_name}.{alias.name}"
                    module["imports"].append(target)
                    module["bindings"][alias.asname or alias.name] = target
    return module


def resolve(target, modules, seen=()):
    """Find the project module that defines a dotted target, following re-exports.

    `shelter.models.Dog` -> `shelter.models.dog`. None if it is outside the project.
    """
    parts = target.split(".")
    for i in range(len(parts), 0, -1):
        name = ".".join(parts[:i])
        if name in modules:
            break
    else:
        return None
    if i < len(parts) and target not in seen:
        module = modules[name]
        defined = {c["name"] for c in module["classes"]} | set(module["functions"])
        if parts[i] not in defined and parts[i] in module["bindings"]:
            new_target = ".".join([module["bindings"][parts[i]], *parts[i + 1:]])
            return resolve(new_target, modules, (*seen, target)) or name
    return name


def find_edges(modules):
    """One arrow per pair of modules; inheritance wins over a plain import."""
    edges = {}
    for name, module in modules.items():
        for target in module["imports"]:
            edges[name, resolve(target, modules)] = "import"
        for cls in module["classes"]:
            for base in cls["bases"]:
                first, _, rest = base.partition(".")
                if first in module["bindings"]:
                    target = module["bindings"][first] + (f".{rest}" if rest else "")
                    edges[name, resolve(target, modules)] = "inherit"
    return [
        {"from": a, "to": b, "kind": kind}
        for (a, b), kind in edges.items() if b and a != b
    ]


def analyze(root):
    root = Path(root).resolve()
    base = root
    while (base / "__init__.py").exists():  # given a package: names start at its parent
        base = base.parent
    modules = {}
    for path in find_files(root):
        module = parse_module(path, base)
        modules[module["name"]] = module
    edges = find_edges(modules)

    # Arrows already point past re-exports, so an __init__.py that defines nothing
    # and that no arrow points to would only be clutter.
    used = {edge["to"] for edge in edges}
    for name, module in list(modules.items()):
        if (module["path"].endswith("__init__.py") and name not in used
                and not (module["classes"] or module["functions"] or module["error"])):
            del modules[name]
    edges = [edge for edge in edges if edge["from"] in modules]

    for module in modules.values():
        del module["imports"], module["bindings"]
    return {"project": root.name, "base": base, "modules": list(modules.values()), "edges": edges}


def record(root, graph, command):
    """Run `python <command>` inside the project and return the calls it made."""
    if command[0] != "-m" and not Path(root, command[0]).is_file():
        sys.exit(f"no file {command[0]} in {root}")
    if command == ["-m"]:
        sys.exit("-m needs a module name")
    with tempfile.TemporaryDirectory() as tmp:
        job, out = Path(tmp, "job.json"), Path(tmp, "calls.json")
        files = {str(graph["base"] / m["path"]): m["path"] for m in graph["modules"]}
        job.write_text(json.dumps({"files": files, "out": str(out)}), encoding="utf-8")
        print(f"running in {root}: python {' '.join(command)}", flush=True)
        # Ctrl+C should stop the program, not buddy, so that long-running programs can be recorded.
        previous = signal.signal(signal.SIGINT, lambda *_: None)
        try:
            recorder = Path(__file__).resolve().with_name("record.py")
            exit_code = subprocess.run([sys.executable, str(recorder), str(job), *command], cwd=root).returncode
        finally:
            signal.signal(signal.SIGINT, previous)
        if not out.exists():
            sys.exit(f"the program ended without a recording (exit code {exit_code})")
        calls = json.loads(out.read_text(encoding="utf-8"))
    print(f"exit code {exit_code}, {len(calls)} different calls recorded")
    if exit_code and not calls:
        print(f"The program failed before any function ran, see the error above. It was run with {PYTHON}.")
    return {"command": "python " + " ".join(command), "python": PYTHON, "exit_code": exit_code, "calls": calls}


def main():
    if len(sys.argv) < 2 or not Path(sys.argv[1]).is_dir():
        sys.exit("usage: python buddy.py <project folder> [script.py or -m module, with its arguments]")
    graph = analyze(sys.argv[1])
    if not graph["modules"]:
        sys.exit(f"no Python files found in {sys.argv[1]}")
    graph["run"] = record(sys.argv[1], graph, sys.argv[2:]) if len(sys.argv) > 2 else None
    del graph["base"]
    template = Path(__file__).with_name("template.html").read_text(encoding="utf-8")
    data = json.dumps(graph).replace("<", "\\u003c")  # safe inside <script>
    out = Path(tempfile.gettempdir(), f"buddy_{graph['project']}.html")
    out.write_text(template.replace("__GRAPH__", data), encoding="utf-8")
    print(f"{len(graph['modules'])} files, {len(graph['edges'])} arrows -> {out}")
    webbrowser.open(out.as_uri())


if __name__ == "__main__":
    main()
