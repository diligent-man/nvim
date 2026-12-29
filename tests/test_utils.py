"""Shared utilities: mapping options, no global names (review: core.md CORE-8, utilities.md UTIL-2 and UTIL-3)."""
import json
import os
import re
import subprocess

from drive import Nvim, workdir, write, REPO, read

LOAD_EVERY_PLUGIN = """
    local names = {}
    for name in pairs(require("lazy.core.config").plugins) do
        table.insert(names, name)
    end
    require("lazy").load({ plugins = names, wait = true })
"""

# Globals that plugins make (git-dashboard-nvim, plenary, telescope, mason-lspconfig, mini.icons), not the config.
# Everything else is a name the config defined by accident: an alias like `fn`, a constant like `COLORS`, a flag.
PLUGIN_GLOBALS = {
    "MiniIcons", "M", "Utils", "Config", "Git", "Heatmap", "HeatmapUtils", "Highlights", "TelescopeGlobalState", "_",
    "_PlenaryLeafTable", "_TelescopeConfigurationPickers", "_TelescopeConfigurationValues", "_TelescopeFileBrowserConfig",
    "copcall", "coxpcall", "mason_lspconfig_completion",
}


def project(files: dict) -> str:
    folder = workdir("utils")
    write(f"{folder}/.git/HEAD", "ref: refs/heads/main\n")
    for path, text in files.items():
        write(f"{folder}/{path}", text)
    return folder


def globals_of_plain_neovim() -> set:
    """The global names of `nvim --clean`: what Neovim and its runtime define themselves."""
    result = subprocess.run(
        ["nvim", "--clean", "--headless", "-c", "lua io.write(vim.json.encode(vim.tbl_keys(_G)))", "-c", "qa!"],
        capture_output=True, text=True, timeout=60,
    )
    return set(json.loads(result.stdout or result.stderr))


# CORE-8 ---------------------------------------------------------------------------------------------------------------
def maparg(nvim: Nvim, mode: str, lhs: str, buffer: bool = False) -> dict:
    return nvim.lua(f"""
        local maps = {{}}
        local list = {'vim.api.nvim_buf_get_keymap(0, "%s")' % mode if buffer else 'vim.api.nvim_get_keymap("%s")' % mode}
        local wanted = vim.api.nvim_replace_termcodes({json.dumps(lhs)}, true, true, true)
        for _, map in ipairs(list) do
            if vim.api.nvim_replace_termcodes(map.lhs, true, true, true) == wanted then
                return {{ silent = map.silent, noremap = map.noremap }}
            end
        end
        return vim.NIL
    """)


def test_mappings_made_by_the_loops_are_silent():
    folder = project({"a.lua": "local a = 1\nreturn a\n"})

    with Nvim("a.lua", cwd=folder, settle=8) as nvim:
        nvim.lua(LOAD_EVERY_PLUGIN)
        nvim.wait_for("return #vim.lsp.get_clients({ bufnr = 0, name = 'lua_ls' }) > 0", timeout=60)
        nvim.wait_for("return #vim.api.nvim_get_autocmds({ group = 'LspSignature', buffer = 0 }) > 0")

        # One mapping of each keymap file that has a loop
        wanted = [
            ("n", "<Space>wsp", False),  # core/keymap/windows.lua
            ("n", "<Space>tS", False),  # core/keymap/toggling.lua
            ("n", "<Space>qq", False),  # core/keymap/common.lua
            ("n", "<Space>fff", False),  # telescope
            ("n", "<Space>aa", False),  # agentic
            ("n", "<Space>C]", False),  # todo-comments
            ("n", "<Space>Mt", False),  # markview
            ("n", "<Space>mam", False),  # mason
            ("i", "<C-l>", False),  # luasnip <C-l>
            ("n", "<C-b>", False),  # file tree <C-b>
            ("n", "<A-i>", True),  # LSP <A-i>, set per buffer
        ]
        lacking = []
        for mode, lhs, buffer in wanted:
            found = maparg(nvim, mode, lhs, buffer)
            if found is None or found["silent"] != 1 or found["noremap"] != 1:
                lacking.append((mode, lhs, found))
        assert not lacking, lacking


def test_mappings_that_must_show_the_command_line_stay_loud():
    with Nvim(cwd=project({}), settle=6) as nvim:
        for lhs in ("<Space>wv<S-s>", "<Space>ws<S-p>"):
            found = maparg(nvim, "n", lhs)
            assert found is not None and found["silent"] == 0 and found["noremap"] == 1, (lhs, found)


# UTIL-3 ---------------------------------------------------------------------------------------------------------------
def test_config_defines_no_global_names():
    plain = globals_of_plain_neovim()
    folder = project({"a.lua": "local a = 1\nreturn a\n"})

    with Nvim("a.lua", cwd=folder, settle=8) as nvim:
        nvim.lua(LOAD_EVERY_PLUGIN)
        nvim.wait_for("return #vim.lsp.get_clients({ bufnr = 0, name = 'lua_ls' }) > 0", timeout=60)
        names = set(nvim.lua("return vim.tbl_keys(_G)"))

    extra = sorted(names - plain - PLUGIN_GLOBALS)
    assert not extra, extra


# UTIL-2 ---------------------------------------------------------------------------------------------------------------
def test_unused_helper_modules_are_gone():
    repo = os.path.join(os.environ["HOME"], ".config", "nvim", "lua")
    for module in ("ext_vim_lua", "ext_lua/iterator.lua", "ext_lua/str_ops.lua", "ext_lua/dict_ops.lua"):
        assert not os.path.exists(os.path.join(repo, module)), module


def test_notifier_and_std_path_work_without_the_helper_modules():
    with Nvim(cwd=project({}), settle=6) as nvim:
        # Notifier: levels are checked and the message is sent
        assert nvim.lua("""
            vim.cmd("messages clear")
            local notifier = require("utils.Notifier").Notifier.new()
            notifier:notify("hello", "warn")
            local ok, err = pcall(notifier.notify, notifier, "x", "nonsense")
            return {
                shown = vim.fn.execute("messages"):match("WARN: hello") ~= nil,
                ok = ok,
                err = tostring(err):match("Invalid level[^\\n]*"),
            }
        """) == {
            "shown": True, "ok": False,
            "err": 'Invalid level. Should be in ["DEBUG","ERROR","INFO","OFF","TRACE","WARN"]',
        }

        # StdPath: keys are checked and the "_dirs" ones redirect with a warning
        assert nvim.lua("""
            local std = require("utils.StdPath").StdPath.new()
            local ok = pcall(function() return std.nonsense end)
            return { config = std.config == vim.fn.stdpath("config"), ok = ok }
        """) == {"config": True, "ok": False}


# UTIL-3: code that used the global aliases must still run ----------------------------------------------------------------
def test_scrolloff_follows_the_window_height():
    with Nvim(cwd=project({}), settle=4) as nvim:
        nvim.send(":split\r", wait=1)
        windows = nvim.lua("""
            local sizes = {}
            for _, win in ipairs(vim.api.nvim_tabpage_list_wins(0)) do
                table.insert(sizes, { vim.api.nvim_win_get_height(win), vim.wo[win].scrolloff })
            end
            return sizes
        """)
        assert len(windows) == 2 and all(scrolloff == int(height * 0.2) for height, scrolloff in windows), windows


def test_the_emoji_picker_puts_the_emoji_into_the_buffer():
    folder = project({"f.txt": "x\n"})

    with Nvim("f.txt", cwd=folder, settle=5) as nvim:
        nvim.send(":Telescope emoji\r", wait=3)
        nvim.send("grinning", wait=1.5)
        nvim.send("\r", wait=1.5)
        line = nvim.lua("return vim.api.nvim_buf_get_lines(0, 0, 1, false)[1]")
        assert line != "x" and line.startswith("x") and len(line) > 1, (line, nvim.messages())


def test_every_unpack_is_table_unpack():
    """Neovim's LuaJIT is Lua 5.1, which has no table.unpack: it is defined at the start."""
    bare = []
    for top in ("lua", "local"):
        for folder, _, names in os.walk(os.path.join(REPO, top)):
            for name in names:
                if name.endswith(".lua"):
                    for number, line in enumerate(read(os.path.join(folder, name)).splitlines(), 1):
                        # not the line which defines it, and not a word in a comment such as "unpacked"
                        if re.search(r"(?<![.\w])unpack\(", line) and not line.lstrip().startswith("--"):
                            bare.append(f"{name}:{number}")

    with Nvim(cwd=workdir("unpack"), settle=2) as nvim:
        same = nvim.lua("return table.unpack == unpack")

    assert same is True and not bare, (same, bare)

