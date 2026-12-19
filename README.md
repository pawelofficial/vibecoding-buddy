# vibecoding-buddy

Tool for visualizing Python projects.

    python buddy.py your_project

Opens a page in the browser with one tile per file and arrows for imports and
inheritance. The project is only parsed, never run. No dependencies.

    python buddy.py your_project main.py stats
    python buddy.py your_project -m unittest

Also runs `python main.py stats` inside the project folder and shows which functions
called which. **This really runs the program**, including anything it writes or sends.
Click ↗ next to a function or method that ran to open its call tree in a new tab: what called
it above, what it called below, one level at a time.
Recorded calls are numbered in the order they first happened. The number on a file, class or
function is the call that first ran it, so follow the numbers to follow the run.
Tick "Order by run" to line the tiles up in that order, with everything that did not run below.

To record a project that has its own virtualenv, start buddy with that virtualenv's Python.

Not recorded: calls made while files are being imported, and other processes the
program starts.

Folders can be closed into a single tile that keeps the arrows of everything inside.
Big projects start with some folders closed.
Tick "Show only connected tiles" to hide everything a clicked tile is not connected to.

The ↗ on a file opens it in a new tab with what it uses above and what uses it below.
"One level more" goes one step further up and down, and a +3 on a tile expands just that tile.

An arrow from A to B means that B imports A, or inherits from it. A is the file that defines
the name, even when it is imported through an `__init__.py`. Blue arrows of a recorded run go
from the caller to what it calls. An `__init__.py` that only re-exports names is left out.
