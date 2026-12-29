"""Java: the options of javaide.nvim (local/javaide.nvim) and their way from the plugin spec to what uses them."""
import os

from drive import REPO, Nvim, read, workdir

SAID = "vim.api.nvim_exec2('messages', { output = true }).output"


def test_without_options_everything_is_as_before():
    with Nvim(cwd=workdir("java-options"), settle=2) as nvim:
        found = nvim.lua("""
            local javaide = require("javaide")
            javaide.setup()
            local java = javaide.get()
            return { java.keymaps.keys.run, java.keymaps.keys.run_window, java.config:command("/data"),
                java.session.port, java.run_window.height, java.config.format_profile }
        """)

    run, window, command, port, height, profile = found
    assert (run, window, port, height) == ("<leader>jr", "<M-2>", 5005, 0.3), found
    assert "--jvm-arg=-Xmx4G" in command, command
    assert profile.endswith("/local/javaide.nvim/misc/eclipse-format.xml") and os.path.isfile(
        os.path.join(REPO, "local/javaide.nvim/misc/eclipse-format.xml")), profile


def test_options_reach_what_uses_them():
    with Nvim(cwd=workdir("java-options"), settle=2) as nvim:
        found = nvim.lua("""
            local javaide = require("javaide")
            javaide.setup({
                jdtls = { max_heap = "1G", jvm_dir = "/nowhere", format_profile = "/my/format.xml" },
                debug = { attach_port = 6006 },
                run_window = { height = 0.5 },
                spring = { enabled = false },
            })
            local java = javaide.get()
            local bundles = vim.tbl_map(function(provider)
                return provider.package or provider.PACKAGE
            end, java.config.providers)
            return { java.config:command("/data"), java.session.port, java.run_window.height, java.config.format_profile,
                java.config.jdks.jvm_dir, bundles }
        """)

    command, port, height, profile, jvm_dir, bundles = found
    assert "--jvm-arg=-Xmx1G" in command, command
    assert (port, height, profile, jvm_dir) == (6006, 0.5, "/my/format.xml", "/nowhere"), found
    assert bundles == ["java-debug-adapter", "java-test"], bundles  # nothing of Spring


def test_the_data_folder():
    with Nvim(cwd=workdir("java-options"), settle=2) as nvim:
        found = nvim.lua("""
            local javaide = require("javaide")
            local function folders(options)
                javaide.setup(options)
                local config = javaide.get().config
                return { config.lombok.fallback_dir, config.providers[1].share }
            end
            return { vim.fn.stdpath("data"), folders({ spring = { enabled = false } }),
                folders({ spring = { enabled = false }, data_dir = "/nowhere" }) }
        """)

    data, default, given = found
    assert default == [f"{data}/java", f"{data}/mason/share"], found
    assert given == ["/nowhere/java", "/nowhere/mason/share"], found


def test_the_cache_folder():
    with Nvim(cwd=workdir("java-options"), settle=2) as nvim:
        found = nvim.lua("""
            local javaide = require("javaide")
            local function base(options)
                javaide.setup(options)
                return javaide.get().config.workspace.base
            end
            local cache = vim.env.XDG_CACHE_HOME or (vim.uv.os_homedir() .. "/.cache")
            return { cache, base({ spring = { enabled = false } }),
                base({ spring = { enabled = false }, cache_dir = "/nowhere" }) }
        """)

    cache, default, given = found
    assert default == f"{cache}/jdtls" and given == "/nowhere/jdtls", found


def test_keys_are_renamed_or_left_out():
    with Nvim(cwd=workdir("java-options"), settle=2) as nvim:
        found = nvim.lua("""
            local javaide = require("javaide")
            javaide.setup({
                keys = { run = "<F9>", run_window = "<F4>", format = false, goals = false },
                spring = { enabled = false },
            })
            for _, key in ipairs({ "<leader>jg", "<M-2>" }) do
                pcall(vim.keymap.del, "n", key)
            end
            local keymaps = javaide.get().keymaps
            keymaps:global_keys()
            keymaps:attach({}, vim.api.nvim_get_current_buf())
            local found = {}
            for _, key in ipairs({ "<F9>", "<F4>", "<leader>jr", "gbf", "<leader>jg", "<leader>jt" }) do
                found[#found + 1] = vim.fn.maparg((key:gsub("<leader>", vim.g.mapleader)), "n", false, true).desc or ""
            end
            return found
        """)

    assert found == ["Run main class", "Run window", "", "", "", "Run test method"], found


def test_a_name_which_is_no_option_is_said():
    with Nvim(cwd=workdir("java-options"), settle=2) as nvim:
        nvim.lua("require('javaide').setup({ keys = { runn = 'x' }, run_windows = {}, spring = { enabled = false } })")
        said = nvim.messages()

    assert "[java] unknown option: keys.runn, run_windows" in said, said


def test_the_plugin_uses_nothing_of_the_config():
    folder = os.path.join(REPO, "local", "javaide.nvim", "lua")
    found = [name for parent, _, names in os.walk(folder) for name in names
             if 'require("utils' in read(os.path.join(parent, name))
             or 'require("plugins' in read(os.path.join(parent, name))]
    assert os.path.isdir(folder) and not found, found
