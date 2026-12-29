"""The test runner itself (review: platform.md, PLAT-9). The "test files" here are stand-ins: small commands."""
import os
import time

import run
from drive import workdir, write

PYTHON = "/usr/bin/python3"


def stand_in(name: str, code: str) -> tuple:
    return name, [PYTHON, "-I", "-c", code]


def passing(name: str, before: str = "") -> tuple:
    return stand_in(name, f"{before}\nprint('PASS {name}::test_a')\nprint('{name}: 1 passed, 0 failed')")


def test_files_run_at_the_same_time():
    commands = [passing(f"test_{i}", "import time; time.sleep(1.5)") for i in range(4)]
    started = time.time()
    status, output = run_captured(commands, jobs=4)
    took = time.time() - started

    assert status == 0, output
    assert took < 4.5, took
    assert "4 passed, 0 failed" in output, output


def test_workers_are_capped():
    commands = [passing(f"test_{i}", "import time; time.sleep(0.7)") for i in range(4)]
    started = time.time()
    status, output = run_captured(commands, jobs=2)

    assert status == 0, output
    assert time.time() - started >= 1.4, "more than two at once"
    assert 1 <= run.workers(3) <= 3 and run.workers(1000) <= (run.os.cpu_count() or 1)


def test_output_of_each_file_stays_together():
    noisy = "import time\nfor i in range(5):\n    print('{0} line', flush=True)\n    time.sleep(0.1)"
    status, output = run_captured([passing(n, noisy.format(n)) for n in ("test_x", "test_y")], jobs=2)
    lines = [line.split()[0] for line in output.splitlines() if line.endswith(" line")]

    assert status == 0, output
    assert lines in (["test_x"] * 5 + ["test_y"] * 5, ["test_y"] * 5 + ["test_x"] * 5), lines


def test_a_failure_or_a_crash_gives_a_non_zero_exit_status():
    bad = {
        "failed": stand_in("test_bad", "import sys\nprint('test_bad: 0 passed, 1 failed')\nsys.exit(1)"),
        "raised": stand_in("test_bad", "raise RuntimeError('boom')"),
        "killed": stand_in("test_bad", "import os, signal\nos.kill(os.getpid(), signal.SIGKILL)"),
        # gone before the last test, as if nothing had happened
        "vanished": stand_in("test_bad", "import os\nprint('PASS test_bad::test_a', flush=True)\nos._exit(0)"),
        "not found": ("test_bad", ["/no/such/program"]),
    }

    for case, command in bad.items():
        status, output = run_captured([passing("test_good"), command], jobs=2)
        assert status == 1, (case, output)
        assert "PASS test_good::test_a" in output and "test_bad" in output.splitlines()[-1], (case, output)


def test_an_interrupt_stops_the_running_files():
    # <C-c> reaches the runner only: the sandboxes have a session of their own
    folder = workdir("runner")
    later = os.path.join(folder, "still-running")
    commands = [passing("test_first"),
                stand_in("test_slow", f"import time; time.sleep(5); open({later!r}, 'w').close()")]

    def interrupt(text):
        raise KeyboardInterrupt

    started = time.time()
    try:
        run.run_all(commands, 2, interrupt)
    except KeyboardInterrupt:
        pass

    assert time.time() - started < 4, "waited for the other file"
    time.sleep(5)
    assert not os.path.exists(later), "the other file went on"


def test_a_hung_file_is_killed_and_reported_as_a_failure():
    folder = workdir("runner")
    later = os.path.join(folder, "still-running")
    hung = stand_in("test_hung", f"import time; print('PASS test_hung::test_a', flush=True); time.sleep(30); "
                                 f"open({later!r}, 'w').close()")
    started = time.time()
    status, output = run_captured([passing("test_good"), hung], jobs=2, timeout=2)

    assert time.time() - started < 15, "waited for the hung file"
    assert status == 1, output
    assert "PASS test_good::test_a" in output, output
    assert "timed out after 2 s" in output and "test_hung" in output.splitlines()[-1], output
    assert "not successful: test_hung" in output, output


def test_a_file_within_the_time_limit_is_not_touched():
    status, output = run_captured([passing("test_slowish", "import time; time.sleep(1)")], jobs=1, timeout=20)
    assert status == 0 and "timed out" not in output, output


def test_files_which_walk_the_hostile_names_run_in_shards():
    folder = workdir("runner")
    walking = write(os.path.join(folder, "test_walks.py"), "from hostile import SHAPES\n")
    other = write(os.path.join(folder, "test_other.py"), "def test_a():\n    pass\n")

    assert run.shards_of(walking) == run.SHARDS > 1 and run.shards_of(other) == 1
    assert run.label_of(walking, (1, 3)) == "test_walks[2/3]" and run.label_of(other) == "test_other"
    # every shape is in exactly one shard
    import hostile
    names = []
    for index in range(run.SHARDS):
        os.environ["NVIM_TEST_SHARD"] = f"{index}/{run.SHARDS}"
        import importlib
        names += list(importlib.reload(hostile).SHAPES)
    os.environ["NVIM_TEST_SHARD"] = "0/1"
    importlib.reload(hostile)
    assert sorted(names) == sorted(hostile.ALL_SHAPES), names


def test_the_tests_of_plugins_in_the_repository_are_run_too():
    found = run.test_files()

    assert os.path.join(run.REPO, "local", "javaide.nvim", "tests", "test_java_debug.py") in found, found
    assert os.path.join(run.REPO, "tests", "test_core.py") in found, found
    # the name of a file is its name in the output
    assert len({run.label_of(path) for path in found}) == len(found), found


def run_captured(commands: list, jobs: int, timeout: float = 60) -> tuple:
    printed = []
    status = run.run_all(commands, jobs, printed.append, timeout)
    return status, "\n".join(printed)
