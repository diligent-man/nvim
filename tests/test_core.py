"""Editor core: window title, <C-w>, backups, the :h hook, quit keys, state folders (review: core.md, UTIL-1)."""
import os
import re
import time

from drive import DATA, ESC, HOME, STATE, WORK, Nvim, read, workdir, write

BACKUPS = os.path.join(DATA, "backup")
STAMPED = re.compile(r"\.\d{8}-\d{6}(-\d{6})?\.bak$")  # with microseconds; without them: older backups


def backups_of(path: str) -> list:
    """Backup files of one file (by its full path), oldest first."""
    prefix = path.replace("/", "%") + "."
    names = os.listdir(BACKUPS) if os.path.isdir(BACKUPS) else []
    return sorted(n for n in names if n.startswith(prefix) and STAMPED.match("." + n[len(prefix):]))


def all_files(folder: str) -> list:
    return [os.path.join(root, name) for root, _, names in os.walk(folder) for name in names]


def save_versions(nvim: Nvim, path: str, versions: range):
    """Write the file once per version. The backups are apart by their timestamps, down to microseconds."""
    nvim.lua(f"vim.cmd.edit(vim.fn.fnameescape({path!r}))")

    for version in versions:
        nvim.lua(f"vim.api.nvim_buf_set_lines(0, 0, -1, false, {{ 'v{version}' }}) vim.cmd('silent write')")


# CORE-1 ---------------------------------------------------------------------------------------------------------------
def test_file_name_is_not_evaluated_by_the_title():
    folder = workdir("title")
    name = "%{writefile([],'PWNED_TITLE')}.txt"
    write(os.path.join(folder, name), "x\n")

    with Nvim(name, cwd=folder, settle=3) as nvim:
        nvim.send(":redraw!\r", wait=1)
        marker = [f for f in all_files(WORK) if f.endswith("PWNED_TITLE")]
        assert not marker, f"the file name ran code: {marker}"


# CORE-9 ---------------------------------------------------------------------------------------------------------------
def terminal_title(nvim: Nvim) -> str:
    titles = re.findall(rb"\x1b\]0;(.*?)\x07", bytes(nvim.output))
    assert titles, "no title was sent to the terminal"
    return titles[-1].decode()


def test_title_follows_the_current_file():
    folder = workdir("title")
    write(os.path.join(folder, "first.txt"), "1\n")
    write(os.path.join(folder, "second%{1}.txt"), "2\n")

    with Nvim("first.txt", cwd=folder, settle=3) as nvim:
        assert "first.txt" in terminal_title(nvim), terminal_title(nvim)
        nvim.send(":e second\\%{1}.txt\r", wait=1.5)
        title = terminal_title(nvim)
        assert "second%{1}.txt" in title and "first.txt" not in title, title
        assert " --- " in title and "(Linux" in title, title


def test_title_without_ubuntu_version_string():
    with Nvim(cwd=workdir("title"), settle=2) as nvim:
        title = nvim.lua("""
            local os_uname = vim.uv.os_uname
            vim.uv.os_uname = function() return { sysname = "Linux", version = "#1 SMP Debian 6.1.0" } end
            local title = require("utils.utils").make_title_str()
            vim.uv.os_uname = os_uname
            return title
        """)
        assert "nil" not in title and "(Linux)" in title, title


# CORE-2 ---------------------------------------------------------------------------------------------------------------
def test_ctrl_w_does_not_edit_the_buffer():
    folder = workdir("ctrlw")
    path = write(os.path.join(folder, "f.txt"), "alpha\nbeta\n")

    with Nvim("f.txt", cwd=folder) as nvim:
        nvim.send("/alpha\r")
        nvim.send("\x17", wait=3)
        lines = nvim.lua("return vim.api.nvim_buf_get_lines(0, 0, -1, false)")
        assert lines == ["alpha", "beta"], lines
        assert nvim.expr("mode()") == "n", nvim.expr("mode()")

    assert read(path) == "alpha\nbeta\n"


# CORE-3, CORE-4 -------------------------------------------------------------------------------------------------------
def test_backups_are_per_path_and_pruned_oldest_first():
    folder = workdir("backup")
    one = write(os.path.join(folder, "one", "a.txt"), "v0")
    two = write(os.path.join(folder, "two", "a.txt"), "TWO original")

    with Nvim(cwd=folder, settle=2) as nvim:
        save_versions(nvim, two, range(1))
        save_versions(nvim, one, range(1, 9))

    kept = backups_of(one)
    contents = [read(os.path.join(BACKUPS, n)).strip() for n in kept]
    assert contents == ["v3", "v4", "v5", "v6", "v7"], (kept, contents, os.listdir(BACKUPS))
    assert [read(os.path.join(BACKUPS, n)) for n in backups_of(two)] == ["TWO original"]


def test_pruning_leaves_other_files_alone():
    folder = workdir("backup")
    path = write(os.path.join(folder, "a[1]%.txt"), "v0")
    # Look like this file's backups without being them: another file, the old name format, a file name
    # that continues where this one ends
    encoded = path.replace("/", "%")
    others = [f"{encoded}.orig.20200101-000000.bak", f"{encoded}.3-161226-101010.bak", "a.txt.20200101-000000.bak",
              f"{encoded}.orig.20200101-000000-000000.bak", f"{encoded}.20200101-000000-1.bak"]
    for name in others:
        write(os.path.join(BACKUPS, name), "keep me")
    for day in range(1, 8):
        write(os.path.join(BACKUPS, f"{encoded}.202001{day:02d}-000000.bak"), f"old{day}")

    with Nvim(cwd=folder, settle=2) as nvim:
        save_versions(nvim, path, range(1, 2))

    contents = [read(os.path.join(BACKUPS, n)) for n in backups_of(path)]
    assert contents == ["old4", "old5", "old6", "old7", "v0"], contents
    assert all(os.path.exists(os.path.join(BACKUPS, n)) for n in others), os.listdir(BACKUPS)


def test_backups_through_a_symlinked_folder_are_pruned():
    folder = workdir("backup")
    real = write(os.path.join(folder, "real", "s.txt"), "v0")
    os.symlink(os.path.join(folder, "real"), os.path.join(folder, "link"))

    with Nvim(cwd=folder, settle=2) as nvim:
        save_versions(nvim, os.path.join(folder, "link", "s.txt"), range(1, 8))

    stamped = [n for n in os.listdir(BACKUPS) if "s.txt." in n and folder.replace("/", "%") in n]
    assert len(stamped) == 5, stamped
    assert read(real).strip() == "v7"


def test_a_path_too_long_for_one_file_name_still_saves_and_is_pruned():
    folder = workdir("backup")
    path = write(os.path.join(folder, "d" * 120, "e" * 120, "long.txt"), "v0")

    with Nvim(cwd=folder, settle=2) as nvim:
        save_versions(nvim, path, range(1, 8))
        assert "E510" not in nvim.messages(), nvim.messages()

    assert read(path).strip() == "v7"
    kept = sorted((f for f in all_files(BACKUPS) if os.path.basename(f).startswith("long.txt.")),
                  key=os.path.basename)
    assert [read(f).strip() for f in kept] == ["v2", "v3", "v4", "v5", "v6"], kept


# CORE-12 --------------------------------------------------------------------------------------------------------------
def test_saves_within_one_second_keep_every_earlier_version():
    folder = workdir("backup")
    path = write(os.path.join(folder, "quick.txt"), "v0")

    with Nvim(cwd=folder, settle=2) as nvim:
        nvim.lua(f"""
            vim.cmd.edit(vim.fn.fnameescape({path!r}))
            for version = 1, 3 do
                vim.api.nvim_buf_set_lines(0, 0, -1, false, {{ "v" .. version }})
                vim.cmd("silent write")
            end
        """)

    contents = [read(os.path.join(BACKUPS, n)).strip() for n in backups_of(path)]
    assert contents == ["v0", "v1", "v2"], (contents, os.listdir(BACKUPS))


def test_older_backups_of_a_long_path_are_still_pruned():
    # A path this long had its old, shorter backup names next to all the others; the new names are too long for that
    folder = workdir("backup")
    path = os.path.join(folder, "f" * (232 - len(folder) - 1))
    write(path, "v0")
    encoded = path.replace("/", "%")
    for day in range(1, 8):
        write(os.path.join(BACKUPS, f"{encoded}.202001{day:02d}-000000.bak"), f"old{day}")

    with Nvim(cwd=folder, settle=2) as nvim:
        save_versions(nvim, path, range(1, 2))
        assert "E510" not in nvim.messages(), nvim.messages()

    kept = [f for f in all_files(BACKUPS)
            if os.path.basename(f).startswith(("f" * 20, encoded + "."))]
    contents = sorted(read(f) for f in kept)
    assert contents == ["old4", "old5", "old6", "old7", "v0"], (contents, kept)


def test_secrets_are_not_backed_up():
    folder = workdir("secret")
    secrets = [".env", ".env.local", "key.pem", "id.key", "id_rsa", "id_rsa.old", "id_ed25519", "id_ed25519_work",
               ".netrc", ".npmrc", "credentials", "cert.p12", "cert.pfx", "prod.tfvars", ".ssh/config",
               ".ssh/keys/deploy", "sub/.aws/credentials"]
    plain = ["plain.txt", "credentials.md", "ssh/config", "netrc.lua", "terraform.tf"]
    names = secrets + plain
    paths = {name: write(os.path.join(folder, name), "v0") for name in names}

    with Nvim(cwd=folder, settle=2) as nvim:
        for path in paths.values():
            save_versions(nvim, path, range(1, 2))

    for name, path in paths.items():
        assert read(path).strip() == "v1", name
        start = path.replace("/", "%") + "."
        copies = [f for f in all_files(BACKUPS) if os.path.basename(f).startswith(start) and
                  STAMPED.match("." + os.path.basename(f)[len(start):])]
        assert len(copies) == (1 if name in plain else 0), (name, copies)


# CORE-14 --------------------------------------------------------------------------------------------------------------
YANK_HIGHLIGHTS = """
    local found = {}
    for _, mark in ipairs(vim.api.nvim_buf_get_extmarks(0, -1, 0, -1, { details = true })) do
        if mark[4].hl_group == "IncSearch" then
            table.insert(found, mark[2])
        end
    end
    return found
"""


def test_yank_is_highlighted_without_a_deprecated_function():
    folder = workdir("yank")
    write(os.path.join(folder, "f.txt"), "alpha\nbeta\n")

    with Nvim("f.txt", cwd=folder, settle=3) as nvim:
        nvim.lua("""
            _G.deprecated = {}
            local deprecate = vim.deprecate
            vim.deprecate = function(name, ...)
                table.insert(_G.deprecated, name)
                return deprecate(name, ...)
            end
        """)
        state = nvim.lua("""
            vim.cmd("normal! yy")
            local marks = (function() %s end)()
            return { marks = marks, deprecated = _G.deprecated }
        """ % YANK_HIGHLIGHTS)

    assert state["marks"] == [0], state
    assert not state["deprecated"], state


def test_yank_is_highlighted_where_hl_op_is_missing():
    # Neovim 0.12 has only vim.hl.on_yank
    with Nvim(cwd=workdir("yank"), settle=3) as nvim:
        calls = nvim.lua("""
            local calls = {}
            vim.hl.hl_op = nil
            vim.hl.on_yank = function(opts) table.insert(calls, opts) end
            vim.cmd("enew")
            vim.api.nvim_buf_set_lines(0, 0, -1, false, { "alpha" })
            vim.cmd("normal! yy")
            return calls
        """)

    assert calls == [{"higroup": "IncSearch", "timeout": 200}], calls


# UTIL-1 ---------------------------------------------------------------------------------------------------------------
def test_saving_starts_no_python():
    folder = workdir("nopython")
    path = write(os.path.join(folder, "f.txt"), "v0")
    marker = os.path.join(folder, "python-ran")
    fake = write(os.path.join(folder, "bin", "python3"), f"#!/bin/sh\necho \"$@\" >> {marker}\n")
    os.chmod(fake, 0o755)

    with Nvim("f.txt", cwd=folder) as nvim:
        nvim.lua(f"vim.env.PATH = {os.path.dirname(fake)!r} .. ':' .. vim.env.PATH")
        save_versions(nvim, path, range(1, 2))

    assert not os.path.exists(marker), read(marker)


# CORE-5 ---------------------------------------------------------------------------------------------------------------
def tabs(nvim: Nvim) -> int:
    return int(nvim.expr("tabpagenr('$')"))


def type_cmdline(nvim: Nvim, keys: str):
    """Type a command line from a fresh one-window layout, and leave normal mode behind it."""
    nvim.lua("vim.o.more = false vim.cmd('silent! tabonly! | silent! only! | enew!')")
    if keys.endswith(ESC):
        nvim.send(keys[:-1], wait=0.3)
        nvim.send(ESC, wait=0.7)
    else:
        nvim.send(keys, wait=0.7)
        nvim.send(ESC, wait=0.3)  # closes a hit-enter prompt


def test_searches_and_other_commands_open_no_help():
    cases = ["/hello\r", "/highlight\r", "/history\r", "?he\r", ":hi\r", ":history\r", ":h" + ESC, "/hash" + ESC,
             ":h motion" + ESC, ":helpclose\r", ":hide\r"]

    with Nvim(cwd=workdir("help"), settle=3) as nvim:
        opened = []
        for keys in cases:
            type_cmdline(nvim, keys)
            if tabs(nvim) != 1 or nvim.expr("&filetype") == "help":
                opened.append(keys)
        assert not opened, opened


def test_help_command_opens_one_help_tab():
    with Nvim(cwd=workdir("help"), settle=3) as nvim:
        for command in ("h", "he", "hel", "help"):
            type_cmdline(nvim, f":{command} motion.txt\r")
            state = nvim.lua("""
                local helps = vim.tbl_filter(function(win)
                    return vim.bo[vim.api.nvim_win_get_buf(win)].buftype == "help"
                end, vim.api.nvim_list_wins())
                return { tabs = vim.fn.tabpagenr("$"), helps = #helps, name = vim.fn.expand("%:t"),
                         line = vim.api.nvim_get_current_line() }
            """)
            assert state["tabs"] == 2 and state["helps"] == 1, (command, state)
            assert state["name"] == "motion.txt" and "motion.txt" in state["line"], (command, state)

        type_cmdline(nvim, ":help\r")
        assert tabs(nvim) == 2 and nvim.expr("expand('%:t')") == "help.txt"


def test_help_followed_by_another_command_still_opens_a_tab():
    with Nvim(cwd=workdir("help"), settle=3) as nvim:
        for command in (":h motion.txt|echomsg 'after'\r", ":help motion.txt | echomsg 'after'\r"):
            type_cmdline(nvim, command)
            state = nvim.lua("""
                local helps = vim.tbl_filter(function(win)
                    return vim.bo[vim.api.nvim_win_get_buf(win)].buftype == "help"
                end, vim.api.nvim_list_wins())
                return { tabs = vim.fn.tabpagenr("$"), helps = #helps, name = vim.fn.expand("%:t") }
            """)
            assert state == {"tabs": 2, "helps": 1, "name": "motion.txt"}, (command, state)
            assert "after" in nvim.messages(), (command, nvim.messages())


def test_help_with_a_bang_is_left_alone():
    # CORE-22: ":help!" is "help for the word under the cursor", not the topic "!"
    folder = workdir("help")
    path = write(os.path.join(folder, "code.lua"), "vim.api.nvim_buf_get_lines(0, 0, -1, false)\n")
    with Nvim("code.lua", cwd=folder, settle=3) as nvim:
        for command in (":help!\r", ":h!\r"):
            nvim.lua("vim.o.more = false vim.cmd('silent! tabonly! | silent! only!')")
            nvim.lua("vim.cmd.edit(" + repr(path) + ") vim.api.nvim_win_set_cursor(0, { 1, 12 })")
            nvim.send(command, wait=1.5)
            state = nvim.lua("""
                return { tabs = vim.fn.tabpagenr("$"), type = vim.bo.buftype, name = vim.fn.expand("%:t"),
                         line = vim.api.nvim_get_current_line() }
            """)
            # what stock Neovim does: a help window of this tab, at the tag under the cursor
            assert state["tabs"] == 1 and state["type"] == "help", (command, state)
            assert state["name"] == "api.txt" and "nvim_buf_get_lines" in state["line"], (command, state)


def test_help_with_modifiers_is_left_alone():
    # CORE-22: the hook is for a typed ":h" and ":help" only: ":vert help" stays a split of this tab, ":tab help" is one tab
    with Nvim(cwd=workdir("help"), settle=3) as nvim:
        for command, tabs_after in ((":vert help motion.txt\r", 1), (":tab help motion.txt\r", 2)):
            type_cmdline(nvim, command)
            state = nvim.lua("""
                local helps = vim.tbl_filter(function(win)
                    return vim.bo[vim.api.nvim_win_get_buf(win)].buftype == "help"
                end, vim.api.nvim_list_wins())
                return { tabs = vim.fn.tabpagenr("$"), helps = #helps, name = vim.fn.expand("%:t") }
            """)
            assert state == {"tabs": tabs_after, "helps": 1, "name": "motion.txt"}, (command, state)


def test_help_on_an_unknown_topic_only_reports_the_usual_error():
    with Nvim(cwd=workdir("help"), settle=3) as nvim:
        type_cmdline(nvim, ":h no_such_topic_zz\r")
        messages = nvim.messages()
        assert tabs(nvim) == 1, tabs(nvim)
        assert "E149" in messages and "callback" not in messages and "traceback" not in messages, messages


# CORE-6 ---------------------------------------------------------------------------------------------------------------
def test_startup_creates_nothing_in_dot_vim():
    with Nvim(cwd=workdir("spell"), settle=3) as nvim:
        nvim.expr("1")

    assert not os.path.exists(os.path.join(HOME, ".vim")), os.listdir(os.path.join(HOME, ".vim"))


# CORE-7 ---------------------------------------------------------------------------------------------------------------
def test_leader_qq_closes_the_window_in_visual_mode():
    with Nvim(cwd=workdir("quit"), settle=3) as nvim:
        nvim.send(":split\r")
        nvim.send("V")
        nvim.send(" qq", wait=2)
        assert nvim.expr("winnr('$')") == "1", nvim.messages()
        assert "E16" not in nvim.messages(), nvim.messages()


def test_leader_qa_quits_in_visual_mode():
    with Nvim(cwd=workdir("quit"), settle=3) as nvim:
        nvim.send(":split\r")
        nvim.send("V")
        nvim.send(" qa", wait=1)
        assert nvim.exited(), nvim.messages()


# CORE-10 --------------------------------------------------------------------------------------------------------------
def test_state_folders_have_no_doubled_nvim():
    folder = workdir("state")
    write(os.path.join(folder, "f.txt"), "x\n")

    with Nvim("f.txt", cwd=folder, settle=2) as nvim:
        options = nvim.lua("return { vim.o.directory, vim.o.undodir, vim.o.viewdir }")
        assert options == [f"{STATE}/swap//", f"{STATE}/undo//", f"{STATE}/view//"], options
        swap = nvim.expr("swapname('%')")
        assert swap.startswith(f"{STATE}/swap/") and os.path.exists(swap), swap


# CORE-25 --------------------------------------------------------------------------------------------------------------
def buffer_and_mode(nvim: Nvim) -> tuple:
    return tuple(nvim.lua("return { vim.api.nvim_buf_get_lines(0, 0, -1, false), vim.api.nvim_get_mode().mode }"))


def test_moving_a_line_stops_at_the_first_and_last_line():
    folder = workdir("move")
    # indented wrongly on purpose: at the edge nothing moves, so nothing is to be indented again
    lines = ["    local a = 1", "local b = 2", "        local c = 3"]
    write(os.path.join(folder, "f.lua"), "\n".join(lines) + "\n")

    with Nvim("f.lua", cwd=folder, settle=3) as nvim:
        for place, keys in (("gg0", "\x1bk"), ("G0", "\x1bj")):  # <A-k> on the first, <A-j> on the last line
            for mode, enter in (("n", ""), ("i", "i"), ("V", "V")):
                nvim.send(place + enter, 0.5)
                nvim.send(keys, 1)
                assert buffer_and_mode(nvim) == (lines, mode), (place, mode, nvim.messages())
                if mode != "n":
                    nvim.send("\x1b", 0.5)
        # a selection which reaches the edge, with the cursor at its other end
        for keys, move in (("ggVj", "\x1bk"), ("GVk", "\x1bj")):
            nvim.send(keys, 0.5)
            nvim.send(move, 1)
            assert buffer_and_mode(nvim) == (lines, "V"), (keys, nvim.messages())
            nvim.send("\x1b", 0.5)
        assert "E16" not in nvim.messages(), nvim.messages()


def test_moving_a_closed_fold_stops_at_the_first_and_last_line():
    folder = workdir("move")
    lines = ["one", "two", "three", "four", "five"]
    write(os.path.join(folder, "f.txt"), "\n".join(lines) + "\n")

    with Nvim("f.txt", cwd=folder, settle=3) as nvim:
        # a closed fold is moved as one: its own first or last line is what counts, not the cursor's
        for keys, move, fold in (("ggzf3j", "\x1bk", 1), ("2Gzf3j", "\x1bj", 2)):
            nvim.send(keys, 0.5)
            assert nvim.lua("return vim.fn.foldclosed('.')") == fold
            nvim.send(move, 1)
            assert buffer_and_mode(nvim) == (lines, "n"), (keys, buffer_and_mode(nvim), nvim.messages())
            nvim.send("zE", 0.5)
        assert "E16" not in nvim.messages() and "E134" not in nvim.messages(), nvim.messages()


def test_moving_lines_indents_them_as_before():
    folder = workdir("move")
    body = ["if x then", "    a()", "end", "b()"]
    write(os.path.join(folder, "f.lua"), "\n".join(body) + "\n")
    moved_in = ["if x then", "    a()", "    b()", "end"]

    with Nvim("f.lua", cwd=folder, settle=3) as nvim:
        nvim.send("G0", 0.3)
        nvim.send("\x1bk", 1)  # normal mode
        assert buffer_and_mode(nvim) == (moved_in, "n"), nvim.messages()
        nvim.send("\x1bj", 1)
        assert buffer_and_mode(nvim) == (body, "n"), nvim.messages()

        nvim.send("I", 0.3)
        nvim.send("\x1bk", 1)  # insert mode: stays in it, at the column where it was (gi)
        nvim.send(";", 0.5)
        assert buffer_and_mode(nvim) == (["if x then", "    a()", ";    b()", "end"], "i"), buffer_and_mode(nvim)
        nvim.send("\x7f", 0.5)
        nvim.send("\x1bj", 1)
        assert buffer_and_mode(nvim) == (body, "i"), buffer_and_mode(nvim)
        nvim.send("\x1b", 0.5)

        nvim.send("ggjVj", 0.3)  # visual mode: the selection is kept
        nvim.send("\x1bk", 1)
        lines, mode = buffer_and_mode(nvim)
        assert mode == "V" and [line.strip() for line in lines] == ["a()", "end", "if x then", "b()"], lines
        nvim.send("\x1bj", 1)
        assert buffer_and_mode(nvim) == (body, "V"), nvim.messages()


# A count is how far the lines go, up to the first or last line
LETTERS = ["a", "b", "c", "d", "e", "f", "g", "h"]


def lines_file() -> str:
    folder = workdir("count")
    write(os.path.join(folder, "f.txt"), "\n".join(LETTERS) + "\n")
    return folder


def test_moving_a_line_by_a_count():
    with Nvim("f.txt", cwd=lines_file(), settle=3) as nvim:
        for start, count, move, expected, cursor in (
            ("2G", "3", "\x1bj", "acdebfgh", 5),
            ("", "3", "\x1bk", "abcdefgh", 2),
            ("", "20", "\x1bj", "acdefghb", 8),  # past the last line
            ("", "20", "\x1bk", "bacdefgh", 1),  # past the first
            ("8G", "3", "\x1bk", "bacdhefg", 5),
        ):
            nvim.send(start, 0.3)
            nvim.send(count, 0.3)
            nvim.send(move, 1)
            lines, mode = buffer_and_mode(nvim)
            assert ("".join(lines), mode) == (expected, "n"), (count, move, lines, mode, nvim.messages())
            assert nvim.lua("return vim.fn.line('.')") == cursor, (count, move)
        assert "E16" not in nvim.messages() and "E134" not in nvim.messages(), nvim.messages()


def test_a_count_at_the_edge_is_not_left_for_the_next_command():
    with Nvim("f.txt", cwd=lines_file(), settle=3) as nvim:
        for start, move, expected in (("gg", "\x1bk", LETTERS[1:]), ("G", "\x1bj", LETTERS[1:-1])):
            nvim.send(start, 0.3)
            nvim.send("3", 0.3)
            nvim.send(move, 1)
            nvim.send("dd", 1)  # one line, not three
            assert buffer_and_mode(nvim) == (expected, "n"), (move, buffer_and_mode(nvim), nvim.messages())


def test_moving_a_selection_by_a_count():
    with Nvim("f.txt", cwd=lines_file(), settle=3) as nvim:
        nvim.send("2GVj", 0.5)  # "b" and "c"
        for count, move, expected in (
            ("3", "\x1bj", "adefbcgh"),
            ("2", "\x1bk", "adbcefgh"),
            ("20", "\x1bj", "adefghbc"),
            ("20", "\x1bk", "bcadefgh"),
            ("3", "\x1bk", "bcadefgh"),  # at the edge
        ):
            nvim.send(count, 0.3)
            nvim.send(move, 1)
            lines, mode = buffer_and_mode(nvim)
            assert ("".join(lines), mode) == (expected, "V"), (count, move, lines, mode, nvim.messages())
            assert nvim.lua("return { vim.fn.line('v'), vim.fn.line('.') }") in (
                [expected.index("b") + 1, expected.index("c") + 1],
                [expected.index("c") + 1, expected.index("b") + 1],
            ), (count, move)
        assert "E16" not in nvim.messages() and "E134" not in nvim.messages(), nvim.messages()


def test_the_count_of_an_insert_does_not_move_further():
    # "2i" leaves v:count at 2 in insert mode, where the key moves one line (the text is repeated on leaving it, as ever)
    with Nvim("f.txt", cwd=lines_file(), settle=3) as nvim:
        nvim.send("4G", 0.3)
        nvim.send("2ix", 0.5)
        nvim.send("\x1bk", 1)
        lines, mode = buffer_and_mode(nvim)
        assert (lines, mode) == (["a", "b", "xxd", "c", "e", "f", "g", "h"], "i"), (lines, mode, nvim.messages())


def test_moving_a_closed_fold_by_a_count():
    with Nvim("f.txt", cwd=lines_file(), settle=3) as nvim:
        nvim.send("2Gzf3j", 0.5)  # "b" to "e"
        for count, move, expected in (("20", "\x1bj", "afghbcde"), ("20", "\x1bk", "bcdeafgh")):
            nvim.send(count, 0.3)
            nvim.send(move, 1)
            lines, mode = buffer_and_mode(nvim)
            assert ("".join(lines), mode) == (expected, "n"), (count, move, lines, mode, nvim.messages())


# CORE-26 --------------------------------------------------------------------------------------------------------------
def test_changing_or_breaking_an_indented_line_keeps_its_indentation():
    folder = workdir("autoindent")

    for name in ("f.txt", "f.toml", "f.conf"):  # filetypes without an indent script
        write(os.path.join(folder, name), "    abc\n    x aaaa\n")

        with Nvim(name, cwd=folder, settle=2) as nvim:
            nvim.send("ggcc", 0.5)
            nvim.send("x", 0.5)
            nvim.send(ESC, 0.5)
            nvim.send("2G0fx", 0.3)
            nvim.send("a\r", 0.8)  # <CR> between "x" and " aaaa"
            nvim.send(ESC, 0.5)
            lines = nvim.lua("return vim.api.nvim_buf_get_lines(0, 0, -1, false)")
            assert lines == ["    x", "    x", "    aaaa"], (name, lines)  # as "nvim --clean" does


# CORE-27 --------------------------------------------------------------------------------------------------------------
def mode_of(nvim: Nvim) -> str:
    return nvim.lua("return vim.api.nvim_get_mode().mode")


def test_restoring_a_session_with_a_terminal_leaves_the_file_window_in_normal_mode():
    folder = workdir("termsession")
    write(os.path.join(folder, "f.txt"), "one\n")

    with Nvim("f.txt", cwd=folder, settle=3) as nvim:
        nvim.send(":terminal\r", 2)
        nvim.send("\x1c\x0e", 0.5)  # <C-\><C-n>
        nvim.send(":vsplit f.txt\r", 1)  # the file window is the current one, the terminal window is beside it
        nvim.send(":qa!\r", 2)  # saves the session
        assert nvim.exited()

    with Nvim(cwd=folder, settle=3) as nvim:
        nvim.send(" ps", 4)
        assert nvim.lua("return vim.api.nvim_buf_get_name(0)") == os.path.join(folder, "f.txt")
        assert mode_of(nvim) == "n", mode_of(nvim)
        nvim.send("dd", 0.5)
        assert nvim.lua("return vim.api.nvim_buf_get_lines(0, 0, -1, false)") == [""], "keys were typed into the file"
        assert not nvim.lua("return vim.bo.modified and vim.api.nvim_buf_get_lines(0, 0, -1, false)[1] ~= ''")


def test_a_new_terminal_still_starts_in_terminal_mode():
    folder = workdir("termmode")

    with Nvim(cwd=folder, settle=3) as nvim:
        nvim.send(":terminal\r", 2)
        assert mode_of(nvim) == "t", mode_of(nvim)
        nvim.send(ESC, 0.5)  # leaves terminal mode (core/keymap/common.lua)
        assert mode_of(nvim) == "nt", mode_of(nvim)


# CORE-28 --------------------------------------------------------------------------------------------------------------
def test_the_split_keys_for_a_new_file_take_the_name_which_is_typed():
    folder = workdir("split")
    write(os.path.join(folder, "f.txt"), "x\n")

    with Nvim("f.txt", cwd=folder, settle=3) as nvim:
        for keys, name, wins in ((" wvS", "new1.txt", 2), (" wsP", "new2.txt", 3)):
            nvim.send(keys, 0.5)
            nvim.send(f"{name}\r", 1.5)
            assert nvim.lua("return vim.fn.fnamemodify(vim.api.nvim_buf_get_name(0), ':t')") == name, nvim.messages()
            assert nvim.lua("return #vim.api.nvim_tabpage_list_wins(0)") == wins, nvim.messages()
        assert "E492" not in nvim.messages(), nvim.messages()


def test_a_new_terminal_takes_insert_mode_only_where_the_cursor_is():
    """A debugger starts its program's terminal through nvim_buf_call: the user stays in the source file, and must not
    be left in insert mode there."""
    with Nvim(cwd=workdir("terminal-mode"), settle=2) as nvim:
        nvim.lua("vim.cmd('enew')")
        nvim.lua("""
            local hidden = vim.api.nvim_create_buf(false, true)
            vim.api.nvim_buf_call(hidden, function() vim.fn.jobstart({ "sleep", "5" }, { term = true }) end)
        """)
        time.sleep(1)
        assert nvim.lua("return vim.api.nvim_get_mode().mode") == "n", nvim.lua("return vim.api.nvim_get_mode().mode")

        # what is typed ahead of such a terminal stays commands, not text in the file
        nvim.lua("""
            vim.cmd("enew")
            vim.api.nvim_buf_set_lines(0, 0, -1, false, { "class A {}" })
            vim.keymap.set("n", "Q", function()
                local hidden = vim.api.nvim_create_buf(false, true)
                vim.api.nvim_buf_call(hidden, function() vim.fn.jobstart({ "sleep", "5" }, { term = true }) end)
            end, { buffer = true })
        """)
        nvim.send("QoHELLO\x1b", wait=1)
        lines = nvim.lua("return vim.api.nvim_buf_get_lines(0, 0, -1, false)")
        assert lines == ["class A {}", "HELLO"], lines

        nvim.send(":terminal\r", wait=1)
        assert nvim.lua("return vim.api.nvim_get_mode().mode") == "t"

        # keys which are already waiting, as from a paste or a macro, belong to the shell
        nvim.send("exit\r", wait=1)
        nvim.send("\r", wait=1)  # closes the ended terminal
        nvim.send(":terminal\recho ab$((1+1))\r", wait=2)
        shell = nvim.lua("return table.concat(vim.api.nvim_buf_get_lines(0, 0, -1, false), '\\n')")
        assert "ab2" in shell, shell
