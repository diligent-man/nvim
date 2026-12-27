"""Completion and snippets (review: completion.md)."""
import time

from drive import ESC, Nvim, workdir, write

TAB, CR, DOWN = "\t", "\r", "\x1b[B"

MENUS = """
    return { builtin = vim.fn.pumvisible(), blink = require("blink.cmp").is_menu_visible() }
"""


def project(files: dict) -> str:
    folder = workdir("completion")
    write(f"{folder}/.git/HEAD", "ref: refs/heads/main\n")
    for path, text in files.items():
        write(f"{folder}/{path}", text)
    return folder


def lines(nvim: Nvim) -> list:
    return nvim.lua("return vim.api.nvim_buf_get_lines(0, 0, -1, false)")


def lua_file():
    # A table of its own: the sandbox is read-only, so lua_ls cannot generate its builtin library there
    return project({"a.lua": "local tbl = { alpha = 1, beta = 2, gamma = 3 }\n"})


def wait_for_lua_ls(nvim: Nvim):
    nvim.wait_for("return #vim.lsp.get_clients({ bufnr = 0, name = 'lua_ls' }) > 0")
    nvim.wait_for("return vim.fn.exists('#LspSignature') == 1 and #vim.api.nvim_get_autocmds({ group = 'LspSignature', buffer = 0 }) > 0")  # LspAttach is done
    # The workspace is loaded once lua_ls answers a completion request with items
    nvim.wait_for("""
        local params = vim.lsp.util.make_position_params(0, "utf-16")
        local result = vim.lsp.buf_request_sync(0, "textDocument/completion", params, 3000)
        for _, response in pairs(result or {}) do
            local items = response.result and (response.result.items or response.result)
            if items and #items > 0 then
                return true
            end
        end
    """, timeout=60)


def type_member_access(nvim: Nvim) -> str:
    """Type "tbl." on a new line and return the label of the first item of blink's menu."""
    nvim.send("o", wait=0.3)
    for key in "tbl.":
        nvim.send(key, wait=0.1)
    return nvim.wait_for("""
        local cmp = require("blink.cmp")
        local items = require("blink.cmp.completion.list").items
        if cmp.is_menu_visible() and items[1] and items[1].source_id == "lsp" then
            return items[1].label
        end
    """, timeout=15)


# CMP-1 ----------------------------------------------------------------------------------------------------------------
def test_typing_opens_only_blinks_menu():
    with Nvim("a.lua", cwd=lua_file()) as nvim:
        wait_for_lua_ls(nvim)
        type_member_access(nvim)
        time.sleep(1)  # an absence cannot be polled: give the built-in menu the time it would need
        assert nvim.lua(MENUS) == {"builtin": 0, "blink": True}, nvim.lua(MENUS)


def test_tab_accepts_the_first_item():
    with Nvim("a.lua", cwd=lua_file()) as nvim:
        wait_for_lua_ls(nvim)
        first = type_member_access(nvim)
        nvim.send(TAB, wait=1.5)
        line = lines(nvim)[1]
        assert line == f"tbl.{first}", (first, line)


def test_cr_accepts_the_selected_item():
    with Nvim("a.lua", cwd=lua_file()) as nvim:
        wait_for_lua_ls(nvim)
        type_member_access(nvim)
        nvim.send(DOWN, wait=0.5)
        nvim.send(DOWN, wait=0.5)
        second = nvim.lua("return require('blink.cmp.completion.list').get_selected_item().label")
        nvim.send(CR, wait=1.5)
        text = lines(nvim)
        assert len(text) == 2 and text[1] == f"tbl.{second}", (second, text)


def test_cr_without_a_selection_is_a_new_line():
    with Nvim("a.lua", cwd=lua_file()) as nvim:
        wait_for_lua_ls(nvim)
        type_member_access(nvim)
        nvim.send(CR, wait=1.5)
        text = lines(nvim)
        assert len(text) == 3 and text[1] == "tbl." and text[2].strip() == "", text


def test_cr_and_tab_without_a_menu_keep_their_meaning():
    with Nvim("a.lua", cwd=lua_file()) as nvim:
        wait_for_lua_ls(nvim)
        nvim.send("o", wait=0.3)
        nvim.send("{", wait=0.5)  # nvim-autopairs adds "}" and <CR> opens the pair
        nvim.send(CR, wait=1)
        nvim.send(TAB, wait=0.5)
        nvim.send("1", wait=0.5)
        text = lines(nvim)
        assert text[1] == "{" and text[3] == "}" and text[2] == " " * 8 + "1", text


# The agentic prompt completes "@file" with the built-in menu (agentic.nvim's own omnifunc)
def test_agentic_file_picker_menu_is_not_doubled():
    folder = project({"alpha.txt": "a\n", "beta.txt": "b\n"})

    with Nvim(cwd=folder) as nvim:
        nvim.lua("""
            require("lazy").load({ plugins = { "agentic.nvim" } })
            vim.cmd("enew")
            vim.bo.buftype = "nofile"
            vim.bo.filetype = "AgenticInput"
            require("agentic.ui.file_picker"):new(vim.api.nvim_get_current_buf())
        """)
        nvim.send("i", wait=0.3)
        nvim.send("@", wait=1)
        nvim.send("a", wait=0.2)
        nvim.send("l", wait=2)
        assert nvim.lua(MENUS) == {"builtin": 1, "blink": False}, nvim.lua(MENUS)
        nvim.send(TAB, wait=1.5)  # agentic's accept key
        assert lines(nvim) == ["@alpha.txt "], lines(nvim)


def test_agentic_slash_command_menu_is_not_doubled():
    with Nvim(cwd=project({})) as nvim:
        nvim.lua("""
            require("lazy").load({ plugins = { "agentic.nvim" } })
            vim.cmd("enew")
            vim.bo.buftype = "nofile"
            vim.bo.filetype = "AgenticInput"
            local buf = vim.api.nvim_get_current_buf()
            local slash = require("agentic.acp.slash_commands")
            slash.setup_completion(buf)
            slash.setCommands(buf, { { name = "compact", description = "d" } })
        """)
        nvim.send("i", wait=0.3)
        for key in "/com":
            nvim.send(key, wait=1)
        # blink draws the commands (plugins/agentic/slash_menu.lua); the plugin's own popup is off
        assert nvim.lua(MENUS) == {"builtin": 0, "blink": True}, nvim.lua(MENUS)


# CMP-2 ----------------------------------------------------------------------------------------------------------------
def test_var_snippet_fills_type_name_value():
    with Nvim("a.lua", cwd=project({"a.lua": "\n"})) as nvim:
        result = nvim.lua("""
            local ls = require("luasnip")
            local found = {}
            for _, snippet in ipairs(ls.get_snippets("lua")) do
                if snippet.trigger == "var" then
                    table.insert(found, snippet)
                end
            end
            return #found
        """)
        assert result == 1, result

        for is_local, expected in ((True, "local name = val"), (False, "name = val")):
            nvim.lua("vim.api.nvim_buf_set_lines(0, 0, -1, false, { '' })")
            nvim.send("ivar", wait=1)
            nvim.lua("require('blink.cmp').hide() require('luasnip').expand()")
            nvim.wait_for("return require('luasnip').jumpable(1)")
            if not is_local:
                nvim.lua("require('luasnip').change_choice(1)")
                nvim.wait_for("return vim.api.nvim_buf_get_lines(0, 1, 2, false)[1] == 'name = val'")
            text = lines(nvim)
            nvim.send(ESC, wait=0.5)
            nvim.lua("require('luasnip').unlink_current()")
            assert text == ["---@type dtype", expected], text


# Typing into a placeholder must not open a menu that takes over <C-j> / <C-k> (review round 1)
def expand_var(nvim: Nvim):
    nvim.lua("vim.api.nvim_buf_set_lines(0, 0, -1, false, { '' })")
    nvim.send("ivar", wait=1)
    nvim.lua("require('blink.cmp').hide() require('luasnip').expand()")
    nvim.wait_for("return require('luasnip').jumpable(1)")


def cursor_line(nvim: Nvim) -> int:
    return nvim.lua("return vim.api.nvim_win_get_cursor(0)[1]")


def test_jump_keys_jump_while_typing_in_a_placeholder():
    with Nvim("a.lua", cwd=project({"a.lua": "\n"})) as nvim:
        expand_var(nvim)
        nvim.send("tab", wait=1.5)  # replaces the selected placeholder; "tab" has completion items of its own
        assert lines(nvim) == ["---@type tab", "local name = val"], lines(nvim)
        assert nvim.lua(MENUS) == {"builtin": 0, "blink": False}, nvim.lua(MENUS)

        nvim.send("\n", wait=1)  # <C-j>: forward
        assert cursor_line(nvim) == 2, (cursor_line(nvim), lines(nvim))
        assert lines(nvim) == ["---@type tab", "local name = val"], lines(nvim)

        nvim.send("va", wait=1.5)
        assert lines(nvim) == ["---@type tab", "local va = val"], lines(nvim)
        nvim.send("\x0b", wait=1)  # <C-k>: backward
        assert cursor_line(nvim) == 1, (cursor_line(nvim), lines(nvim))
        assert lines(nvim) == ["---@type tab", "local va = val"], lines(nvim)


def test_menu_shows_again_at_the_exit_node_of_a_finished_snippet():
    with Nvim("a.py", cwd=project({"a.py": "\n"})) as nvim:
        nvim.send("idef", wait=1)
        nvim.lua("require('blink.cmp').hide() require('luasnip').expand()")
        nvim.wait_for("return require('luasnip').jumpable(1)")
        assert len(lines(nvim)) > 2, lines(nvim)  # a multi-line snippet

        # Through every placeholder to the exit node
        nvim.wait_for("""
            local ls = require("luasnip")
            local node = ls.session.current_nodes[vim.api.nvim_get_current_buf()]
            if node and node.pos == 0 then
                return true
            end
            ls.jump(1)
        """)
        nvim.send(ESC, wait=0.5)
        nvim.send("a", wait=0.3)  # insert again, at the exit node
        nvim.send(" de", wait=0.5)
        # The finished snippet is still "active" for LuaSnip, but nothing is left to jump to
        nvim.wait_for("return require('blink.cmp').is_menu_visible()", timeout=15)
        assert nvim.lua("return require('luasnip').session.current_nodes[vim.api.nvim_get_current_buf()].pos") == 0


def test_menu_still_shows_when_no_jump_is_pending():
    with Nvim("a.lua", cwd=project({"a.lua": "\n"})) as nvim:
        # The word "var" can be expanded to a snippet, which is not a pending jump
        nvim.send("ivar", wait=0.3)
        nvim.wait_for("return require('blink.cmp').is_menu_visible()", timeout=15)
        assert nvim.lua("return require('luasnip').locally_jumpable(1)") is False


# CMP-3 ----------------------------------------------------------------------------------------------------------------
def test_python_snippets_are_registered_once():
    with Nvim("a.py", cwd=project({"a.py": "\n"})) as nvim:
        found = nvim.lua("""
            local found = {}
            for _, snippet in ipairs(require("luasnip").get_snippets("python")) do
                if snippet.trigger == "def" or snippet.trigger == "cls" then
                    table.insert(found, snippet.trigger .. ": " .. table.concat(snippet.description, " "))
                end
            end
            table.sort(found)
            return found
        """)

    # friendly-snippets has its own "def" and "cls"-like entries in another list (from_vscode)
    assert found == ["cls: Define class", "def: Define function"], found


# CMP-8 ----------------------------------------------------------------------------------------------------------------
def test_expanded_python_snippets_are_valid_code():
    with Nvim("a.py", cwd=project({"a.py": "\n"})) as nvim:
        for trigger in ("__", "def"):  # the others have placeholders without text
            nvim.lua("vim.api.nvim_buf_set_lines(0, 0, -1, false, { '' })")
            nvim.send(f"i{trigger}", wait=1)
            nvim.lua("require('blink.cmp').hide() require('luasnip').expand()")
            nvim.wait_for("return require('luasnip').jumpable(1)")
            nvim.send(ESC, wait=0.5)
            nvim.lua("require('luasnip').unlink_current()")
            code = "\n".join(lines(nvim))
            try:
                compile(code, f"<{trigger}>", "exec")
            except SyntaxError as error:
                raise AssertionError(f"the snippet {trigger!r} expands to invalid code: {error}\n{code}")


# CMP-5 ----------------------------------------------------------------------------------------------------------------
# <Tab> takes the best match, not the alphabetically first loose one
def test_tab_takes_the_best_match_on_the_command_line():
    folder = project({name: "x\n" for name in ("test.py", "attest.py", "notes.txt", "draft-notes.txt")})

    with Nvim(cwd=folder, settle=4) as nvim:
        completed = []
        for typed in (":!ls test", ":e test", ":e note"):
            nvim.send(typed, wait=1)
            nvim.send(TAB, wait=1.5)
            completed.append(nvim.expr("getcmdline()"))
            nvim.send(ESC, wait=0.5)

    assert completed == ["!ls test.py", "e test.py", "e notes.txt"], completed
