"""LSP: diagnostics, per-buffer setup on attach, server installation (review: lsp.md, PLAT-1)."""
import json
import os
import subprocess
import time

from drive import DATA, ESC, REPO, Nvim, read, workdir, write

PINNED_MASON_LSPCONFIG = "5e085efe67fccb13372d54331d849219662a7e93"


def project(name: str, files: dict) -> str:
    """A folder that is its own project root, so that every language server attaches to it."""
    folder = workdir(name)
    write(f"{folder}/.git/HEAD", "ref: refs/heads/main\n")
    for path, text in files.items():
        write(f"{folder}/{path}", text)
    return folder


def wait_for_client(nvim: Nvim, server: str):
    """Until the server has attached to the current buffer."""
    nvim.wait_for(f"return #vim.lsp.get_clients({{ bufnr = 0, name = '{server}' }}) > 0")
    nvim.wait_for("return vim.fn.exists('#LspSignature') == 1 and #vim.api.nvim_get_autocmds({ group = 'LspSignature', buffer = 0 }) > 0")  # LspAttach is done


# LSP-1 ----------------------------------------------------------------------------------------------------------------
def test_diagnostics_show_their_message_inline():
    folder = project("diagnostic", {"f.txt": "cursor\none\ntwo\nthree\nfour\n"})

    with Nvim("f.txt", cwd=folder) as nvim:
        shown = nvim.lua("""
            local ns = vim.api.nvim_create_namespace("test")
            local list = {}
            for severity = 1, 4 do
                list[severity] = { lnum = severity, col = 0, severity = severity, message = "message" .. severity }
            end
            vim.diagnostic.set(ns, 0, list)

            local texts = {}
            for _, mark in ipairs(vim.api.nvim_buf_get_extmarks(0, -1, 0, -1, { details = true })) do
                for _, chunk in ipairs(mark[4].virt_text or {}) do
                    table.insert(texts, chunk[1])
                end
            end
            return table.concat(texts, "|")
        """)

    for severity in range(1, 5):
        assert f"message{severity}" in shown, shown


# LSP-2 ----------------------------------------------------------------------------------------------------------------
SIGNATURE_FLOAT = """
    for _, win in ipairs(vim.api.nvim_list_wins()) do
        local config = vim.api.nvim_win_get_config(win)
        if config.relative ~= "" and config.title and config.title[1][1]:find("Document") then
            return true
        end
    end
    return false
"""


def test_signature_popup_still_works_in_an_earlier_buffer():
    folder = project("signature", {"a.lua": "local function add(first, second) end\n", "b.lua": "local b = 1\nreturn b\n"})

    with Nvim("a.lua", cwd=folder) as nvim:
        wait_for_client(nvim, "lua_ls")
        nvim.lua("vim.cmd.edit('b.lua')")
        wait_for_client(nvim, "lua_ls")

        buffers = nvim.lua("""
            local seen = {}
            for _, autocmd in ipairs(vim.api.nvim_get_autocmds({ group = "LspSignature" })) do
                seen[vim.fn.fnamemodify(vim.api.nvim_buf_get_name(autocmd.buffer), ":t")] = true
            end
            return vim.tbl_keys(seen)
        """)
        assert sorted(buffers) == ["a.lua", "b.lua"], buffers

        nvim.lua("vim.cmd.buffer('a.lua')")
        nvim.send("o", wait=0.3)
        for key in "add(":
            nvim.send(key, wait=0.2)
        nvim.wait_for(SIGNATURE_FLOAT, timeout=15)


def test_signature_popup_works_when_the_last_client_has_no_signature_help():
    folder = project("signature", {"a.lua": "local function add(first, second) end\n"})

    with Nvim("a.lua", cwd=folder) as nvim:
        wait_for_client(nvim, "lua_ls")
        # A second client on the buffer that attaches last and offers no signature help
        nvim.lua("""
            vim.lsp.start({
                name = "silent",
                cmd = function(dispatchers)
                    return {
                        request = function(method, _, callback)
                            if method == "initialize" then
                                callback(nil, { capabilities = {} })
                            end
                            return true, 1
                        end,
                        notify = function() return true end,
                        is_closing = function() return false end,
                        terminate = function() end,
                    }
                end,
                root_dir = vim.fn.getcwd(),
            }, { bufnr = 0 })
        """)
        nvim.wait_for("return #vim.lsp.get_clients({ bufnr = 0, name = 'silent' }) > 0")
        nvim.wait_for("return vim.lsp.get_clients({ bufnr = 0 })[#vim.lsp.get_clients({ bufnr = 0 })].name == 'silent'")

        nvim.send("o", wait=0.3)
        for key in "add(":
            nvim.send(key, wait=0.2)
        nvim.wait_for(SIGNATURE_FLOAT, timeout=15)


# LSP-3 ----------------------------------------------------------------------------------------------------------------
BUFFER_SETUP = """
    local maps = {}
    for _, mode in ipairs({ "n", "i" }) do
        for _, map in ipairs(vim.api.nvim_buf_get_keymap(0, mode)) do
            maps[mode .. " " .. map.lhs] = map.desc
        end
    end
    local client = vim.lsp.get_clients({ bufnr = 0 })[1]
    return {
        commands = vim.tbl_keys(vim.api.nvim_buf_get_commands(0, {})),
        maps = maps,
        resolve = vim.tbl_get(client.capabilities, "textDocument", "completion", "completionItem", "resolveSupport",
            "properties"),
        signature = #vim.api.nvim_get_autocmds({ group = "LspSignature", buffer = 0 }),
    }
"""


def assert_buffer_setup(server: str, name: str, text: str, commands: list):
    folder = project(server, {name: text})

    with Nvim(name, cwd=folder) as nvim:
        wait_for_client(nvim, server)
        setup = nvim.lua(BUFFER_SETUP)

    assert set(commands) <= set(setup["commands"]), (server, setup["commands"])
    # What blink.cmp registers for all servers: the items' data is resolved later too
    assert "data" in setup["resolve"], (server, setup["resolve"])
    for key, desc in (("n gbR", "Rename"), ("n gbr", "Reference"), ("n <M-i>", "Go to definition"),
                      ("i <C-L>s", "Doc Symbols")):
        assert setup["maps"].get(key) == desc, (server, key, setup["maps"])
    assert setup["signature"] == 4, (server, setup["signature"])


def test_pyright_keeps_its_own_commands():
    assert_buffer_setup("pyright", "a.py", "import os\n", ["LspPyrightOrganizeImports", "LspPyrightSetPythonPath"])


def test_clangd_keeps_its_own_commands():
    assert_buffer_setup("clangd", "a.c", "int main(void) { return 0; }\n",
                        ["LspClangdSwitchSourceHeader", "LspClangdShowSymbolInfo"])


def test_lua_ls_buffers_are_set_up():
    assert_buffer_setup("lua_ls", "a.lua", "return 1\n", [])


# LSP-7: the jump history (utils/jump.lua)
def test_go_to_definition_and_jump_back():
    folder = project("jump", {"a.lua": "local function add() end\n\n\nadd()\n"})

    with Nvim("a.lua", cwd=folder) as nvim:
        wait_for_client(nvim, "lua_ls")
        nvim.lua("vim.api.nvim_win_set_cursor(0, { 4, 0 })")
        # a list which is being worked through: a single definition does not replace it (LSP-12)
        nvim.lua("vim.fn.setqflist({}, ' ', { title = 'mine', items = { { filename = 'a.lua', lnum = 2, text = 'x' } } })")
        nvim.send("\x1bi", wait=2)  # <A-i>
        assert nvim.lua("return vim.api.nvim_win_get_cursor(0)")[0] == 1, nvim.messages()
        assert nvim.lua("return vim.fn.getqflist({ title = 1, size = 1 })") == {"title": "mine", "size": 1}
        nvim.send("\x1bo", wait=1)  # <A-o>
        assert nvim.lua("return vim.api.nvim_win_get_cursor(0)") == [4, 0]
        nvim.send("\x1bo", wait=1)  # nothing left to go back to
        assert nvim.lua("return vim.api.nvim_win_get_cursor(0)") == [4, 0]


# LSP-4 ----------------------------------------------------------------------------------------------------------------
def test_signature_trigger_check_at_column_0_and_without_triggers():
    folder = project("trigger", {"f.txt": "local x = f(\n"})

    with Nvim("f.txt", cwd=folder) as nvim:
        result = nvim.lua("""
            local check = require("plugins.mason_lspconfig.utils.utils").check_triggeredChr
            local function at(col, triggers)
                vim.api.nvim_win_set_cursor(0, { 1, col })
                return { pcall(check, triggers) }
            end
            vim.o.virtualedit = "all"
            return { column0 = at(0, { "(" }), missing = at(12, nil), match = at(12, { "(" }), none = at(5, { "(" }) }
        """)

    assert result == {"column0": [True, False], "missing": [True, False], "match": [True, True],
                      "none": [True, False]}, result


# LSP-5 ----------------------------------------------------------------------------------------------------------------
def test_detach_elsewhere_keeps_symbol_highlighting():
    folder = project("highlight", {"a.lua": "local a = 1\nreturn a\n", "b.lua": "local b = 1\nreturn b\n"})

    with Nvim("a.lua", cwd=folder) as nvim:
        wait_for_client(nvim, "lua_ls")
        nvim.lua("vim.cmd.edit('b.lua')")
        wait_for_client(nvim, "lua_ls")
        state = nvim.lua("""
            local a, b = vim.fn.bufnr("a.lua"), vim.fn.bufnr("b.lua")
            local function count(buf)
                return #vim.api.nvim_get_autocmds({ group = "highlight_symbol", buffer = buf })
            end
            local before = { a = count(a), b = count(b),
                             all = #vim.api.nvim_get_autocmds({ group = "highlight_symbol" }) }
            vim.lsp.buf_detach_client(b, vim.lsp.get_clients({ bufnr = b, name = "lua_ls" })[1].id)
            vim.wait(500)
            return { before = before, after = { a = count(a), b = count(b) } }
        """)

    assert state["before"] == {"a": 5, "b": 5, "all": 10}, state
    assert state["after"] == {"a": 5, "b": 0}, state


# LSP-6 ----------------------------------------------------------------------------------------------------------------
def test_install_script_reports_a_missing_flock():
    folder = workdir("flock")
    bin_dir = os.path.join(folder, "bin")
    os.makedirs(bin_dir)
    for tool in ("bash", "mkdir", "grep", "curl", "tar", "sha256sum", "python3"):
        os.symlink(f"/usr/bin/{tool}", os.path.join(bin_dir, tool))

    result = subprocess.run(
        ["/usr/bin/bash", os.path.join(REPO, "scripts", "install_jdtls.sh")],
        capture_output=True, text=True, timeout=60,
        env={"PATH": bin_dir, "HOME": folder},
    )

    assert result.returncode == 1, result
    assert "'flock' is required" in result.stderr and "another jdtls" not in result.stderr, result.stderr


# LSP-9 ----------------------------------------------------------------------------------------------------------------
def test_install_script_gives_up_on_a_stalled_download():
    folder = workdir("curl")
    bin_dir = os.path.join(folder, "bin")
    log = os.path.join(folder, "curl.log")
    build = os.path.join(folder, "build")
    tarball = "jdt-language-server-1.64.0-202601010000.tar.gz"

    os.chmod(write(os.path.join(build, "bin", "jdtls"), "#!/bin/sh\n"), 0o755)
    subprocess.run(["tar", "-czf", os.path.join(folder, tarball), "-C", build, "bin"], check=True)
    # Lists the folder, then "downloads" the archive and its checksum
    curl = write(os.path.join(bin_dir, "curl"), f"""#!/bin/sh
echo "$*" >> {log}
out=
url=
while [ $# -gt 0 ]; do
    case "$1" in
        -o) out="$2"; shift ;;
        https://*) url="$1" ;;
    esac
    shift
done
case "$url" in
    */) echo '<a href="{tarball}">{tarball}</a>' ;;
    *.sha256) sha256sum {folder}/{tarball} > "$out" ;;
    *) cp {folder}/{tarball} "$out" ;;
esac
""")
    java = write(os.path.join(folder, "jdk", "bin", "java"), "#!/bin/sh\necho 'openjdk version \"25\"' >&2\n")
    for path in (curl, java):
        os.chmod(path, 0o755)

    result = subprocess.run(
        ["/usr/bin/bash", os.path.join(REPO, "scripts", "install_jdtls.sh")],
        capture_output=True, text=True, timeout=60,
        env={"PATH": f"{bin_dir}:/usr/bin:/bin", "HOME": folder, "JDTLS_JAVA_HOME": os.path.join(folder, "jdk")},
    )

    assert result.returncode == 0, result.stderr
    calls = read(log).splitlines()
    assert len(calls) == 3, calls
    for call in calls:
        for limit in ("--connect-timeout 20", "--speed-limit 1000", "--speed-time 60"):
            assert limit in call, (limit, call)


# LSP-7 ----------------------------------------------------------------------------------------------------------------
def test_mason_installs_something_on_a_single_cpu():
    with Nvim(cwd=project("cpu", {}), settle=3) as nvim:
        jobs = nvim.lua("""
            local cpu_info = vim.uv.cpu_info
            local result = {}
            for _, count in ipairs({ 1, 8 }) do
                vim.uv.cpu_info = function() return vim.split(string.rep("x", count, ","), ",") end
                table.insert(result, require("plugins.mason").opts().max_concurrent_installers)
            end
            vim.uv.cpu_info = cpu_info
            return result
        """)

    assert jobs == [1, 4], jobs


# PLAT-1 ---------------------------------------------------------------------------------------------------------------
def test_mason_lspconfig_is_pinned_to_the_installed_commit():
    with Nvim(cwd=project("pin", {}), settle=3) as nvim:
        spec = nvim.lua("""
            local plugin = require("lazy.core.config").plugins["mason-lspconfig.nvim"]
            return { commit = plugin.commit, version = plugin.version }
        """)

    assert spec == {"commit": PINNED_MASON_LSPCONFIG}, spec


# LSP-11 ---------------------------------------------------------------------------------------------------------------
def test_results_show_the_whole_code_line():
    lines = ["    int mask = FLAG_A | FLAG_B;", "cat a | grep b | wc -l", "type T = string | nil"]

    with Nvim(cwd=project("results", {}), settle=4) as nvim:
        shown = nvim.lua("""
            require("telescope")
            local format = require("plugins.mason_lspconfig.utils.result_format")
            local shown = {}
            for trim = 0, 1 do
                local maker = format.telescope_entry_maker({ trim_text = trim == 1 })
                for _, text in ipairs(vim.json.decode([==[%s]==])) do
                    local entry = maker({ filename = "/tmp/F.java", lnum = 3, col = 5, text = text })
                    local display = entry:display()
                    table.insert(shown, display)
                end
            end
            return shown
        """ % json.dumps(lines))

    # behind "file:3:5:" (how the file is shown is telescope's business)
    assert [display.split(":3:5:")[-1] for display in shown] == lines + [line.strip() for line in lines], shown


# nvim-jdtls and nvim-lspconfig show jdtls' status with 'echo "<message>"': a quote in it ends the string, and Neovim
# evaluates the rest
def test_jdtls_status_is_shown_as_text():
    folder = project("status", {})
    marker = os.path.join(folder, "PWNED")

    with Nvim(cwd=folder, settle=4) as nvim:
        nvim.lua(f"""
            local config = require("plugins.java.Container").get().config:build([==[{folder}]==])
            config.handlers["language/status"](nil, {{ message = 'x" . writefile([], "{marker}") . "' }})
            config.handlers["language/status"](nil, {{ message = "Ready 100%" }})
        """)
        time.sleep(1)
        messages = nvim.messages()

    assert not os.path.exists(marker), "the message ran"
    assert "Ready 100%" not in messages, messages  # as before: shown, not kept in the history
    assert "Error" not in messages, messages
