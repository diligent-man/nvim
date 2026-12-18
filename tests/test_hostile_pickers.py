"""Names of folders are data, never commands: the project picker (review: TEL-7).

The payloads and helpers are in hostile.py.
"""
import os

from drive import HOME, Nvim, git, workdir
from hostile import _markers, SHAPES, Trap, assert_nothing_ran, select, cwd


# TEL-7: the project picker --------------------------------------------------------------------------------------------
def project_route(keys: str, settle: float = 4):
    """Open each hostile project from the picker with the keys, and check where it left the editor."""
    traps = [Trap(shape, os.path.join(HOME, "src", f"projects-{next(_markers)}")) for shape in SHAPES]
    for trap in traps:
        git(trap.folder(), "init", "-q")

    results = []
    for trap in traps:
        with Nvim(cwd=workdir("picker"), settle=settle) as nvim:
            nvim.send(" fp", 3)
            select(nvim, trap.path)
            nvim.send(keys, 3)
            results.append((trap, cwd(nvim), nvim.messages()))

    assert_nothing_ran(traps)
    for trap, folder, messages in results:
        assert folder == trap.path, (trap.shape, folder, messages)


def test_project_picker_enter():
    project_route("\r")


def test_project_picker_browse_files():
    project_route("\x02")  # <C-b>


def test_project_picker_recent_files():
    project_route("\x10")  # <C-p>


def test_project_picker_search_in_files():
    project_route("\x13")  # <C-s>


def test_project_picker_open_in_tab():
    # <C-t>: telescope's own "open in a new tab", which edits the folder
    traps = [Trap(shape, os.path.join(HOME, "src", f"projects-{next(_markers)}")) for shape in SHAPES]
    for trap in traps:
        git(trap.folder(), "init", "-q")

    for trap in traps:
        with Nvim(cwd=workdir("picker"), settle=4) as nvim:
            nvim.send(" fp", 3)
            select(nvim, trap.path)
            nvim.send("\x14", 3)

    assert_nothing_ran(traps)
