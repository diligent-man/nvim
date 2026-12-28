"""Running, testing and debugging Java code (lua/plugins/java/JavaRunner.lua and DebugSession.lua), with the real jdtls,
java-debug-adapter and java-test. A program writes a marker file: the proof that it ran."""
import contextlib
import os
import subprocess
import time

from drive import Nvim, workdir
from java_helpers import java_project, junit_jars, starting_jdtls, wait_ready

MAIN = """public class Main {
    public static void main(String[] args) throws Exception {
        int value = 1;
        value += 1;
        System.out.println("HELLO-" + value);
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
    """In the window of the Java file, whichever window a program opened. No Esc first: a key which follows a launch
    must reach the editor as a command."""
    assert nvim.lua("return vim.api.nvim_get_mode().mode") == "n"
    nvim.lua(f"""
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


def output_shown(nvim: Nvim, text: str, timeout: float = 30):
    """Until a window shows the program's terminal with this in it."""
    nvim.wait_for(f"""return vim.iter(vim.api.nvim_tabpage_list_wins(0)):any(function(win)
        local buf = vim.api.nvim_win_get_buf(win)
        return vim.bo[buf].buftype == "terminal"
            and table.concat(vim.api.nvim_buf_get_lines(buf, 0, -1, false), "\\n"):find("{text}", 1, true) ~= nil
    end)""", timeout)


BUFFER = "return vim.api.nvim_buf_get_lines(vim.fn.bufnr('Main.java'), 0, -1, false)"


@contextlib.contextmanager
def java_editor(name: str, files: dict, open_file: str, jars: tuple = ()):
    with Nvim(open_file, cwd=java_project(name, files, jars)) as nvim:
        wait_ready(nvim)
        yield nvim


def test_run_main():
    marker = os.path.join(workdir("run-main"), "ran")

    with java_editor("java-run-main", {"Main.java": MAIN % marker}, "Main.java") as nvim:
        press_at(nvim, 4, " db")
        source = nvim.lua(BUFFER)
        press_at(nvim, 4, " jr")
        nvim.wait_for(f"return vim.uv.fs_stat([==[{marker}]==]) ~= nil", 60)  # the breakpoint did not stop it
        session_ended(nvim)
        output_shown(nvim, "HELLO-2")
        assert nvim.lua("return vim.api.nvim_get_mode().mode") == "n"
        assert nvim.lua("return vim.bo.filetype") == "java" and nvim.lua(BUFFER) == source


def test_breakpoint_stops_and_steps():
    marker = os.path.join(workdir("debug-main"), "ran")

    with java_editor("java-debug-main", {"Main.java": MAIN % marker}, "Main.java") as nvim:
        source = nvim.lua(BUFFER)
        press_at(nvim, 4, " db")
        press_at(nvim, 4, " dc")
        stopped_at(nvim, 4)
        time.sleep(2)  # the program's terminal opens
        nvim.send(" dn")  # as typed, right after: not into the source
        stopped_at(nvim, 5)
        assert not os.path.exists(marker) and nvim.lua(BUFFER) == source

        press_at(nvim, 5, " du")
        nvim.wait_for("""return vim.iter(vim.api.nvim_tabpage_list_wins(0)):any(function(win)
            return vim.bo[vim.api.nvim_win_get_buf(win)].filetype:find("^dap%-view") ~= nil
        end)""", 20)
        press_at(nvim, 5, " dt")
        session_ended(nvim)

        # without a session the panel has nothing to start
        nvim.lua("""
            for _, win in ipairs(vim.api.nvim_tabpage_list_wins(0)) do
                if vim.bo[vim.api.nvim_win_get_buf(win)].filetype:find("^dap%-view") then
                    vim.api.nvim_set_current_win(win)
                    return
                end
            end
        """)
        nvim.send(" dc", wait=2)
        assert "start debugging from a Java file" in nvim.messages(), nvim.messages()


STEPS = """public class Main {
    public static void main(String[] args) {
        for (int i = 0; i < 3; i++) {
            twice(i);
        }
    }

    static int twice(int v) {
        return v * 2;
    }
}
"""


def test_step_into_and_out_of_a_conditional_breakpoint():
    with java_editor("java-steps", {"Main.java": STEPS}, "Main.java") as nvim:
        press_at(nvim, 4, " dB")
        nvim.send("\x03", wait=1)  # <C-c> at the prompt
        assert "stack traceback" not in nvim.messages(), nvim.messages()
        press_at(nvim, 4, " dB")
        nvim.send("i == 2\r")
        press_at(nvim, 4, " dc")
        stopped_at(nvim, 4)
        press_at(nvim, 4, " di")
        stopped_at(nvim, 9)
        press_at(nvim, 4, " do")
        stopped_at(nvim, 4)
        press_at(nvim, 4, " dc")
        session_ended(nvim)  # without the condition it would stop two more times


def test_unsaved_changes_are_not_run():
    marker = os.path.join(workdir("unsaved"), "ran")

    with java_editor("java-unsaved", {"Main.java": MAIN % marker}, "Main.java") as nvim:
        nvim.lua("vim.api.nvim_buf_set_lines(0, 2, 3, false, { '        int value = 5;' })")
        for key in ("jr", "jt", "dc"):
            nvim.lua("vim.cmd('messages clear')")
            press_at(nvim, 3, " " + key, wait=3)
            assert "not saved: Main.java" in nvim.messages(), (key, nvim.messages())
        assert not os.path.exists(marker)

        nvim.send(":w\r", wait=2)
        press_at(nvim, 3, " jr")
        output_shown(nvim, "HELLO-6", 60)


def test_main_classes_are_listed_by_name_and_asked_for_once():
    with Nvim(cwd=workdir("java-runner"), settle=2) as nvim:
        result = nvim.lua("""
            local asked, offered, said = {}, {}, {}
            local runner = require("plugins.java.JavaRunner").JavaRunner.new({
                jdtls_dap = function()
                    return { fetch_main_configs = function(_, callback) table.insert(asked, callback) end }
                end,
                dap = function() return { run = function() end } end,
                pick = function()
                    return { pick_if_many = function(configs)
                        table.insert(offered, vim.tbl_map(function(c) return c.name end, configs))
                    end }
                end,
                readiness = { check = function() return true end },
                client = function() return { id = 1, attached_buffers = {} } end,
                notify = function(message) table.insert(said, message) end,
            })
            runner:main()
            runner:main() -- while the server is looking
            local first = #asked
            asked[1]({ { name = "c" }, { name = "a" }, { name = "b" } })
            runner:main()
            return { first = first, then_ = #asked, offered = offered, said = said }
        """)

    assert result["first"] == 1 and result["then_"] == 2 and result["offered"] == [["a", "b", "c"]], result
    assert result["said"] == ["still looking for main classes"], result


def test_each_lookup_of_main_classes_has_its_own_timer():
    with Nvim(cwd=workdir("java-lookups"), settle=2) as nvim:
        started = nvim.lua("""
            local asked = {}
            local runner = require("plugins.java.JavaRunner").JavaRunner.new({
                jdtls_dap = function()
                    return { fetch_main_configs = function(_, callback) table.insert(asked, callback) end }
                end,
                dap = function() end,
                pick = function() return { pick_if_many = function() end } end,
                readiness = { check = function() return true end },
                client = function() return { id = 1, attached_buffers = {} } end,
                notify = function() end,
            })
            runner.GIVE_UP_MS = 600
            runner:main()
            asked[1]({ { name = "a" } }) -- answered at once
            vim.wait(400)
            runner:main() -- never answered
            vim.wait(400) -- the first one's time is up, not the second's
            runner:main()
            local lookups = #asked
            runner.GIVE_UP_MS = 60000
            vim.wait(400) -- the second is given up
            runner:main()
            asked[2]({ { name = "a" } }) -- and answers after all, while the third is out
            runner:main()
            return { lookups, #asked }
        """)

    assert started == [2, 3], started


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
        both = f"return vim.uv.fs_stat([==[{first}]==]) ~= nil and vim.uv.fs_stat([==[{second}]==]) ~= nil"
        nvim.wait_for(both, 90)
        session_ended(nvim)

        os.remove(first), os.remove(second)
        press_at(nvim, 6, " db")
        press_at(nvim, 3, " jD")
        stopped_at(nvim, 6)
        press_at(nvim, 6, " dc")
        nvim.wait_for(both, 90)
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
