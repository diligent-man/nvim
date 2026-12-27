"""What differs on Windows, where the same config files are used. The tests run on Linux and pretend: vim.fn.has
answers "win32", and the modules are loaded again."""
import os

from drive import Nvim, workdir

AS_WINDOWS = r"""
    local has = vim.fn.has
    vim.fn.has = function(feature)
        if feature == "win32" then return 1 end
        return has(feature)
    end
    package.loaded["utils.constant"], package.loaded["utils.path"] = nil, nil
"""


def windows(code: str):
    with Nvim(cwd=workdir("windows")) as nvim:
        return nvim.lua(AS_WINDOWS + code)


def test_local_bin_uses_backslashes():
    local_bin = windows('return require("utils.constant").LOCAL_BIN')

    assert local_bin == os.path.join(os.environ["HOME"], ".local", "bin").replace("/", "\\")


def test_backup_name_has_no_drive_colon():
    name = windows(r'return require("utils.path").encode_path("C:\\work/a.txt")')

    assert name == "C%%work%a.txt"


def test_backup_name_on_linux_keeps_colon_and_backslash():
    with Nvim(cwd=workdir("windows")) as nvim:
        name = nvim.lua(r'return require("utils.path").encode_path("/work/a:b\\c")')

    assert name == r"%work%a:b\c"


def test_bash_installer_is_not_run():
    result = windows(r"""
        local ran, warnings = 0, {}
        vim.system = function() ran = ran + 1 end
        vim.notify = function(msg, level)
            if level == vim.log.levels.WARN then table.insert(warnings, msg) end
        end
        package.loaded["plugins.mason_lspconfig.utils.manual_install"] = nil
        require("plugins.mason_lspconfig.utils.manual_install").ensure_installed("jdtls",
            { version = "v1", manual = { cmd = "no-such-server", script = "scripts/install_jdtls.sh" } })
        return { ran = ran, warnings = warnings }
    """)

    assert result["ran"] == 0
    assert len(result["warnings"]) == 1 and "no-such-server" in result["warnings"][0]
