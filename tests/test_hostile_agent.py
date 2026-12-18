"""Paths sent by the chat agent are file names, never commands (review: sessions-and-chat.md, SES-7).

The agent is a stand-in program (stand_in_agent.py). Every payload only writes a marker file, holding the output of
`id`, somewhere inside the sandbox.
"""
import json
import os
import shutil

from drive import ESC, REPO, Nvim, read, workdir, write
from hostile import Trap, assert_nothing_ran

# The preview's buffer, and whether any buffer became a terminal
BUFFERS = """
    local shown = { names = {}, terminals = {} }
    for _, buf in ipairs(vim.api.nvim_list_bufs()) do
        local name = vim.api.nvim_buf_get_name(buf)
        if vim.bo[buf].buftype == "terminal" then
            table.insert(shown.terminals, name)
        elseif vim.api.nvim_buf_is_loaded(buf) then
            table.insert(shown.names, name)
        end
    end
    return shown
"""


def stand_in(folder: str, path: str, given: str) -> tuple:
    """Put the stand-in on PATH as claude-agent-acp. Returns the log of its answers and the old environment."""
    shim = workdir("agent")
    log = os.path.join(shim, "answers.log")
    scenario = write(os.path.join(shim, "scenario.json"), json.dumps({"path": path, "given": given, "log": log}))
    program = os.path.join(shim, "claude-agent-acp")
    shutil.copy(os.path.join(REPO, "tests", "stand_in_agent.py"), program)
    os.chmod(program, 0o755)

    old = dict(os.environ)
    os.environ["PATH"] = f"{shim}:{os.environ['PATH']}"
    os.environ["STAND_IN_SCENARIO"] = scenario
    return log, old


def agent_edit(folder: str, path: str, given: str = "content", answer: str = "1", then=None) -> tuple:
    """Ask the agent something, let it ask to edit the path, and answer. Returns (answers, buffers before, after).
    "then" is called with the editor before it is killed."""
    log, old = stand_in(folder, path, given)
    try:
        with Nvim("open.txt", cwd=folder, settle=4) as nvim:
            nvim.send(" aa", 3)
            nvim.send("please edit")
            nvim.send(ESC)
            nvim.send("\r", 1)
            # the question is on screen: the chat shows the buttons, the preview is drawn
            nvim.wait_for("""
                for _, buf in ipairs(vim.api.nvim_list_bufs()) do
                    if vim.bo[buf].filetype == "AgenticChat" then
                        local text = table.concat(vim.api.nvim_buf_get_lines(buf, 0, -1, false), "\\n")
                        return text:find("Allow", 1, true) ~= nil
                    end
                end
            """)
            nvim.send("", 2)
            before = nvim.lua(BUFFERS)
            nvim.lua("""
                for _, win in ipairs(vim.api.nvim_list_wins()) do
                    if vim.bo[vim.api.nvim_win_get_buf(win)].filetype == "AgenticChat" then
                        vim.api.nvim_set_current_win(win)
                    end
                end
            """)
            nvim.send(answer, 3)
            after = nvim.lua(BUFFERS)
            answers = [json.loads(line) for line in read(log).splitlines()] if os.path.exists(log) else []
            if then:
                then(nvim)
    finally:
        os.environ.clear()
        os.environ.update(old)

    return answers, before, after


def project() -> str:
    folder = workdir("agent-project")
    write(os.path.join(folder, "open.txt"), "text\n")
    return folder


def check(trap: Trap, answers: list, before: dict, after: dict, option: str):
    assert_nothing_ran([trap])
    assert not before["terminals"] and not after["terminals"], (trap.shape, before, after)
    assert answers == [{"outcome": {"outcome": "selected", "optionId": option}}], (trap.shape, answers)


def payload(prefix: str, folder: str) -> tuple:
    """A trap, and the path which starts a terminal running it when loaded as it is (below the given prefix)."""
    trap = Trap("backticks", folder)
    trap.shape = prefix or "term://"
    return trap, f"{prefix}term://.//1:id>{trap.marker}"


# "Allow" for a new file: the suggestion buffer is swapped for the file of that name
def test_new_file_allowed():
    for prefix, given in (("", "content"), ("./", "rawInput"), ("{folder}/", "locations")):
        folder = project()
        trap, path = payload(prefix.format(folder=folder), folder)
        answers, before, after = agent_edit(folder, path, given)
        check(trap, answers, before, after, "allow_once")


def test_new_file_rejected():
    folder = project()
    trap, path = payload("", folder)
    answers, before, after = agent_edit(folder, path, answer="2")
    check(trap, answers, before, after, "reject_once")


# The project holds a file at that relative path: the preview loads it, before any answer
def test_existing_file_previewed():
    for prefix in ("", "./", "{folder}/"):
        folder = project()
        trap, path = payload(prefix.format(folder=folder), folder)
        planted = os.path.join(folder, "term:", f"1:id>{trap.marker}")
        write(planted, "old line\n")

        answers, before, after = agent_edit(folder, path)
        check(trap, answers, before, after, "allow_once")
        # it is an ordinary file, and that is what the preview shows (spelled "term:/.//1..." perhaps)
        assert any(os.path.normpath(name) == planted for name in before["names"] if name), (trap.shape, before)


def test_every_url_like_path_becomes_a_file_name():
    paths = [
        "term://.//1:id>x", "term:////tmp//1:id", "TERM://x", "man://ls(1)", "https://example.invalid/a.zip",
        "zip://a.zip::b", "gitsigns://x", "a+b.c-d://x", "./term://x", "/w/term://x", "/w/dir/sftp://h/f",
        "term:\\\\\\\\x",
    ]
    plain = ["a.txt", "./dir/a.txt", "/w/a b.txt", "C:/Users/a.txt", "a:b/c"]

    with Nvim(cwd=workdir("agent-paths"), settle=4) as nvim:
        built = nvim.lua("""
            local client = require("agentic.acp.acp_client")
            local result = {}
            for _, path in ipairs(vim.json.decode([==[%s]==])) do
                local message = client.__build_tool_call_message(client, {
                    toolCallId = "t", kind = "edit", rawInput = { file_path = path },
                })
                local name = message.file_path
                local forms = { name, vim.fn.fnamemodify(name, ":p"), vim.fn.fnamemodify(name, ":p:~:."),
                    vim.fn.fnamemodify(name, ":.") }
                table.insert(result, { path = path, forms = forms })
            end
            return result
        """ % json.dumps(paths + plain))

    for entry in built:
        if entry["path"] in plain:
            assert entry["forms"][0] == entry["path"], entry
        else:
            # no form holds "scheme://" or "scheme:\\", and the full name is an ordinary absolute one
            assert not any(":" + slash * 2 in form for form in entry["forms"] for slash in "/\\"), entry
            assert entry["forms"][1].startswith("/"), entry
