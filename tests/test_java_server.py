"""Java: jdtls as it is started (lua/plugins/java), mostly with the real server."""
import os
import time

from drive import ESC, HOME, Nvim, workdir
from java_helpers import fake_jdtls, java_project, jdtls_clients, lombok_jar, wait_ready
from test_lsp import BUFFER_SETUP

MAIN = """public class Main {
    public static void main(String[] args) {
        String text = "x";
        System.out.println(text);
    }
}
"""

BROKEN = """public class Main {
    public static void main(String[] args) {
        int broken = "no";
    }
}
"""

ERRORS = """
    return vim.tbl_map(function(diagnostic)
        return { diagnostic.lnum, diagnostic.message }
    end, vim.diagnostic.get(0, { severity = vim.diagnostic.severity.ERROR }))
"""


def errors_of(nvim: Nvim) -> list:
    """The errors of the current buffer, once there are some and the server had time to take them back."""
    nvim.wait_for("return #vim.diagnostic.get(0, { severity = vim.diagnostic.severity.ERROR }) > 0", 90)
    time.sleep(5)
    return nvim.lua(ERRORS)


# The real server ------------------------------------------------------------------------------------------------------
def test_one_client_with_the_usual_keys():
    folder = os.path.join(java_project("java-keys", {"app/Main.java": MAIN}), "app")

    with Nvim("Main.java", cwd=folder) as nvim:
        wait_ready(nvim)
        clients = jdtls_clients(nvim)
        setup = nvim.lua(BUFFER_SETUP)

    assert clients == [folder], clients
    assert "data" in setup["resolve"], setup["resolve"]  # what blink.cmp registers for all servers
    for key, desc in (("n gbR", "Rename"), ("n gbr", "Reference"), ("n <M-i>", "Go to definition"),
                      ("i <C-L>s", "Doc Symbols")):
        assert setup["maps"].get(key) == desc, (key, setup["maps"])
    assert setup["signature"] == 4, setup["signature"]


def test_lombok_getter_is_no_error():
    source = """import lombok.Getter;

public class Main {
    @Getter
    private String name = "x";

    public static void main(String[] args) {
        String value = new Main().getName();
        int broken = "no";
    }
}
"""
    folder = java_project("java-lombok", {"Main.java": source}, jars=(lombok_jar(),))

    with Nvim("Main.java", cwd=folder) as nvim:
        wait_ready(nvim)
        errors = errors_of(nvim)

    assert [line for line, _ in errors] == [8], errors


def test_no_metadata_files_in_the_project():
    pom = """<project xmlns="http://maven.apache.org/POM/4.0.0">
    <modelVersion>4.0.0</modelVersion>
    <groupId>t</groupId>
    <artifactId>meta</artifactId>
    <version>1</version>
    <properties><maven.compiler.release>21</maven.compiler.release></properties>
</project>
"""
    folder = java_project("java-metadata", {"pom.xml": pom, "src/main/java/Main.java": MAIN})

    with Nvim("src/main/java/Main.java", cwd=folder) as nvim:
        wait_ready(nvim)
        time.sleep(5)

    found = [name for name in (".project", ".classpath", ".settings", "bin") if os.path.exists(f"{folder}/{name}")]
    assert not found, (found, os.listdir(folder))


def test_definition_in_the_jdk():
    folder = java_project("java-jdk", {"Main.java": MAIN})

    with Nvim("Main.java", cwd=folder) as nvim:
        wait_ready(nvim)
        nvim.lua("vim.api.nvim_win_set_cursor(0, { 3, 8 })")  # "String"
        nvim.send("\x1bi", wait=5)  # <A-i>
        nvim.wait_for("return vim.startswith(vim.api.nvim_buf_get_name(0), 'jdt://')", 60)
        nvim.wait_for("return vim.api.nvim_buf_line_count(0) > 100", 30)
        nvim.send("\x1bo", wait=2)  # <A-o>
        assert nvim.lua("return vim.api.nvim_buf_get_name(0)") == f"{folder}/Main.java"


def test_folder_with_spaces_and_unicode():
    folder = java_project("dự án 1", {"Main.java": BROKEN})

    with Nvim("Main.java", cwd=folder) as nvim:
        wait_ready(nvim)
        errors = errors_of(nvim)
        assert jdtls_clients(nvim) == [folder]

    assert [line for line, _ in errors] == [2], errors


def test_library_class_of_the_second_project():
    jars = os.path.join(HOME, ".m2", "repository")
    first = java_project("java-first", {"Main.java": MAIN},
                         jars=(os.path.join(jars, "org/opentest4j/opentest4j/1.3.0/opentest4j-1.3.0.jar"),))
    source = """import org.apiguardian.api.API;

public class Main {
    @API(status = API.Status.STABLE)
    public static void main(String[] args) {
    }
}
"""
    second = java_project("java-second", {"Main.java": source},
                          jars=(os.path.join(jars, "org/apiguardian/apiguardian-api/1.1.2/apiguardian-api-1.1.2.jar"),))

    with Nvim("Main.java", cwd=first) as nvim:
        wait_ready(nvim)
        nvim.lua(f"vim.cmd.edit([==[{second}/Main.java]==])")
        wait_ready(nvim)
        assert len(jdtls_clients(nvim)) == 2, jdtls_clients(nvim)
        nvim.lua("vim.api.nvim_win_set_cursor(0, { 1, 27 })")  # "API"
        nvim.send("\x1bi", wait=5)  # <A-i>
        nvim.wait_for("return vim.startswith(vim.api.nvim_buf_get_name(0), 'jdt://')", 60)
        nvim.wait_for("return vim.api.nvim_buf_line_count(0) > 5", 20)
        assert nvim.lua("return vim.api.nvim_buf_get_name(0)").endswith(".class")
        servers = nvim.lua("""
            return vim.tbl_map(function(client)
                return client.config.root_dir
            end, vim.lsp.get_clients({ bufnr = 0, name = "jdtls" }))
        """)
        assert servers == [second], servers


def test_only_class_files_on_disk_go_to_nvim_jdtls():
    project = java_project("java-loaders", {"A.java": "class A {}\n", "B.class": "not a class\n"})

    with fake_jdtls("exec sleep 30"), Nvim("A.java", cwd=project) as nvim:
        called = nvim.lua("""
            local called = {}
            require("jdtls").open_classfile = function(_, name) table.insert(called, name) end
            vim.cmd.edit("B.class")
            vim.cmd.edit("jdt://contents/x.jar/p/C.class")
            return called
        """)

    assert called == [os.path.join(project, "B.class")], called


# A new file -----------------------------------------------------------------------------------------------------------
def test_a_new_file_is_written_by_the_user_only():
    project = java_project("java-new", {"A.java": "class A {}\n"})
    new = os.path.join(project, "src", "a", "New.java")

    with fake_jdtls("exec sleep 30"), Nvim("-R", "src/a/New.java", cwd=project) as nvim:
        assert not os.path.exists(os.path.join(project, "src")), os.listdir(project)
        assert jdtls_clients(nvim) == [] and "write anyway" not in nvim.messages(), nvim.messages()
        nvim.send(":set noreadonly\r")
        nvim.send(":w ++p\r", wait=3)
        assert os.path.exists(new)
        assert jdtls_clients(nvim) == [os.path.dirname(new)], (jdtls_clients(nvim), nvim.messages())


def test_first_java_file_asks_for_no_key():
    project = java_project("java-first-file", {"A.java": "class A {}\n"})

    with fake_jdtls("exec sleep 30"), Nvim("A.java", cwd=project, columns=80) as nvim:
        assert "MasonInstall" in nvim.messages(), nvim.messages()  # the sandbox has neither package
        assert b"Press ENTER" not in nvim.output


# Two editors on one project -------------------------------------------------------------------------------------------
DATA_FOLDER = """
    local client = vim.lsp.get_clients({ name = "jdtls", _uninitialized = true })[1]
    return client.config.cmd[#client.config.cmd]
"""


def test_a_second_editor_has_its_own_workspace():
    project = java_project("java-twice", {"A.java": "class A {}\n"})

    with fake_jdtls("exec sleep 60"):
        with Nvim("A.java", cwd=project) as one:
            first = one.lua(DATA_FOLDER)
            with Nvim("A.java", cwd=project) as two:
                second = two.lua(DATA_FOLDER)
        with Nvim("A.java", cwd=project) as later:
            third = later.lua(DATA_FOLDER)

    assert second == first.removesuffix("/data") + "-2/data", (first, second)
    assert third == first, (first, third)  # free again once its editor is gone


# Neovim's own commands enable a server by its name ---------------------------------------------------------------------
OUR_CLIENT = """
    local clients = vim.lsp.get_clients({ name = "jdtls" })
    if #clients ~= 1 then
        return false
    end
    local client = clients[1]
    return { id = client.id, root = client.root_dir, cmd = client.config.cmd, attached = vim.lsp.buf_is_attached(0, client.id) }
"""


def assert_our_server(nvim: Nvim, project: str, top: str) -> dict:
    """One jdtls client, ours: its command, its root, the safe status handler and no files in the project."""
    time.sleep(5)  # time for a second starter
    assert len(jdtls_clients(nvim)) == 1, jdtls_clients(nvim)
    client = nvim.lua(OUR_CLIENT)
    assert client["attached"] and client["root"] == project, client
    assert "--jvm-arg=-Xmx4G" in client["cmd"], client["cmd"]
    marker = os.path.join(top, "PWNED")
    nvim.lua(f"""
        local client = vim.lsp.get_clients({{ name = "jdtls" }})[1]
        client.handlers["language/status"](nil, {{ type = "Message", message = 'x" . writefile([], "{marker}") . "' }}, {{ client_id = client.id }})
    """)
    time.sleep(1)
    found = [name for folder in (top, project) for name in os.listdir(folder) if name in (".project", ".classpath", ".settings", "PWNED")]
    assert not found, found
    return client


def test_lsp_restart_keeps_our_server():
    top = java_project("java-restart", {"app/Main.java": MAIN, "app/Other.java": "public class Other {}\n"})
    project = os.path.join(top, "app")

    with Nvim("Main.java", cwd=project) as nvim:
        wait_ready(nvim)
        before = assert_our_server(nvim, project, top)
        nvim.send(":LspRestart\r", wait=3)
        nvim.wait_for(f"return (vim.lsp.get_clients({{ bufnr = 0, name = 'jdtls' }})[1] or {{ id = {before['id']} }}).id ~= {before['id']}", 60)
        wait_ready(nvim)
        assert_our_server(nvim, project, top)
        nvim.send(":edit Other.java\r", wait=3)
        assert_our_server(nvim, project, top)


def test_lsp_start_before_any_java_file():
    top = java_project("java-start", {"app/Main.java": MAIN})
    project = os.path.join(top, "app")

    with Nvim(cwd=project) as nvim:
        nvim.send(":LspStart jdtls\r", wait=2)
        nvim.send(":edit Main.java\r", wait=3)
        wait_ready(nvim)
        assert_our_server(nvim, project, top)


# The classes, with stand-ins ------------------------------------------------------------------------------------------
def test_config_takes_any_bundle_provider():
    with Nvim(cwd=workdir("java-config"), settle=2) as nvim:
        result = nvim.lua("""
            local ServerConfig = require("plugins.java.ServerConfig").ServerConfig
            local jar = nil
            local config = ServerConfig.new({
                workspace = { dir = function() return "/w" end },
                jdks = { runtimes = function() return { { name = "JavaSE-25", path = "/j", default = true } } end },
                lombok = { jar = function() return jar end },
                providers = {
                    { jars = function() return { "/one.jar" } end, missing = function() return {} end },
                    { jars = function() return { "/two.jar" } end, missing = function() return {} end },
                },
                readiness = {},
                capabilities = function() return { marker = true } end,
                on_attach = function() end,
                format_profile = "/p.xml",
            })
            local plain = config:build("/root")
            jar = "/l o/lombok.jar"
            local with_lombok = config:build("/root")
            return {
                cmd = plain.cmd,
                lombok = with_lombok.cmd[2],
                bundles = plain.init_options.bundles,
                root = plain.root_dir,
                settings = plain.settings,
                sent = plain.init_options.settings,
                capabilities = plain.capabilities,
            }
        """)

    assert result["cmd"] == [
        "jdtls", "--jvm-arg=-Xmx4G", "--jvm-arg=-Djava.import.generatesMetadataFilesAtProjectRoot=false",
        "-configuration", "/w/config", "-data", "/w/data",
    ], result["cmd"]
    assert result["lombok"] == "--jvm-arg=-javaagent:/l o/lombok.jar", result["lombok"]
    assert result["bundles"] == ["/one.jar", "/two.jar"] and result["root"] == "/root", result
    assert result["settings"] == result["sent"] == {"java": {
        "configuration": {"runtimes": [{"name": "JavaSE-25", "path": "/j", "default": True}]},
        "format": {"settings": {"url": "/p.xml", "profile": "nvim"}},
    }}, result["settings"]
    assert result["capabilities"] == {"marker": True}, result["capabilities"]


def test_preflight_names_each_missing_part():
    with Nvim(cwd=workdir("java-preflight"), settle=2) as nvim:
        result = nvim.lua("""
            local Preflight = require("plugins.java.Preflight").Preflight
            local said, downloads = {}, 0
            local preflight = Preflight.new({
                has_command = function() return false end,
                jdks = { jvm_dir = "/nowhere", list = function() return {} end },
                lombok = { jar = function() return nil end, download = function() downloads = downloads + 1 end },
                providers = {
                    { missing = function() return { "java-debug-adapter@0.59.0" } end },
                    { missing = function() return { "java-test@0.47.0" } end },
                },
                notify = function(message) table.insert(said, message) end,
            })
            local first = preflight:check()
            local count = #said
            preflight:check()
            return { first = first, count = count, again = #said, said = said, downloads = downloads }
        """)

    assert result["first"] is False and result["count"] == result["again"] == 4, result
    assert result["downloads"] == 1, result
    # one line also in an 80 column terminal, or Neovim waits for a key
    # (80 columns leave 68 for a message)
    assert all(len("[java] " + line) <= 68 for line in result["said"] if "MasonInstall" in line), result["said"]
    said = "\n".join(result["said"])
    for part in ("scripts/install_jdtls.sh", ":MasonInstall java-debug-adapter@0.59.0 java-test@0.47.0", "Lombok", "/nowhere"):
        assert part in said, (part, said)


def test_server_messages():
    with Nvim(cwd=workdir("java-messages"), settle=2) as nvim:
        said = nvim.lua("""
            local said = {}
            local ServerMessages = require("plugins.java.ServerMessages").ServerMessages
            local messages = ServerMessages.new({ notify = function(message) table.insert(said, message) end })
            messages:stopped(0, "/log")
            messages:stopped(143, "/log") -- the editor stopped it
            messages:stopped(13, "/w/data/.metadata/.log")
            vim.wait(500)
            messages:status({ message = "Importing\\nproject " .. string.rep("x", 500) })
            return { said = said, shown = vim.api.nvim_exec2("messages", { output = true }).output }
        """)

    assert len(said["said"]) == 1, said["said"]
    assert "exit 13" in said["said"][0] and "/w/data/.metadata/.log" in said["said"][0], said["said"]
    assert "Importing" not in said["shown"], said["shown"]  # shown, not kept in the history


def test_server_is_started_in_the_buffer_and_only_for_files():
    folder = java_project("java-starts", {"A.java": "class A {}\n", "B.java": "class B {}\n"})

    with Nvim(cwd=folder, settle=2) as nvim:
        result = nvim.lua(f"""
            local calls = {{}}
            local server = require("plugins.java.JdtServer").JdtServer.new({{
                project_root = {{ find = function() return "/root" end }},
                config = {{ build = function(_, root) return {{ root = root }} end }},
                preflight = {{ check = function() return true end }},
                jdtls = function()
                    return {{
                        start_or_attach = function(config, _, opts)
                            table.insert(calls, {{ config.root, opts.bufnr, vim.api.nvim_get_current_buf() }})
                        end,
                    }}
                end,
            }})
            vim.o.eventignore = "all" -- only the stand-ins: loading a Java file must not start the real server
            local file = vim.fn.bufadd([==[{folder}/A.java]==])
            vim.fn.bufload(file)
            local scratch = vim.api.nvim_create_buf(false, true)
            local nofile = vim.fn.bufadd([==[{folder}/B.java]==])
            vim.bo[nofile].buftype = "nofile"
            local class = vim.fn.bufadd("jdt://contents/x/A.class")
            for _, bufnr in ipairs({{ file, scratch, nofile, class }}) do
                server:start(bufnr)
            end
            return {{ file = file, calls = calls }}
        """)

    assert result["calls"] == [["/root", result["file"], result["file"]]], result


def test_readiness_hands_the_status_on():
    with Nvim(cwd=workdir("java-ready"), settle=2) as nvim:
        result = nvim.lua("""
            local seen = {}
            local client = { id = 7, handlers = { ["language/status"] = function(_, result) table.insert(seen, result.type) end } }
            local readiness = require("plugins.java.Readiness").Readiness.new()
            readiness:watch(client)
            client.handlers["language/status"](nil, { type = "Starting" })
            local early = readiness.ready[7] == true
            client.handlers["language/status"](nil, { type = "ServiceReady" })
            return { seen = seen, early = early, ready = readiness.ready[7] }
        """)

    assert result == {"seen": ["Starting", "ServiceReady"], "early": False, "ready": True}, result


# A server which fails -------------------------------------------------------------------------------------------------
COLLECT = """
    _G.said = {}
    vim.notify = function(message)
        table.insert(_G.said, message)
    end
"""


def test_server_exit_is_reported():
    folder = java_project("java-exit", {"Main.java": MAIN})

    with fake_jdtls("exit 13"), Nvim(cwd=folder) as nvim:
        nvim.lua(COLLECT + f"vim.cmd.edit([==[{folder}/Main.java]==])")
        nvim.wait_for("return table.concat(_G.said, '\\n'):find('jdtls stopped', 1, true) ~= nil", 30)
        said = nvim.lua("return table.concat(_G.said, '\\n')")

    assert "exit 13" in said and "/data/.metadata/.log" in said, said
    assert "another Neovim" not in said, said  # a second editor has a workspace of its own


def test_class_file_buffer_without_server_returns():
    folder = java_project("java-class", {"Main.java": MAIN})

    with fake_jdtls("exit 1"), Nvim("Main.java", cwd=folder) as nvim:
        nvim.send(ESC)
        nvim.send(":edit jdt://contents/x.jar/p/A.class\r", wait=3)
        assert nvim.lua("return 1") == 1
        said = nvim.messages()
        assert "no server has this class" in said and "Must have" not in said, said
