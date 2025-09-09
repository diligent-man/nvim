import sys

from typing import Callable

from os import (
    listdir,
    symlink,
    makedirs,

)


def list_dir(path: str) -> None:
    for obj in listdir(path):
        print(obj)


def make_dirs(name: str, mode: int = 0x777, exist_ok: bool = True) -> None:
    makedirs(name, mode, exist_ok)


def make_symlink(src: str, dst: str, target_is_directory: bool = False) -> None:
    symlink(src, dst, target_is_directory)


if __name__ == "__main__":
    fn: Callable = globals()[sys.argv[1]]

    if len(sys.argv) > 2:
        fn(*sys.argv[2:])
    else:
        fn()
