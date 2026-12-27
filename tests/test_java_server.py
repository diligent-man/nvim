"""Java: jdtls as it is started (lua/plugins/java), mostly with the real server."""
import os
import time

from drive import ESC, Nvim, workdir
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
    folder = java_project("java-keys", {"Main.java": MAIN})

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
                providers = { { missing = function() return { "java-test@0.47.0" } end } },
                notify = function(message) table.insert(said, message) end,
            })
            local first = preflight:check()
            local count = #said
            preflight:check()
            return { first = first, count = count, again = #said, said = said, downloads = downloads }
        """)

    assert result["first"] is False and result["count"] == result["again"] == 4, result
    assert result["downloads"] == 1, result
    said = "\n".join(result["said"])
    for part in ("scripts/install_jdtls.sh", ":MasonInstall java-test@0.47.0", "Lombok", "/nowhere"):
        assert part in said, (part, said)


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
        nvim.wait_for("return table.concat(_G.said, '\\n'):find('another Neovim', 1, true) ~= nil", 30)
        said = nvim.lua("return table.concat(_G.said, '\\n')")

    assert "exit 13" in said and "/data/.metadata/.log" in said, said


def test_class_file_buffer_without_server_returns():
    folder = java_project("java-class", {"Main.java": MAIN})

    with fake_jdtls("exit 1"), Nvim("Main.java", cwd=folder) as nvim:
        nvim.send(ESC)
        nvim.send(":edit jdt://contents/x\r", wait=8)  # nvim-jdtls waits 5 s for a server, then gives up
        nvim.send("\r", wait=1)  # past the error message
        nvim.send(ESC)
        assert nvim.lua("return 1") == 1
        assert "Must have a `jdtls` client" in nvim.messages(), nvim.messages()  # it was tried, and gave up
