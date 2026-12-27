"""plugins/agentic/ClipboardInstaller.lua: install wl-clipboard or xclip when missing (pkexec and apt-get faked)."""
import json
import os

from drive import Nvim, workdir, write


def executable(path: str, body: str) -> None:
    write(path, "#!/bin/sh\n" + body + "\n")
    os.chmod(path, 0o755)


def machine(apt: str = None, pkexec: str = 'exec "$@"') -> dict:
    """A folder of fake commands, the only one on PATH. `{fake}` in a body is the folder."""
    folder = workdir("clipboard")
    fake, log = f"{folder}/fake", f"{folder}/log"
    os.makedirs(fake)
    write(log, "")
    if apt is not None:
        executable(f"{fake}/apt-get", f'echo "apt-get $*" >> "{log}"\n' + apt.replace("{fake}", fake))
    if pkexec is not None:
        executable(f"{fake}/pkexec", pkexec)
    return {"folder": folder, "fake": fake, "log": log}


def creates(cmd: str) -> str:
    return f'printf "#!/bin/sh\\n" > "{{fake}}/{cmd}"; /bin/chmod +x "{{fake}}/{cmd}"'


def calls(box: dict) -> list:
    with open(box["log"]) as file:
        return file.read().splitlines()


def install(box: dict, wayland: str = "wayland-0", display: str = "") -> dict:
    with Nvim(cwd=box["folder"]) as nvim:
        nvim.lua(f"""
            vim.env.PATH = {json.dumps(box['fake'])}
            vim.env.WAYLAND_DISPLAY = {json.dumps(wayland)}
            vim.env.DISPLAY = {json.dumps(display)}
            _G.notes = {{}}
            vim.notify = function(msg, level)
                table.insert(_G.notes, {{ msg = msg, level = level or vim.log.levels.INFO }})
            end
            _G.started = require("plugins.agentic.ClipboardInstaller").ClipboardInstaller.new():install()
        """)
        if nvim.lua("return _G.started"):
            nvim.wait_for("return #_G.notes >= 2")
        return {"started": nvim.lua("return _G.started"), "notes": nvim.lua("return _G.notes") or []}


def test_wayland_installs_wl_clipboard():
    box = machine(apt=creates("wl-paste"))

    result = install(box)

    assert result["started"] is True
    assert calls(box) == ["apt-get install -y wl-clipboard"]
    assert result["notes"][-1]["msg"] == "[wl-clipboard] installed."


def test_x11_installs_xclip():
    box = machine(apt=creates("xclip"))

    install(box, wayland="", display=":0")

    assert calls(box) == ["apt-get install -y xclip"]


def test_present_program_is_left_alone():
    box = machine(apt="")
    executable(f"{box['fake']}/wl-paste", "")

    result = install(box)

    assert result["started"] is False and calls(box) == [] and not result["notes"]


def test_no_display_installs_nothing():
    box = machine(apt="")

    result = install(box, wayland="")

    assert result["started"] is False and calls(box) == [] and not result["notes"]


def test_without_pkexec_warns():
    box = machine(apt="", pkexec=None)

    result = install(box)

    assert result["started"] is False and calls(box) == []
    assert "package manager" in result["notes"][0]["msg"]


def test_cancelled_password_dialog_is_reported():
    box = machine(apt="", pkexec="echo 'Request dismissed' >&2; exit 126")

    result = install(box)

    message = result["notes"][-1]["msg"]
    assert "exit 126" in message and "Request dismissed" in message
    assert "Retry: sudo " in message and "apt-get install -y wl-clipboard" in message
