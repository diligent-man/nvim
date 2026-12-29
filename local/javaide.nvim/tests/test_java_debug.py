"""Running, testing and debugging Java code (local/javaide.nvim/lua/javaide/run/JavaRunner.lua and run/DebugSession.lua), with the real jdtls,
java-debug-adapter and java-test. A program writes a marker file: the proof that it ran."""
import contextlib
import json
import os
import re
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


# A runner between a server which answers from a table and a debugger which only notes what it is given
RUNNER = """
    _G.asked, _G.offered, _G.ran, _G.said, _G.answers = {}, {}, {}, {}, {}
    local client = { id = 1, attached_buffers = {}, config = { root_dir = "/p" },
        request = function(_, _, params, handler)
            table.insert(_G.asked, params.command)
            local answer = _G.answers[params.command]
            handler(answer.error, answer.result)
        end }
    vim.api.nvim_buf_set_name(0, "/p/src/A.java")
    _G.runner = require("javaide.run.JavaRunner").JavaRunner.new({
        jdtls_dap = function() end,
        dap = function() return { run = function(config) table.insert(_G.ran, config) end } end,
        pick = function()
            return { pick_if_many = function(mains, _, label, done)
                table.insert(_G.offered, vim.tbl_map(label, mains))
                done(mains[#mains])
            end }
        end,
        readiness = { check = function() return true end },
        client = function() return client end,
        notify = function(message) table.insert(_G.said, message) end,
        warn = function(message) table.insert(_G.said, "warning: " .. message) end,
    })
"""


def test_only_the_main_class_of_the_file_is_run():
    with Nvim(cwd=workdir("java-runner"), settle=2) as nvim:
        nvim.lua(RUNNER)
        result = nvim.lua("""
            local function main(class, file)
                return { mainClass = class, projectName = "one", filePath = "/p/src/" .. file }
            end
            local function has(...)
                _G.answers["vscode.java.resolveMainClass"] = { result = { ... } }
            end
            _G.answers["vscode.java.checkProjectSettings"] = { result = false }
            has(main("p.Other", "Other.java"), main("p.A", "A.java"))
            _G.runner:main()
            _G.answers["vscode.java.checkProjectSettings"] = { result = true }
            _G.runner:main(true)
            has(main("p.A", "A.java"), main("p.Other", "Other.java"), main("p.A$Inner", "A.java"))
            _G.runner:main()
            has(main("p.Other", "Other.java"))
            _G.runner:main()
            _G.answers["vscode.java.resolveMainClass"] = { error = { message = "boom" } }
            _G.runner:main()
            return { asked = _G.asked, offered = _G.offered, ran = _G.ran, said = _G.said }
        """)

    launch = {"type": "java", "request": "launch", "name": "p.A", "mainClass": "p.A", "projectName": "one",
              "cwd": "/p", "console": "integratedTerminal"}
    assert result["ran"][0] == {**launch, "noDebug": True}, result["ran"]
    assert result["ran"][1] == {**launch, "vmArgs": "--enable-preview"}, result["ran"]
    assert result["offered"][-1] == ["p.A", "p.A$Inner"] and result["ran"][2]["mainClass"] == "p.A$Inner", result
    assert len(result["ran"]) == 3, result["ran"]
    assert result["said"][0] == "warning: no main class in A.java" and "boom" in result["said"][1], result["said"]
    assert "vscode.java.resolveClasspath" not in result["asked"], result["asked"]


MAVEN = """<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion><groupId>x</groupId><artifactId>demo</artifactId><version>1</version>
  <properties><maven.compiler.release>25</maven.compiler.release></properties>
</project>
"""


def test_run_in_a_maven_project_of_many_main_classes():
    folder = workdir("many-mains-ran")
    files = {"pom.xml": MAVEN}
    for number in range(40):  # asked for their classpaths all at once, as nvim-jdtls does, about a quarter fail
        files[f"src/main/java/demo/Main{number:02}.java"] = (
            f"package demo;\n\npublic class Main{number:02} {{\n"
            f"    public static void main(String[] args) throws Exception {{\n"
            f'        java.nio.file.Files.writeString(java.nio.file.Path.of("{folder}/{number:02}"), "x");\n'
            f"    }}\n}}\n")

    with java_editor("java-many-mains", files, "src/main/java/demo/Main07.java") as nvim:
        press_at(nvim, 4, " jr")
        nvim.wait_for(f"return vim.uv.fs_stat([==[{folder}/07]==]) ~= nil", 60)
        session_ended(nvim)
        assert b"Main class" not in nvim.output and os.listdir(folder) == ["07"], os.listdir(folder)
        assert "classpath provider" not in nvim.messages(), nvim.messages()


def test_run_an_instance_main_in_a_module():
    files = {
        "pom.xml": MAVEN,
        "src/main/java/module-info.java": "module demo {\n}\n",
        "src/main/java/demo/Main.java": (
            "package demo;\n\npublic class Main {\n    static void main() {\n"
            '        System.out.println("IN-A-MODULE");\n    }\n}\n'),
    }

    with java_editor("java-module", files, "src/main/java/demo/Main.java") as nvim:
        press_at(nvim, 5, " jr")
        output_shown(nvim, "IN-A-MODULE", 60)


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


def test_a_run_which_cannot_start_only_says_why():
    with java_editor("java-no-launch", {"Main.java": MAIN % "x"}, "Main.java") as nvim:
        nvim.lua("""
            require("dap").run({ type = "java", request = "launch", name = "nothing to run", mainClass = "Nothing",
                                 projectName = "", modulePaths = {}, classPaths = {}, noDebug = true })
        """)
        nvim.wait_for(f"return {SAID}:find('Error on launch', 1, true) ~= nil", 60)
        time.sleep(2)
        assert "stack traceback" not in nvim.messages(), nvim.messages()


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


SLEEPER = """public class Main {
    public static void main(String[] args) throws Exception {
        System.out.println("PID-" + ProcessHandle.current().pid());
        Thread.sleep(600000);
    }
}
"""

# the windows of this tab which show a terminal, with their bar as drawn
TERMINALS = """return vim.iter(vim.api.nvim_tabpage_list_wins(0)):filter(function(win)
    return vim.bo[vim.api.nvim_win_get_buf(win)].buftype == "terminal"
end):map(function(win)
    local bar = vim.api.nvim_eval_statusline(vim.wo[win].winbar, { winid = win, use_winbar = true }).str
    local lines = vim.api.nvim_buf_get_lines(vim.api.nvim_win_get_buf(win), 0, -1, false)
    return { bar = bar, text = table.concat(lines, "\\n"), win = win }
end):totable()"""


def until(check, what: str, timeout: float = 60):
    end = time.time() + timeout
    while not (result := check()):
        assert time.time() < end, f"timed out waiting for {what}"
        time.sleep(0.2)
    return result


def alive(pid: int) -> bool:
    try:
        with open(f"/proc/{pid}/stat") as stat:
            return stat.read().rsplit(")", 1)[1].split()[0] != "Z"
    except FileNotFoundError:
        return False


def program_shown(nvim: Nvim, title: str, but: int = 0) -> tuple:
    """The process and the bar of the one terminal on screen, once it is a run other than "but"."""
    def look():
        shown = nvim.lua(TERMINALS)
        found = len(shown) == 1 and re.search(r"PID-(\d+)", shown[0]["text"])
        return found and title in shown[0]["bar"] and int(found[1]) != but and (int(found[1]), shown[0]["bar"])

    return until(look, f"the output of a program under {title!r}")


def click(nvim: Nvim, button: str):
    nvim.lua(f"""
        for _, win in ipairs(vim.api.nvim_tabpage_list_wins(0)) do
            local bar = vim.api.nvim_eval_statusline(vim.wo[win].winbar, {{ winid = win, use_winbar = true }}).str
            local at = bar:find("[{button}]", 1, true)
            if at then
                local row, col = unpack(vim.api.nvim_win_get_position(win))
                for _, action in ipairs({{ "press", "release" }}) do
                    vim.api.nvim_input_mouse("left", action, "", 0, row, col + at)
                end
                return
            end
        end
        error("no button {button}")
    """)
    time.sleep(1)


ALT_2 = "\x1b2"


def test_run_window():
    with java_editor("java-run-window", {"Main.java": SLEEPER}, "Main.java") as nvim:
        press_at(nvim, 3, " db")  # for the Debug button: a run does not stop at it
        press_at(nvim, 3, " jr")
        first, bar = program_shown(nvim, "Run: Main")
        assert "[Rerun]" in bar and "[Debug]" in bar and "[Stop]" in bar, bar

        nvim.send(ALT_2, wait=1)
        assert nvim.lua(TERMINALS) == [] and alive(first)
        nvim.send(ALT_2, wait=1)
        assert program_shown(nvim, "Run: Main")[0] == first

        click(nvim, "Stop")
        until(lambda: not alive(first), "Stop to end the program", 20)
        session_ended(nvim)
        assert program_shown(nvim, "Run: Main")[0] == first  # the output stays
        assert nvim.lua("return vim.bo.filetype") == "java"

        click(nvim, "Rerun")
        second, _ = program_shown(nvim, "Run: Main", but=first)
        assert alive(second)

        click(nvim, "Debug")  # while it runs: that one is ended first
        stopped_at(nvim, 3)
        until(lambda: not alive(second), "the run before to end", 20)
        press_at(nvim, 3, " dn")
        third, _ = program_shown(nvim, "Debug: Main", but=second)

        nvim.lua(f"vim.api.nvim_set_current_win({nvim.lua(TERMINALS)[0]['win']})")
        nvim.send("i", wait=1)
        assert nvim.lua("return vim.api.nvim_get_mode().mode") == "t"
        nvim.send(ALT_2, wait=1)  # from the program's input too
        assert nvim.lua(TERMINALS) == [] and alive(third)

        nvim.send(ALT_2, wait=1)
        click(nvim, "Stop")  # of a debug session, which the debugger alone only lets go of
        until(lambda: not alive(third), "Stop to end the program", 20)
        session_ended(nvim)

        click(nvim, "Debug")
        stopped_at(nvim, 3)
        press_at(nvim, 3, " dn")
        fourth, _ = program_shown(nvim, "Debug: Main", but=third)
        press_at(nvim, 3, " dt")  # the key of the same
        until(lambda: not alive(fourth), "<leader>dt to end the program", 20)
        session_ended(nvim)

        nvim.lua("vim.api.nvim_buf_set_lines(vim.fn.bufnr('Main.java'), 0, 0, false, { '// edited' })")
        click(nvim, "Rerun")
        nvim.wait_for(f"return {SAID}:find('not saved: Main.java', 1, true) ~= nil", 20)
        assert nvim.lua("return require('dap').session() == nil")
        assert "stack traceback" not in nvim.messages(), nvim.messages()


# what is visible: the buffer of a terminal can hold the output where its window does not show it
SCREEN = """vim.cmd('redraw!')
return table.concat(vim.iter(vim.fn.range(1, vim.o.lines)):map(function(row)
    local line = {}
    for col = 1, vim.o.columns do line[#line + 1] = vim.fn.screenstring(row, col) end
    return table.concat(line)
end):totable(), "\\n")"""


def on_screen(nvim: Nvim, text: str):
    until(lambda: text in nvim.lua(SCREEN), f"{text!r} on the screen")


def test_the_output_of_a_run_is_on_screen():
    quick = """public class Main {
    public static void main(String[] args) {
        System.out.println("QUICK-" + 1);
    }
}
"""
    long = """public class MainLong {
    public static void main(String[] args) throws Exception {
        for (int line = 1; line <= 60; line++) {
            System.out.println("LINE-" + line + ".");
            Thread.sleep(50);
        }
    }
}
"""

    with java_editor("java-on-screen", {"Main.java": quick, "MainLong.java": long}, "Main.java") as nvim:
        press_at(nvim, 3, " jr")
        session_ended(nvim)
        time.sleep(1)
        on_screen(nvim, "QUICK-1")

        # the command is the first line, as in IntelliJ; a long one wraps in the terminal
        output = "".join(nvim.lua(TERMINALS)[0]["text"].split("\n"))
        command = output[:output.index("QUICK-1")]
        assert command.startswith("/") and "/bin/java " in command and " -cp " in command, output
        assert command.rstrip().endswith(" Main"), output
        nvim.send(ALT_2, wait=1)
        nvim.send(ALT_2, wait=1)
        on_screen(nvim, "QUICK-1")

        nvim.lua("vim.cmd.edit('MainLong.java')")
        nvim.wait_for("return vim.fn.maparg(vim.g.mapleader .. 'jr', 'n') ~= ''", 30)
        press_at(nvim, 3, " jr")
        on_screen(nvim, "LINE-60.")  # the window follows what the program writes


def test_the_command_is_shown_as_a_shell_would_take_it():
    program = ["printf", "[%s]", "a b", "$(echo no)", "it's", "", "A$Inner", "-Dx=1,y:2"]

    with Nvim(cwd=workdir("java-run-command"), settle=2) as nvim:
        out = nvim.lua("""
            local command = require("javaide.run.RunCommand").RunCommand.new()
            local function run(argv)
                return vim.system(argv, { text = true }):wait().stdout
            end
            local program = vim.json.decode([==[%s]==])
            return {
                announced = run(command:announced(program)),
                pasted = run({ "sh", "-c", command:line(program) }),
                -- no escape sequence of a folder's name reaches the terminal through the line
                control = command:line({ "a\\27]52;x\\7\\nb" }),
            }
        """ % json.dumps(program))

    line, output = out["announced"].split("\n", 1)
    assert output == "[a b][$(echo no)][it's][][A$Inner][-Dx=1,y:2]", out
    assert out["pasted"] == output, out  # the line itself runs the same
    assert line.startswith("\x1b[90mprintf ") and line.endswith("-Dx=1,y:2\x1b[0m"), line
    assert not any(ord(c) < 32 for c in out["control"]), out


def test_run_window_before_a_run_and_its_title():
    with Nvim(cwd=workdir("java-run-title"), settle=2) as nvim:
        shown = nvim.lua("""
            _G.said = {}
            local window = require("javaide.run.RunWindow").RunWindow.new({
                runner = {}, dap = function() end, handler = "v:lua.print",
                warn = function(message) table.insert(_G.said, message) end,
            })
            window:toggle()
            -- a name from a project's launch.json is text, not a 'statusline' expression
            local config = { name = "100% %{1+1}", mainClass = "p.A" }
            window:show({ term_buf = vim.api.nvim_create_buf(false, true), config = config })
            local bar = vim.api.nvim_eval_statusline(vim.wo[window.win].winbar, { winid = window.win, use_winbar = true })
            -- the only window can't be closed: it is not opened a second time either
            vim.api.nvim_set_current_win(window.win)
            vim.cmd("only")
            window:toggle()
            window:toggle()
            return { said = _G.said, bar = bar.str, windows = #vim.api.nvim_tabpage_list_wins(0) }
        """)

    assert shown["said"] == ["nothing has been run yet"], shown
    assert "100% %{1+1}" in shown["bar"] and shown["windows"] == 1, shown


def test_nothing_to_run():
    source = "public class Main {\n    static int one() {\n        return 1;\n    }\n}\n"
    other = "public class Other {\n    public static void main(String[] args) {}\n}\n"

    with java_editor("java-nothing", {"Main.java": source, "Other.java": other}, "Main.java", junit_jars()) as nvim:
        press_at(nvim, 3, " jr")
        nvim.wait_for(f"return {SAID}:find('WARN: [java] no main class in Main.java', 1, true) ~= nil", 60)
        assert nvim.lua("return require('dap').session() == nil")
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
