"""Running, testing and debugging Java code (lua/plugins/java/JavaRunner.lua and DebugSession.lua), with the real jdtls,
java-debug-adapter and java-test. A program writes a marker file: the proof that it ran."""
import contextlib
import os
import subprocess

from drive import Nvim, workdir
from java_helpers import java_project, junit_jars, starting_jdtls, wait_ready

MAIN = """public class Main {
    public static void main(String[] args) throws Exception {
        int value = 1;
        value += 1;
        java.nio.file.Files.writeString(java.nio.file.Path.of("%s"), "main " + value);
    }
}
"""

TESTS = """import org.junit.jupiter.api.Test;

class MainTest {
    @Test
    void first() throws Exception {
        java.nio.file.Files.writeString(java.nio.file.Path.of("%s"), "x");
    }

    @Test
    void second() throws Exception {
        java.nio.file.Files.writeString(java.nio.file.Path.of("%s"), "x");
    }
}
"""

SESSION_LINE = """
    local session = require("dap").session()
    return session and session.stopped_thread_id and session.current_frame and session.current_frame.line
"""


def stopped_at(nvim: Nvim, line: int, timeout: float = 60):
    nvim.wait_for(f"return (function() {SESSION_LINE} end)() == {line}", timeout)


SAID = "vim.api.nvim_exec2('messages', { output = true }).output"


def session_ended(nvim: Nvim):
    nvim.wait_for("return require('dap').session() == nil", 60)


def press_at(nvim: Nvim, line: int, keys: str, wait: float = 1):
    """From normal mode in the window of the Java file, whichever window a program opened."""
    nvim.lua(f"""
        vim.cmd("stopinsert")
        for _, win in ipairs(vim.api.nvim_tabpage_list_wins(0)) do
            if vim.api.nvim_buf_get_name(vim.api.nvim_win_get_buf(win)):find("Main%w*%.java$") then
                vim.api.nvim_set_current_win(win)
                vim.api.nvim_win_set_cursor(0, {{ {line}, 8 }})
                return
            end
        end
        error("no window shows the Java file")
    """)
    nvim.send(keys, wait=wait)


@contextlib.contextmanager
def java_editor(name: str, files: dict, open_file: str, jars: tuple = ()):
    with Nvim(open_file, cwd=java_project(name, files, jars)) as nvim:
        wait_ready(nvim)
        yield nvim


def test_run_main():
    marker = os.path.join(workdir("run-main"), "ran")

    with java_editor("java-run-main", {"Main.java": MAIN % marker}, "Main.java") as nvim:
        press_at(nvim, 4, " db")
        press_at(nvim, 4, " jr")
        nvim.wait_for(f"return vim.uv.fs_stat([==[{marker}]==]) ~= nil", 60)  # the breakpoint did not stop it
        session_ended(nvim)


def test_breakpoint_stops_and_steps():
    marker = os.path.join(workdir("debug-main"), "ran")

    with java_editor("java-debug-main", {"Main.java": MAIN % marker}, "Main.java") as nvim:
        press_at(nvim, 4, " db")
        press_at(nvim, 4, " dc")
        stopped_at(nvim, 4)
        press_at(nvim, 4, " dn")
        stopped_at(nvim, 5)
        assert not os.path.exists(marker)

        press_at(nvim, 5, " du")
        nvim.wait_for("""return vim.iter(vim.api.nvim_tabpage_list_wins(0)):any(function(win)
            return vim.bo[vim.api.nvim_win_get_buf(win)].filetype:find("^dap%-view") ~= nil
        end)""", 20)
        press_at(nvim, 5, " dt")
        session_ended(nvim)


def test_run_and_debug_a_test_method():
    folder = workdir("test-method")
    first, second = os.path.join(folder, "first"), os.path.join(folder, "second")
    files = {"MainTest.java": TESTS % (first, second)}

    with java_editor("java-test-method", files, "MainTest.java", junit_jars()) as nvim:
        press_at(nvim, 6, " jt")
        nvim.wait_for(f"return vim.uv.fs_stat([==[{first}]==]) ~= nil", 90)
        session_ended(nvim)
        assert not os.path.exists(second)

        os.remove(first)
        press_at(nvim, 6, " db")
        press_at(nvim, 6, " jd")
        stopped_at(nvim, 6)
        assert not os.path.exists(first)
        press_at(nvim, 6, " dc")
        session_ended(nvim)
        assert os.path.exists(first) and not os.path.exists(second)


def test_run_a_test_class():
    folder = workdir("test-class")
    first, second = os.path.join(folder, "first"), os.path.join(folder, "second")
    files = {"MainTest.java": TESTS % (first, second)}

    with java_editor("java-test-class", files, "MainTest.java", junit_jars()) as nvim:
        press_at(nvim, 3, " jT")
        nvim.wait_for(f"return vim.uv.fs_stat([==[{first}]==]) ~= nil and vim.uv.fs_stat([==[{second}]==]) ~= nil", 90)
        session_ended(nvim)


def test_attach():
    marker = os.path.join(workdir("attach"), "ran")
    project = java_project("java-attach", {"Main.java": MAIN % marker})
    program = subprocess.Popen(
        ["java", "-agentlib:jdwp=transport=dt_socket,server=y,suspend=y,address=127.0.0.1:5005", "Main.java"],
        cwd=project, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    try:
        with Nvim("Main.java", cwd=project) as nvim:
            wait_ready(nvim)
            assert not os.path.exists(marker)  # it waits for a debugger
            press_at(nvim, 4, " da")
            nvim.wait_for(f"return vim.uv.fs_stat([==[{marker}]==]) ~= nil", 60)
            assert "stack traceback" not in nvim.messages(), nvim.messages()
    finally:
        program.kill()
        program.wait()


def test_nothing_to_run():
    source = "public class Main {\n    static int one() {\n        return 1;\n    }\n}\n"

    with java_editor("java-nothing", {"Main.java": source}, "Main.java", junit_jars()) as nvim:
        press_at(nvim, 3, " jr")
        nvim.wait_for(f"return {SAID}:find('No main class found', 1, true) ~= nil", 60)
        before = len(nvim.messages())
        press_at(nvim, 3, " jt")
        nvim.wait_for(f"return #{SAID} > {before}", 60)
        assert "stack traceback" not in nvim.messages(), nvim.messages()


def test_keys_while_starting():
    with starting_jdtls(), Nvim("Main.java", cwd=java_project("java-starting", {"Main.java": MAIN % "x"})) as nvim:
        nvim.wait_for("return vim.fn.maparg(vim.g.mapleader .. 'jr', 'n') ~= ''", 30)
        for key in ("jr", "jt", "jT", "jd", "jD", "dc"):
            nvim.lua("vim.cmd('messages clear')")
            press_at(nvim, 3, " " + key, wait=1)
            said = nvim.messages()
            assert "still starting" in said and "stack traceback" not in said, (key, said)
