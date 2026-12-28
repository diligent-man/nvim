"""Interface: dashboard, git heatmap, git signs, status line and chat header (review: ui.md)."""
import datetime
import os
import shutil

from drive import ESC, HOME, WORK, Nvim, git, read, workdir, write

FILLED = ""  # filled_squares[1] in plugins/git_dashboard.lua: one commit on that day


def repository(path: str, remote: str = None, username: str = "tester") -> str:
    """A repository with one commit, made today, on the branch main."""
    os.makedirs(path)
    git(path, "init", "-q", "-b", "main")
    git(path, "config", "user.name", username)
    write(os.path.join(path, "f.txt"), "x\n")
    git(path, "add", "f.txt")
    subprocess_env_commit(path, username)

    if remote:
        git(path, "remote", "add", "origin", remote)
    return path


def subprocess_env_commit(path: str, author: str, message: str = "commit"):
    git(path, "commit", "-q", "--allow-empty", "-m", message, f"--author={author} <a@example.invalid>")


def markers() -> list:
    """Files an injected command made: named PWNED_*, outside .git (where a branch is a file of its name)."""
    return [os.path.join(root, name) for root, _, names in os.walk(WORK) if "/.git" not in root
            for name in names if name.startswith("PWNED")]


def assert_no_marker():
    found = markers()

    for marker in found:
        os.remove(marker)
    assert not found, found


def start_both_ways(path: str):
    """Start on the dashboard and with a file, as the heatmap is built either way."""
    for args in ((), ("f.txt",)):
        with Nvim(*args, cwd=path, settle=4) as nvim:
            nvim.expr("1")


# UI-1 -----------------------------------------------------------------------------------------------------------------
def test_branch_name_runs_no_command():
    path = repository(os.path.join(workdir("heatmap"), "repo"))
    git(path, "update-ref", "refs/remotes/origin/main", "main")
    git(path, "checkout", "-q", "-b", "x;id>PWNED_BRANCH;")

    start_both_ways(path)
    assert_no_marker()


def test_git_user_name_runs_no_command():
    path = repository(os.path.join(workdir("heatmap"), "repo"))
    git(path, "config", "user.name", 'x";id>PWNED_USER;"')

    start_both_ways(path)
    assert_no_marker()


def test_folder_name_runs_no_command():
    # Without a remote the folder is the title of the heatmap, which is highlighted with a :syntax command.
    # "\" followed by "/" ends its pattern early; "|" then starts another command
    base = os.path.join(workdir("heatmap"), "p\\")
    path = repository(os.path.join(base, "|call writefile([], 'PWNED_FOLDER')|\""))

    start_both_ways(path)
    assert_no_marker()


def test_heatmap_of_a_normal_repository():
    remote = "git@github.com:owner/my.pro~ject.git"
    path = repository(os.path.join(workdir("heatmap"), "repo"), remote=remote)

    with Nvim(cwd=path, settle=5) as nvim:
        assert nvim.expr("&filetype") == "dashboard", nvim.expr("&filetype")
        messages = nvim.messages()
        assert "Error" not in messages and "traceback" not in messages, messages
        text = "\n".join(nvim.lua("return vim.api.nvim_buf_get_lines(0, 0, -1, false)"))
        group = nvim.lua(r"""
            local found = vim.fn.searchpos([[\Vowner/my.pro~ject]], "nw")
            return vim.fn.synIDattr(vim.fn.synID(found[1], found[2], 1), "name")
        """)

    assert "owner/my.pro~ject" in text and "Sun" in text, text
    # Days of the week have one square per week so far: exactly today's is filled
    assert text.count(FILLED) == 1, (text.count(FILLED), text)
    assert group == "DashboardHeaderTitle", group


def test_heatmap_counts_the_branch_without_its_base():
    path = repository(os.path.join(workdir("heatmap"), "repo"))
    git(path, "update-ref", "refs/remotes/origin/main", "main")
    git(path, "checkout", "-q", "-b", "feature/a-b.c")
    subprocess_env_commit(path, "tester", "on the branch")
    subprocess_env_commit(path, "tester", "on the branch too")
    subprocess_env_commit(path, "someone else")

    with Nvim(cwd=path, settle=4) as nvim:
        dates = nvim.lua("""
            local git = require("git-dashboard-nvim.git")
            return git.get_commit_dates("tester", git.get_current_branch())
        """)

    today = datetime.date.today()
    assert len(dates) == 2, dates
    assert (dates[0]["year"], dates[0]["month"], dates[0]["day"]) == (today.year, today.month, today.day), dates


# NEW-1, NEW-2: the status line is a 'statusline' string, so "%{...}" in a name is an expression -----------------------
def status_line(nvim: Nvim) -> str:
    """The status line of the current window, as drawn on the screen."""
    return nvim.lua("""
        vim.cmd("redraw!")
        local info = vim.fn.getwininfo(vim.api.nvim_get_current_win())[1]
        local row = info.winrow + info.height
        local cells = {}
        for column = info.wincol, info.wincol + info.width - 1 do
            table.insert(cells, vim.fn.screenstring(row, column))
        end
        return table.concat(cells)
    """)


def test_status_line_shows_a_hostile_folder_name_literally():
    name = "%{writefile([],'PWNED_CWD')}"
    path = os.path.join(workdir("status"), name)
    write(os.path.join(path, "f.txt"), "x\n")

    with Nvim("f.txt", cwd=path, settle=4) as nvim:
        line = status_line(nvim)

    assert_no_marker()
    assert name in line, line


def test_status_line_shows_a_hostile_branch_literally():
    # Every segment but the last is cut to one character: together they spell the expression %{system('>q')}
    branch = "%/{/s/y/s/t/e/m/(/'/>/q/'/)/}/x"
    path = repository(os.path.join(workdir("status"), "repo"))
    git(path, "checkout", "-q", "-b", branch)

    with Nvim("f.txt", cwd=path, settle=4) as nvim:
        line = status_line(nvim)

    assert not os.path.exists(os.path.join(path, "q")), "the branch name ran a command"
    assert "%{system('>q')}" in line, line


def test_status_line_shortens_a_branch_by_characters():
    path = repository(os.path.join(workdir("status"), "repo"))
    git(path, "checkout", "-q", "-b", "été/ñu/x")

    with Nvim("f.txt", cwd=path, settle=4) as nvim:
        line = status_line(nvim)

    assert "éñ›x" in line, line


def test_status_line_shortens_a_normal_branch():
    path = repository(os.path.join(workdir("status"), "repo"))
    git(path, "checkout", "-q", "-b", "backend/setup/tailwind")

    with Nvim("f.txt", cwd=path, settle=4) as nvim:
        line = status_line(nvim)

    assert "Bs›tailwind" in line, line


def test_status_line_shows_a_hostile_file_encoding_literally():
    # A modeline sets any text as 'fileencoding'
    folder = workdir("status")
    write(os.path.join(folder, "m.txt"), "x\n# vim: set fenc=%{system('>pwnedfenc')}:\n")

    with Nvim("m.txt", cwd=folder, settle=4) as nvim:
        assert "%{" in nvim.expr("&fileencoding"), nvim.expr("&fileencoding")
        line = status_line(nvim)

    assert not os.path.exists(os.path.join(folder, "pwnedfenc")), "the file encoding ran a command"
    assert "%{system('>pwnedfenc')}" in line, line


def test_tab_line_and_file_name_are_literal():
    folder = workdir("status")
    name = "%{writefile([],'PWNED_TAB')}"
    write(os.path.join(folder, name), "x\n")

    with Nvim(name, cwd=folder, settle=4) as nvim:
        nvim.send(":tabnew\r", 1)
        nvim.send(":tabprevious\r", 1)
        line = status_line(nvim)
        tabs = nvim.lua("""
            local cells = {}
            for column = 1, vim.o.columns do
                table.insert(cells, vim.fn.screenstring(1, column))
            end
            return table.concat(cells)
        """)

    assert_no_marker()
    assert name in tabs and name in line, (tabs, line)


def test_chat_header_shows_agent_names_literally():
    folder = workdir("chat")

    with Nvim(cwd=folder, settle=4) as nvim:
        shown = nvim.lua("""
            local checker = require("plugins.agentic.UsageQuotaChecker").UsageQuotaChecker.new()
            local state = {
                get_provider_name = function() return "Claude" end,
                get_model_name = function() return "%{writefile([],'PWNED_MODEL')}" end,
                get_mode_name = function() return "50% mode" end,
                get_context_used = function() return nil end,
                get_context_size = function() return nil end,
                get_cost_amount_raw = function() return nil end,
            }
            local parts = { title = "Chat" }
            local shown = {}
            for _, summary in ipairs({ false, "5h 49%%" }) do
                checker.summary = summary or nil
                local header = checker:header(parts, state)
                table.insert(shown, vim.api.nvim_eval_statusline(header, { maxwidth = 200 }).str)
            end
            return shown
        """)

    assert_no_marker()
    assert shown[0] == "Chat | Claude - %{writefile([],'PWNED_MODEL')} - 50% mode", shown
    assert shown[1] == "Chat | 5h 49% | Claude - %{writefile([],'PWNED_MODEL')} - 50% mode", shown


def test_chat_header_shows_the_title_literally():
    with Nvim(cwd=workdir("chat"), settle=4) as nvim:
        shown = nvim.lua("""
            local checker = require("plugins.agentic.UsageQuotaChecker").UsageQuotaChecker.new()
            local state = {
                get_provider_name = function() return "Claude" end,
                get_model_name = function() return "Sonnet" end,
                get_mode_name = function() return "Plan" end,
                get_context_used = function() return nil end,
                get_context_size = function() return nil end,
                get_cost_amount_raw = function() return nil end,
            }
            local parts = { title = "100% %{writefile([],'PWNED_TITLE')}" }
            local shown = {}
            for _, summary in ipairs({ false, "5h 49%%" }) do
                checker.summary = summary or nil
                table.insert(shown, vim.api.nvim_eval_statusline(checker:header(parts, state), { maxwidth = 200 }).str)
            end
            return shown
        """)

    assert_no_marker()
    assert shown[0] == "100% %{writefile([],'PWNED_TITLE')} | Claude - Sonnet - Plan", shown
    assert shown[1] == "100% %{writefile([],'PWNED_TITLE')} | 5h 49% | Claude - Sonnet - Plan", shown


# SES-5 ----------------------------------------------------------------------------------------------------------------
def test_malformed_quota_messages_are_ignored():
    with Nvim(cwd=workdir("chat"), settle=4) as nvim:
        result = nvim.lua("""
            local checker = require("plugins.agentic.UsageQuotaChecker").UsageQuotaChecker.new()
            local meter = { meterId = "five_hour", usedPercent = 49 }
            local malformed = {
                5, "text", vim.NIL, {}, { pools = 5 }, { pools = "text" }, { pools = vim.NIL }, { pools = { 5 } },
                { pools = { vim.NIL } }, { pools = { { poolId = "plan", meters = 5 } } },
                { pools = { { poolId = "plan", meters = vim.NIL } } },
                { pools = { { poolId = "plan", meters = { 5 } } } },
                { pools = { { poolId = "plan", meters = { vim.NIL, "text" } } } },
            }
            local errors = {}
            for index, status in ipairs(malformed) do
                checker.summary = "old"
                local ok, message = pcall(checker.update, checker, status)
                if not ok then
                    table.insert(errors, index .. ": " .. message)
                elseif checker.summary ~= nil then
                    table.insert(errors, index .. ": " .. checker.summary)
                end
            end

            -- The good entries beside bad ones still show
            checker:update({ pools = { 5, { poolId = "plan", meters = { "text", meter } } } })
            return { errors = errors, summary = checker.summary }
        """)

    assert not result["errors"], result["errors"]
    assert result["summary"] == "5h 49%%", result


# UI-2 -----------------------------------------------------------------------------------------------------------------
def test_git_signs_attach():
    path = repository(os.path.join(workdir("signs"), "repo"))
    write(os.path.join(path, "f.txt"), "x\nadded\n")

    with Nvim("f.txt", cwd=path, settle=4) as nvim:
        status = nvim.wait_for("return vim.b.gitsigns_status_dict and vim.b.gitsigns_status_dict.added == 1", 10)
        marks = nvim.wait_for("""
            local found = {}
            for name, id in pairs(vim.api.nvim_get_namespaces()) do
                if name:match("^gitsigns_signs") then
                    vim.list_extend(found, vim.api.nvim_buf_get_extmarks(0, id, 0, -1, { details = true }))
                end
            end
            return #found > 0 and found[1][4].sign_text
        """, 10)
        line = status_line(nvim)

    assert status and marks.strip() == "+", (status, marks)
    assert "+1 ~0 -0" in line, line


# UI-3 -----------------------------------------------------------------------------------------------------------------
def test_heatmap_runs_git_only_for_the_dashboard():
    path = repository(os.path.join(workdir("heatmap"), "repo"))
    shim = workdir("shim")
    log = os.path.join(shim, "git.log")
    write(os.path.join(shim, "git"), f'#!/bin/sh\necho "$*" >> {log}\nexec {shutil.which("git")} "$@"\n')
    os.chmod(os.path.join(shim, "git"), 0o755)
    original = os.environ["PATH"]
    os.environ["PATH"] = f"{shim}:{original}"

    def heatmap_runs() -> list:
        return [line for line in read(log).splitlines() if "--since=" in line] if os.path.exists(log) else []

    try:
        with Nvim("f.txt", cwd=path, settle=4) as nvim:
            assert not heatmap_runs(), heatmap_runs()

            # The dashboard can still be opened later, with its heatmap
            nvim.send(":Dashboard\r", 3)
            assert nvim.expr("&filetype") == "dashboard", nvim.expr("&filetype")
            text = "\n".join(nvim.lua("return vim.api.nvim_buf_get_lines(0, 0, -1, false)"))
            assert FILLED in text and "Sun" in text, text
            # One build: its git log blocks, and takes long in a big repository
            assert len(heatmap_runs()) == 1, heatmap_runs()
    finally:
        os.environ["PATH"] = original


# UI-4 -----------------------------------------------------------------------------------------------------------------
def launcher(path: str, marker: str):
    write(path, f"#!/bin/sh\ntouch {marker}\n")
    os.chmod(path, 0o755)


def test_ide_shortcuts_need_their_variable():
    folder = workdir("ide")
    scripts = {"P": ("PYCHARM", "pycharm.sh"), "I": ("INTELLIJ", "idea")}

    for key, (variable, script) in scripts.items():
        os.environ.pop(variable, None)
        stray = os.path.join(HOME, script)
        marker = os.path.join(folder, f"stray-{key}")
        launcher(stray, marker)

        try:
            with Nvim(cwd=folder, settle=4) as nvim:
                nvim.send(key, 2)
                nvim.send("\r", 1)
                output = bytes(nvim.output)
        finally:
            os.remove(stray)

        assert not os.path.exists(marker), f"{key} ran $HOME/{script}"
        assert b"not set" in output, output[-1500:]


def test_ide_shortcuts_start_the_ide():
    folder = workdir("ide")
    scripts = {"P": ("PYCHARM", "pycharm.sh"), "I": ("INTELLIJ", "idea")}

    for key, (variable, script) in scripts.items():
        home = os.path.join(folder, f"{key} home")
        marker = os.path.join(folder, f"started-{key}")
        launcher(os.path.join(home, script), marker)
        os.environ[variable] = home
        try:
            with Nvim(cwd=folder, settle=4) as nvim:
                nvim.send(key, 2)
                nvim.send("\r", 1)
        finally:
            del os.environ[variable]

        assert os.path.exists(marker), key


def test_lsp_status_shows_the_server_name_literally():
    with Nvim(cwd=workdir("lspname"), settle=4) as nvim:
        shown = nvim.lua("""
            local get_clients = vim.lsp.get_clients
            vim.lsp.get_clients = function()
                return { { name = "%{x}", config = { filetypes = { vim.bo.filetype } } } }
            end

            local shown = {}
            for _, components in pairs(require("plugins.lualine.cosmic").config.sections) do
                for _, component in ipairs(components) do
                    if type(component[1]) == "function" then
                        local ok, text = pcall(component[1])
                        if ok and type(text) == "string" and text:find("{", 1, true) then
                            table.insert(shown, text)
                        end
                    end
                end
            end
            vim.lsp.get_clients = get_clients
            return shown
        """)

    assert shown == ["%%{"], shown


# UI-5 -----------------------------------------------------------------------------------------------------------------
def test_small_settings():
    folder = workdir("small")
    write(os.path.join(folder, "f.txt"), "x\n")

    with Nvim("f.txt", cwd=folder, settle=4) as nvim:
        assert nvim.lua("""
            local LogoManager = require("plugins.dashboard.collected_logos").LogoManager
            return { pcall(LogoManager.new, "ascii", 99) }
        """)[0] is False

        # A condition that returns a function is always true
        wrong = nvim.lua("""
            local wrong = {}
            for side, components in pairs(require("plugins.lualine.cosmic").config.sections) do
                for index, component in ipairs(components) do
                    if component.cond and type(component.cond()) ~= "boolean" then
                        table.insert(wrong, side .. ":" .. index)
                    end
                end
            end
            return wrong
        """)
        assert not wrong, wrong

        nvim.send("i")
        nvim.send(ESC)
        autopairs = nvim.lua("""
            local config = require("nvim-autopairs").config
            return { fast_wrap = config.fast_wrap ~= nil, disabled = config.disable_filetype }
        """)
        assert autopairs["fast_wrap"], autopairs
        assert "TelescopePrompt" in autopairs["disabled"], autopairs


# The colour of the bracket at a position, as the editor draws it
BRACKET_COLOUR = """
    for _, mark in ipairs(vim.inspect_pos(0, %d, %d).extmarks) do
        local group = mark.opts.hl_group
        if type(group) == "string" and group:find("^RainbowBracket") then
            return string.format("#%%06X", vim.api.nvim_get_hl(0, { name = group, link = false }).fg)
        end
    end
"""


def test_bracket_pairs_are_coloured_by_depth():
    """The colours of IntelliJ's Rainbow Brackets: gold, green, blue, violet, teal."""
    lines = ["public class Main {", "    static void main() {", "        System.out.println(f((1)));", "    }", "}"]
    folder = workdir("brackets")
    write(os.path.join(folder, "Main.java"), "\n".join(lines) + "\n")
    brackets = (
        (0, lines[0].index("{"), "#E8BA36"), (4, 0, "#E8BA36"),
        (1, lines[1].index("("), "#54A857"), (1, lines[1].index("{"), "#54A857"),
        (2, lines[2].index("println(") + 7, "#359FF4"),
        (2, lines[2].index("f(") + 1, "#6E7ED9"),
        (2, lines[2].index("(1"), "#179387"),
    )

    with Nvim("--cmd", "lua vim.lsp.enable = function() end", "Main.java", cwd=folder) as nvim:
        for row, column, colour in brackets:
            nvim.wait_for(f"return (function() {BRACKET_COLOUR % (row, column)} end)() == '{colour}'", 20)

