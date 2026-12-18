"""The config starts without errors and lua_ls finds no unknown or accidental global."""
import json
import os
import re
import subprocess

from drive import DATA, REPO, WORK, Nvim, workdir, write

ERRORS = re.compile(r"E\d+:|Error|ERROR|stack traceback|Failed")


def assert_no_errors(nvim: Nvim):
    # Not v:errmsg: plugins leave errors there that they silenced on purpose (:silent!)
    messages = nvim.messages()
    assert not ERRORS.search(messages), messages


def test_start_without_file():
    with Nvim(cwd=workdir("startup"), settle=8) as nvim:
        assert_no_errors(nvim)


def test_start_with_lua_file():
    folder = workdir("startup")
    write(os.path.join(folder, "a.lua"), "local a = 1\nreturn a\n")

    with Nvim("a.lua", cwd=folder, settle=14) as nvim:
        assert_no_errors(nvim)


def test_lua_ls_reports_no_undefined_or_lowercase_global():
    report = os.path.join(workdir("luals"), "check.json")
    result = subprocess.run(
        [
            os.path.join(DATA, "mason", "bin", "lua-language-server"),
            "--check", REPO, "--checklevel=Warning", "--check_format=json", "--check_out_path", report,
            "--logpath", os.path.join(WORK, "luals-log"), "--metapath", os.path.join(WORK, "luals-meta"),
        ],
        capture_output=True, text=True, timeout=300,
    )
    # lua_ls writes no report when there is nothing to report
    if not os.path.exists(report):
        assert "no problems found" in result.stdout, result.stdout + result.stderr
        return

    with open(report) as file:
        diagnostics = json.load(file)

    found = [
        f"{uri.split('/.config/nvim/')[-1]}:{item['range']['start']['line'] + 1} {item['message']}"
        for uri, items in diagnostics.items()
        for item in items
        if item.get("code") in ("undefined-global", "lowercase-global")
    ]
    assert not found, "\n".join(found)
