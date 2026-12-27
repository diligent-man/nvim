"""plugins/agentic/AcpInstaller.lua: install claude-agent-acp when it is missing, with pnpm or npm (both faked)."""
import json
import os
import subprocess

from drive import Nvim, workdir, write

SPEC = "@agentclientprotocol/claude-agent-acp@0.120.1"


def executable(path: str, body: str) -> None:
    write(path, "#!/bin/sh\n" + body + "\n")
    os.chmod(path, 0o755)


def machine(**fakes: str) -> dict:
    """A folder of fake commands. Each one logs its call, then runs its body. `{fake}` in a body is the folder."""
    folder = workdir("acp")
    fake, log, bin_dir = f"{folder}/fake", f"{folder}/log", f"{folder}/bin"
    os.makedirs(fake)
    write(log, "")
    for name, body in fakes.items():
        executable(f"{fake}/{name}", f'[ "$1" = --version ] && exit 0\necho "{name} $*" >> "{log}"\n' + body.replace("{fake}", fake))
    return {"folder": folder, "fake": fake, "log": log, "bin": bin_dir}


def creates_adapter(fake: str = "{fake}") -> str:
    return f'printf "#!/bin/sh\\n" > "{fake}/fake-acp"; /bin/chmod +x "{fake}/fake-acp"'


def calls(box: dict) -> list:
    with open(box["log"]) as file:
        return file.read().splitlines()


def install(box: dict, path: str = None) -> dict:
    """Run install() in the editor with only the fakes (and the system tools) on PATH; wait for its result."""
    path = path or f"{box['fake']}:/usr/bin:/bin"

    with Nvim(cwd=box["folder"]) as nvim:
        nvim.lua(f"""
            vim.env.PATH = {json.dumps(path)}
            _G.notes = {{}}
            vim.notify = function(msg, level)
                table.insert(_G.notes, {{ msg = msg, level = level or vim.log.levels.INFO }})
            end
            local AcpInstaller = require("plugins.agentic.AcpInstaller").AcpInstaller
            _G.started = AcpInstaller.new({{ cmd = "fake-acp", bin_dir = {json.dumps(box['bin'])} }}):install()
        """)
        if nvim.lua("return _G.started"):
            nvim.wait_for("return #_G.notes >= 2")
        return {
            "started": nvim.lua("return _G.started"),
            "notes": nvim.lua("return _G.notes") or [],
            "errors": nvim.lua("""
                return vim.tbl_map(function(n) return n.msg end,
                    vim.tbl_filter(function(n) return n.level == vim.log.levels.ERROR end, _G.notes))
            """) or [],
        }


def test_present_command_is_left_alone():
    box = machine(pnpm="")
    executable(f"{box['fake']}/fake-acp", "")

    result = install(box)

    assert result["started"] is False
    assert calls(box) == []
    assert not result["notes"]


def test_pnpm_installs_pinned_version():
    box = machine(pnpm=creates_adapter(), npm="")

    result = install(box)

    assert result["started"] is True
    assert calls(box) == [f"pnpm --config.global-bin-dir={box['bin']} add -g {SPEC}"]
    assert result["errors"] == []
    assert "installed" in result["notes"][-1]["msg"]
    assert os.path.isdir(box["bin"])


def test_npm_fallback_installs_into_the_user_prefix():
    box = machine()
    # npm makes <prefix>/bin/<command>
    executable(f"{box['fake']}/npm", f'[ "$1" = --version ] && exit 0\necho "npm $*" >> "{box["log"]}"\n'
               + creates_adapter(box["bin"]))

    result = install(box, path=f"{box['bin']}:{box['fake']}")

    assert calls(box) == [f"npm install -g --prefix {box['folder']} {SPEC}"]
    assert result["errors"] == []


def test_broken_pnpm_falls_back_to_npm():
    box = machine(npm=creates_adapter())
    executable(f"{box['fake']}/pnpm", "echo 'No version is set for command pnpm' >&2; exit 126")

    result = install(box, path=box["fake"])

    assert len(calls(box)) == 1 and calls(box)[0].startswith("npm install ")
    assert result["errors"] == []


def test_install_does_not_run_in_the_project_folder():
    # A .tool-versions in the project would pick another Node
    box = machine(pnpm='echo "cwd $PWD" >> "' + "{fake}" + '/../log"; ' + creates_adapter())

    install(box)

    assert calls(box)[-1] == f"cwd {os.environ['HOME']}"


def test_no_package_manager():
    box = machine()

    result = install(box, path=box["fake"])

    assert result["started"] is False
    assert len(result["errors"]) == 1
    assert "pnpm" in result["errors"][0] and "npm" in result["errors"][0]


def test_failure_reports_output_and_retry():
    box = machine(pnpm="echo boom >&2; exit 1")

    result = install(box)

    assert len(result["errors"]) == 1
    assert "boom" in result["errors"][0]
    assert "Retry: " in result["errors"][0] and "/pnpm " in result["errors"][0]


def test_success_without_command_is_failure():
    box = machine(pnpm="exit 0")

    result = install(box)

    assert len(result["errors"]) == 1
    assert "fake-acp" in result["errors"][0]
    assert not any("installed." in note["msg"] for note in result["notes"])


def test_headless_does_nothing():
    box = machine(pnpm="")
    code = (f'vim.env.PATH = "{box["fake"]}:/usr/bin:/bin"; '
            'local M = require("plugins.agentic.AcpInstaller").AcpInstaller; '
            'io.write(tostring(M.new({ cmd = "fake-acp" }):install()))')
    result = subprocess.run(["nvim", "--headless", "-c", f"lua {code}", "-c", "qa!"],
                            cwd=box["folder"], capture_output=True, text=True, timeout=60)

    assert (result.stdout + result.stderr).strip().endswith("false"), result.stdout + result.stderr
    assert calls(box) == []


def test_package_manager_is_run_by_its_full_path():
    # Windows: npm and pnpm are .cmd files, which a spawn of the bare name does not find
    box = machine(pnpm="")

    with Nvim(cwd=box["folder"]) as nvim:
        command = nvim.lua(f"""
            vim.env.PATH = {json.dumps(box['fake'])}
            return require("plugins.agentic.AcpInstaller").AcpInstaller.new():command()
        """)

    assert command[0] == f"{box['fake']}/pnpm"


def test_unrunnable_package_manager_is_reported():
    box = machine()
    write(f"{box['fake']}/pnpm", "#!/no/such/shell\n")
    os.chmod(f"{box['fake']}/pnpm", 0o755)

    with Nvim(cwd=box["folder"]) as nvim:
        result = nvim.lua(f"""
            vim.env.PATH = {json.dumps(box['fake'])}
            local errors = {{}}
            vim.notify = function(msg, level)
                if level == vim.log.levels.ERROR then table.insert(errors, msg) end
            end
            local installer = require("plugins.agentic.AcpInstaller").AcpInstaller.new({{ cmd = "fake-acp" }})
            local ok, started = pcall(installer.install, installer)
            return {{ ok = ok, started = started, errors = errors }}
        """)

    assert result["ok"] is True, result
    assert result["started"] is False
    assert len(result["errors"]) == 1 and "working pnpm or npm" in result["errors"][0]


def test_path_separator_on_windows():
    box = machine()

    with Nvim(cwd=box["folder"]) as nvim:
        path = nvim.lua(r"""
            local has = vim.fn.has
            vim.fn.has = function(feature) return feature == "win32" and 1 or has(feature) end
            vim.env.PATH = "C:\\a;C:\\b"
            package.loaded["utils.constant"], package.loaded["utils.path"] = nil, nil
            local ensure = require("utils.path").ensure_local_bin_on_path
            ensure()
            ensure()
            vim.fn.has = has
            return vim.env.PATH
        """)

    assert path == os.path.join(os.environ["HOME"], ".local", "bin").replace("/", "\\") + r";C:\a;C:\b"
