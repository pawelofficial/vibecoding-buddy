"""Run a Python program and write down which project functions call which.

Started by buddy.py in its own process:

    python record.py <job file> main.py stats
    python record.py <job file> -m shelter stats

The job file is JSON: {"files": {absolute path: path shown on the map}, "out": result file}.
"""

import ast
import atexit
import inspect
import itertools
import json
import os
import runpy
import sys
import threading
from collections import defaultdict

GENERATOR = inspect.CO_GENERATOR | inspect.CO_COROUTINE | inspect.CO_ASYNC_GENERATOR
COMPREHENSIONS = {"<listcomp>", "<setcomp>", "<dictcomp>", "<genexpr>"}

project_files = {}  # normalized absolute path -> path shown on the map
path_cache = {}     # code.co_filename -> path shown on the map, or None
calls = defaultdict(itertools.count)  # (caller, callee) -> counter; keeps first-call order
state = threading.local()


def project_path(code):
    name = code.co_filename
    if name not in path_cache:
        path_cache[name] = project_files.get(os.path.normcase(os.path.realpath(name)))
    return path_cache[name]


def is_resuming(frame):
    """Generators and coroutines report a call each time they continue; only the first counts."""
    if not frame.f_code.co_flags & GENERATOR:
        return False
    if sys.version_info < (3, 11):
        return frame.f_lasti != -1
    return frame.f_code.co_code[frame.f_lasti + 1] & 3 != 0  # argument of RESUME, 0 = start


def describe(code):
    return project_path(code), code.co_firstlineno, code.co_name, getattr(code, "co_qualname", None)


def find_caller(frame):
    """Nearest project function up the stack, looking through library code."""
    frame = frame.f_back
    while frame:
        code = frame.f_code
        is_body = code.co_flags & inspect.CO_OPTIMIZED or code.co_name == "<module>"
        if is_body and code.co_name not in COMPREHENSIONS and project_path(code):
            return describe(code)
        frame = frame.f_back
    return None


def profile(frame, event, arg):
    if event != "call" and event != "return":
        return
    code = frame.f_code
    if not project_path(code):
        return
    if not code.co_flags & inspect.CO_OPTIMIZED:  # a module or class body, not a function
        if code.co_name == "<module>" and frame.f_globals.get("__name__") != "__main__":
            state.loading = getattr(state, "loading", 0) + (1 if event == "call" else -1)
        return
    if event == "return" or getattr(state, "loading", 0):
        return  # calls made while a file is being imported are set-up, not the run itself
    if code.co_name in COMPREHENSIONS or is_resuming(frame):
        return
    next(calls[find_caller(frame), describe(code)])


def qualified_names(path):
    """(first line, name) -> `Class.method`, for Pythons before 3.11 without co_qualname."""
    names = {}

    def visit(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                line = min([child.lineno] + [d.lineno for d in child.decorator_list])
                names[line, child.name] = prefix + child.name
                inner = "." if isinstance(child, ast.ClassDef) else ".<locals>."
                visit(child, prefix + child.name + inner)
            else:
                visit(child, prefix)

    with open(path, "rb") as fh:
        visit(ast.parse(fh.read()), "")
    return names


def save(out):
    sys.setprofile(None)
    threading.setprofile(None)
    real_paths = {shown: real for real, shown in project_files.items()}
    names = {}

    def label(function):
        if function is None:
            return None
        path, line, name, qualname = function
        if qualname is None:
            if path not in names:
                names[path] = qualified_names(real_paths[path])
            qualname = names[path].get((line, name), name)
        return {"path": path, "name": qualname.replace(".<locals>", "")}

    result = [
        {"from": label(caller), "to": label(callee), "count": next(counter)}
        for (caller, callee), counter in list(calls.items())
    ]
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh)


def main():
    with open(sys.argv[1], encoding="utf-8") as fh:
        job = json.load(fh)
    project_files.update((os.path.normcase(real), shown) for real, shown in job["files"].items())
    sys.argv = sys.argv[2:]
    # atexit runs after sys.exit(), errors and Ctrl+C, and once all threads are done.
    atexit.register(save, job["out"])
    if sys.argv[0] == "-m":
        sys.path[0] = os.getcwd()
        sys.argv = sys.argv[1:]
        start = lambda: runpy.run_module(sys.argv[0], run_name="__main__", alter_sys=True)
    else:
        script = os.path.abspath(sys.argv[0])
        sys.path[0] = os.path.dirname(script)
        start = lambda: runpy.run_path(script, run_name="__main__")
    threading.setprofile(profile)
    sys.setprofile(profile)
    start()


if __name__ == "__main__":
    main()
