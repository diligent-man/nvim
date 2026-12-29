#!/usr/bin/env python3
"""Run the tests: python3 tests/run.py [-j N] [-t SECONDS] [file...]

Every tests/test_*.py file, those of the plugins in the repository (local/*/tests) too, or each given file, is run in
its own sandbox (see sandbox.sh); its test_*
functions run in the order they are defined. A file which walks the hostile names of hostile.SHAPES runs in
SHARDS sandboxes at once, each with a part of the names (the tests which don't use them run in each one).
Up to N sandboxes run at the same time (default: one per CPU); the output of a file is printed in one piece
when it is done. The exit code is not 0 when a test fails or a file does not get to its end. A file which runs
longer than the time limit (-t, 20 minutes by default) is killed and counts as a failure, so a hung test cannot
hold the run.
"""
import argparse
import glob
import importlib.util
import os
import re
import subprocess
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed

TESTS = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(TESTS)
FILE_TIMEOUT = 20 * 60  # seconds for one file: the slowest takes about eight minutes
SHARDS = 3  # parts of the files which walk the hostile names


def label_of(path: str, shard: tuple = (0, 1)) -> str:
    """The name of a test file in the output: with "[2/3]" behind it when it is one of several shards."""
    name = os.path.splitext(os.path.basename(path))[0]
    return name if shard[1] == 1 else f"{name}[{shard[0] + 1}/{shard[1]}]"


def shards_of(path: str) -> int:
    """How many sandboxes a file is split over: a file which walks the hostile names (hostile.SHAPES) gets one
    shard of them in each, which are many editors to start."""
    with open(path) as file:
        walks = re.search(r"^from hostile import .*\b(SHAPES|TYPED_SHAPES|without)\b", file.read(), re.M)
        return SHARDS if walks else 1


def run_inside(path: str, shard: tuple = (0, 1)) -> int:
    """Run the test_* functions of one file. Only called inside the sandbox."""
    sys.path.insert(0, TESTS)
    sys.path.insert(1, os.path.dirname(os.path.abspath(path)))  # the helpers beside a plugin's tests
    os.environ["NVIM_TEST_SHARD"] = f"{shard[0]}/{shard[1]}"  # read by hostile.py when it is imported
    name = label_of(path, shard)
    spec = importlib.util.spec_from_file_location(os.path.splitext(os.path.basename(path))[0], path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    tests = [(key, value) for key, value in vars(module).items() if key.startswith("test_") and callable(value)]
    failed = 0

    for key, test in tests:
        try:
            test()
            print(f"PASS {name}::{key}", flush=True)
        except Exception:
            failed += 1
            print(f"FAIL {name}::{key}\n{traceback.format_exc()}", flush=True)

    print(f"{name}: {len(tests) - failed} passed, {failed} failed", flush=True)
    return 1 if failed or not tests else 0


def test_files() -> list:
    """The test files of the config and of the plugins which are part of it."""
    folders = [TESTS, *sorted(glob.glob(os.path.join(REPO, "local", "*", "tests")))]
    return [os.path.join(folder, name) for folder in folders for name in sorted(os.listdir(folder))
            if name.startswith("test_") and name.endswith(".py")]


def workers(files: int, jobs: int = None) -> int:
    """How many files run at once. A test mostly waits for its editor, so one file per CPU is fine."""
    return max(1, min(files, jobs or os.cpu_count() or 1))


def run_one(command: list, processes: set, timeout: float = None) -> tuple:
    """Exit status, output and duration of the command of one file. After the timeout (seconds) it is killed."""
    started = time.time()
    try:
        with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, errors="replace") as process:
            processes.add(process)
            try:
                output = process.communicate(timeout=timeout)[0]
            except subprocess.TimeoutExpired:
                # The sandbox is a session and a process namespace of its own: with it gone, so is what runs in it
                process.kill()
                output = (process.communicate()[0] or "") + f"\ntimed out after {timeout:.0f} s: killed\n"
        status = process.returncode
    except OSError as error:
        status, output = 1, f"{error}\n"
    return status, output, time.time() - started


def run_all(commands: list, jobs: int = None, out=print, timeout: float = FILE_TIMEOUT) -> int:
    """Run (name, command) pairs in parallel, print each one's output in one piece, and sum up. A file which takes
    longer than the timeout (seconds) is killed and counts as not successful."""
    passed = failed = 0
    broken = []  # files which failed, crashed or stopped early
    processes = set()

    with ThreadPoolExecutor(max_workers=workers(len(commands), jobs)) as pool:
        running = {pool.submit(run_one, command, processes, timeout): name for name, command in commands}
        try:
            for future in as_completed(running):
                name = running[future]
                status, output, seconds = future.result()
                summary = re.search(rf"^{re.escape(name)}: (\d+) passed, (\d+) failed$", output, re.MULTILINE)
                passed += len(re.findall(rf"^PASS {re.escape(name)}::", output, re.MULTILINE))
                failed += len(re.findall(rf"^FAIL {re.escape(name)}::", output, re.MULTILINE))
                if status != 0 or not summary:
                    broken.append(name)
                end = "" if summary else f"{name}: did not finish (exit status {status})\n"
                out(f"{output}{end}[{name}: {seconds:.0f} s]")
        except BaseException:
            # <C-c>: a sandbox is a session of its own and does not get it
            pool.shutdown(wait=False, cancel_futures=True)
            for process in list(processes):
                process.kill()
            raise

    result = f"{passed} passed, {failed} failed"
    out(result + (f"; not successful: {', '.join(sorted(broken))}" if broken else ""))
    return 1 if broken else 0


def main(argv: list) -> int:
    if argv[:1] == ["--inside"]:
        index, count = (argv[2] if len(argv) > 2 else "0/1").split("/")
        return run_inside(argv[1], (int(index), int(count)))

    parser = argparse.ArgumentParser(description="Run the tests, each file in its own sandbox.")
    parser.add_argument("-j", "--jobs", type=int, help="files run at the same time (default: one per CPU)")
    parser.add_argument("-t", "--timeout", type=float, default=FILE_TIMEOUT,
                        help="seconds a file may take before it is killed (default: %(default)s)")
    parser.add_argument("files", nargs="*")
    args = parser.parse_args(argv)

    files = [os.path.abspath(f) for f in args.files] or test_files()
    # In the sandbox the repository is always mounted at ~/.config/nvim
    mounted = os.path.join(os.environ["HOME"], ".config", "nvim")
    commands = []

    for path in files:
        count = shards_of(path)
        for index in range(count):
            commands.append((label_of(path, (index, count)), [
                os.path.join(TESTS, "sandbox.sh"), "/usr/bin/python3", "-I", "-B",
                os.path.join(mounted, "tests", "run.py"),
                "--inside", os.path.join(mounted, os.path.relpath(path, REPO)), f"{index}/{count}",
            ]))

    started = time.time()
    status = run_all(commands, args.jobs, lambda text: print(text, flush=True), args.timeout)
    print(f"wall time: {time.time() - started:.0f} s", flush=True)
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
