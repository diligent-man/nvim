"""Plugin versions and specs (review: platform.md, sessions-and-chat.md)."""
import json
import os
import subprocess

from drive import REPO, STATE, Nvim, read, workdir, write

SPECS = """
    local specs = {}
    for name, plugin in pairs(require("lazy.core.config").plugins) do
        specs[name] = { commit = plugin.commit, dir = plugin.dir, pin = plugin.pin == true }
    end
    return specs
"""
# The user's own theme, developed alongside, the plugin manager, and the plugin which is part of this repository
UNPINNED = {"dracula-pro.nvim", "lazy.nvim", "javaide.nvim"}


def specs() -> dict:
    with Nvim(cwd=workdir("specs"), settle=2) as nvim:
        return nvim.lua(SPECS)


# PLAT-1 ---------------------------------------------------------------------------------------------------------------
def test_commits_match_the_lock_and_what_is_installed():
    lock = json.loads(read(os.path.join(REPO, "lazy-lock.json")))
    found = specs()
    wrong = []

    for name, spec in found.items():
        if not spec.get("commit"):
            continue
        head = subprocess.run(["git", "-C", spec["dir"], "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
        if not (spec["commit"] == lock[name]["commit"] == head):
            wrong.append(f"{name}: spec {spec['commit']}, lock {lock[name]['commit']}, installed {head}")

    assert not wrong, "\n".join(wrong)
    for name in ("telescope.nvim", "mason-lspconfig.nvim", "persistence.nvim", "hlchunk.nvim"):
        assert found[name].get("commit"), f"{name} has no commit"


# PLAT-2 ---------------------------------------------------------------------------------------------------------------
def test_third_party_plugins_are_pinned():
    unpinned = {name for name, spec in specs().items() if not spec["pin"]}
    assert unpinned == UNPINNED, (
        f"pin it or add it to UNPINNED: unpinned now {sorted(unpinned - UNPINNED)}, "
        f"pinned but listed in UNPINNED {sorted(UNPINNED - unpinned)}"
    )


# SES-1 ----------------------------------------------------------------------------------------------------------------
def test_session_spec_loads_before_the_plugin_is_installed():
    script = os.path.join(workdir("persistence"), "spec.lua")
    write(script, f"""
        vim.opt.runtimepath:prepend("{REPO}")
        local ok, result = pcall(require, "plugins.persistence")
        io.write(ok and ("keys " .. #result[1].keys) or result)
    """)
    result = subprocess.run(["nvim", "--clean", "--headless", "-c", f"luafile {script}", "-c", "qa!"],
                            capture_output=True, text=True, timeout=60)
    assert result.stdout == "keys 4", result.stdout + result.stderr


def test_session_keys():
    folder = workdir("sessions")
    write(os.path.join(folder, "f.txt"), "x\n")

    with Nvim("f.txt", cwd=folder, settle=4) as nvim:
        nvim.send(" pd", 1)
        assert nvim.lua("return require('persistence').active()") is False, nvim.messages()
        nvim.send(" ps", 1)
        nvim.send(" pl", 1)
        messages = nvim.messages()
        assert "Error" not in messages and "traceback" not in messages, messages


def test_session_is_saved_from_the_start():
    # Also for a file which does not exist yet, and so is never read
    with Nvim("new-file.txt", cwd=workdir("sessions"), settle=4) as nvim:
        assert nvim.lua("return package.loaded.persistence ~= nil and require('persistence').active()") is True


# SES-4 ----------------------------------------------------------------------------------------------------------------
SESSIONS = os.path.join(STATE, "sessions")


def make_session(folder: str, path: str):
    """A session of the folder, with f.txt open, written to path by Neovim itself."""
    write(os.path.join(folder, "f.txt"), "x\n")
    script = os.path.join(workdir("mksession"), "session.vim")
    write(script, f"edit f.txt\nmksession! {path.replace('%', chr(92) + '%')}\nqall!\n")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    subprocess.run(["nvim", "--clean", "--headless", "-S", script], cwd=folder, check=True, timeout=60)
    assert os.path.exists(path), path


def test_old_session_is_moved_into_the_folder_and_restored():
    folder = workdir("oldsession")
    name = folder.replace("/", "%") + ".vim"
    old = os.path.join(STATE, "sessions" + name)
    make_session(folder, old)
    content = read(old)

    with Nvim(cwd=folder, settle=4) as nvim:
        assert not os.path.exists(old), os.listdir(STATE)
        assert read(os.path.join(SESSIONS, name)) == content
        nvim.send(" ps", 2)
        assert nvim.expr("expand('%:p')") == os.path.join(folder, "f.txt"), nvim.messages()


def test_new_sessions_are_saved_in_the_folder():
    folder = workdir("newsession")
    write(os.path.join(folder, "f.txt"), "x\n")

    with Nvim("f.txt", cwd=folder, settle=4) as nvim:
        nvim.send(":qa\r", 1)
        assert nvim.exited(), nvim.messages()

    name = folder.replace("/", "%") + ".vim"
    assert os.path.exists(os.path.join(SESSIONS, name)), os.listdir(STATE)
    assert not os.path.exists(os.path.join(STATE, "sessions" + name)), os.listdir(STATE)


def test_session_migration_overwrites_and_removes_nothing():
    # A session which exists at both places, and files which only look like old sessions
    both = "%home%both.vim"
    write(os.path.join(STATE, "sessions" + both), "old")
    write(os.path.join(SESSIONS, both), "new")
    others = ["sessions.vim", "sessionsxy%home.vim", "sessions1%home.vim", "sessions-C%home.vim", "sessionsC.vim",
              "mysessions%home.vim", "sessions%home.vim.bak", "sessions%home.txt", "sessionsC%home.txt"]
    for name in others:
        write(os.path.join(STATE, name), name)
    os.makedirs(os.path.join(STATE, "sessions%folder.vim"), exist_ok=True)

    with Nvim(cwd=workdir("sessions"), settle=4) as nvim:
        nvim.expr("1")

    assert read(os.path.join(STATE, "sessions" + both)) == "old"
    assert read(os.path.join(SESSIONS, both)) == "new"
    assert [read(os.path.join(STATE, name)) for name in others] == others
    assert os.path.isdir(os.path.join(STATE, "sessions%folder.vim"))


def test_old_windows_sessions_are_moved_into_the_folder():
    # On Windows the name starts with the drive, not with "%". The names, as persistence itself builds them there
    with Nvim(cwd=workdir("sessions"), settle=4) as nvim:
        names = nvim.lua(r"""
            local persistence = require("persistence")
            local getcwd, branch = vim.fn.getcwd, persistence.branch
            vim.fn.getcwd = function() return [[C:\Users\x]] end
            persistence.branch = function() return "feature/a" end
            local dir = require("persistence.config").options.dir
            local names = {}
            for _, path in ipairs({ persistence.current({ branch = false }), persistence.current() }) do
                table.insert(names, path:sub(#dir + 1))
            end
            vim.fn.getcwd, persistence.branch = getcwd, branch
            return names
        """)

    assert names == ["C%Users%x.vim", "C%Users%x%%feature%a.vim"], names
    for name in names:
        write(os.path.join(STATE, "sessions" + name), name)

    with Nvim(cwd=workdir("sessions"), settle=4) as nvim:
        nvim.expr("1")

    for name in names:
        assert not os.path.exists(os.path.join(STATE, "sessions" + name)), os.listdir(STATE)
        assert read(os.path.join(SESSIONS, name)) == name
