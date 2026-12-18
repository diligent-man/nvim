"""A plugin which is missing or broken costs its own features only: the core config still loads (review: core.md,
CORE-19). Each test starts a copy of the config with something broken in it.
"""
import contextlib
import os
import shutil

from drive import REPO, Nvim, read, workdir, write

# What core sets: options, a command, a keymap, the save-on-quit and the secrets which are not backed up
CORE = """
    return {
        autowriteall = vim.o.autowriteall,
        command = vim.fn.exists(":H") == 2,
        clipboard = vim.o.clipboard ~= "",
        keymap = vim.fn.maparg("<leader>qq", "n") ~= "",
        secrets = vim.o.backupskip:find("%*/%.env%*") ~= nil,
        backups = vim.o.backupdir:find("/backup//", 1, true) ~= nil,
    }
"""


@contextlib.contextmanager
def changed_config(path: str, old: str, new: str, env: dict = {}):
    """Run nvim on a copy of the config with one text replaced (and these variables set)."""
    home = workdir("config")
    config = os.path.join(home, "nvim")
    shutil.copytree(os.path.join(REPO, "lua"), os.path.join(config, "lua"))
    shutil.copytree(os.path.join(REPO, "queries"), os.path.join(config, "queries"))
    for name in ("init.lua", "lazy-lock.json"):
        shutil.copyfile(os.path.join(REPO, name), os.path.join(config, name))
    file = os.path.join(home, "nvim", path)
    text = read(file)
    assert old in text, old
    write(file, text.replace(old, new))

    before = dict(os.environ)
    os.environ.update(env, XDG_CONFIG_HOME=home)
    try:
        with Nvim(cwd=workdir("broken"), settle=4) as nvim:
            yield nvim
    finally:
        os.environ.clear()
        os.environ.update(before)


def assert_core(nvim: Nvim):
    state = nvim.lua(CORE)
    assert all(state.values()) and len(state) == 6, (state, nvim.messages())


def test_missing_colorscheme():
    with changed_config("lua/utils/PluginManager.lua", "dracula_pro_van_helsing_custom", "not_installed") as nvim:
        assert_core(nvim)
        assert "not_installed" in nvim.messages(), nvim.messages()
        # the rest of the plugin manager's setup still ran
        border = nvim.lua("return vim.api.nvim_get_hl(0, { name = 'FloatBorder' }).fg ~= nil")
        assert border, nvim.messages()


def test_incomplete_plugin_manager():
    # the folder of an interrupted clone: there, but without the plugin manager in it
    empty = workdir("lazy")
    with changed_config("lua/utils/PluginManager.lua", 'StdPath.new().data .. "/lazy/lazy.nvim"', f'"{empty}"') as nvim:
        assert_core(nvim)
        assert "module 'lazy' not found" in nvim.messages(), nvim.messages()


def test_no_git_to_get_the_plugin_manager():
    # as on a new machine without git: a PATH with nvim only, and no plugin manager yet
    path = workdir("path")
    os.symlink(shutil.which("nvim"), os.path.join(path, "nvim"))
    missing = os.path.join(workdir("lazy"), "lazy.nvim")
    old = 'StdPath.new().data .. "/lazy/lazy.nvim",'
    with changed_config("lua/utils/PluginManager.lua", old, f'"{missing}",', {"PATH": path}) as nvim:
        assert_core(nvim)
        assert "git" in nvim.messages(), nvim.messages()


def test_failing_git_to_get_the_plugin_manager():
    # a git which is there and fails, as without network: the editor must not end (CORE-23)
    path = workdir("path")
    os.symlink(shutil.which("nvim"), os.path.join(path, "nvim"))
    write(os.path.join(path, "git"), "#!/bin/sh\necho 'fatal: unable to access the repository' >&2\nexit 128\n")
    os.chmod(os.path.join(path, "git"), 0o755)
    missing = os.path.join(workdir("lazy"), "lazy.nvim")
    old = 'StdPath.new().data .. "/lazy/lazy.nvim",'
    with changed_config("lua/utils/PluginManager.lua", old, f'"{missing}",', {"PATH": path}) as nvim:
        assert_core(nvim)
        assert "Failed to clone lazy.nvim" in nvim.messages(), nvim.messages()
        assert "unable to access" in nvim.messages(), nvim.messages()
