"""Spring Boot (lua/plugins/java/SpringBoot.lua and SpringBundle.lua) with the real Spring language server. jdtls is
the stand-in which never finishes its import: these tests are about which server starts where, and with what."""
import json
import os
import time

from drive import Nvim, workdir, write
from java_helpers import jdtls_clients, starting_jdtls

SPRING_POM = """<project>
    <parent>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-parent</artifactId>
        <version>3.5.0</version>
    </parent>
    <artifactId>demo</artifactId>
</project>
"""

SPRING_CLIENTS = """
    return vim.tbl_map(function(client)
        return client.config.root_dir
    end, vim.lsp.get_clients({ name = "spring-boot", _uninitialized = true }))
"""


def shared_repository(name: str, files: dict) -> str:
    """A repository which holds several projects, as Source/Java does."""
    folder = workdir(name)
    write(os.path.join(folder, ".git", "HEAD"), "ref: refs/heads/main\n")
    for path, text in files.items():
        write(os.path.join(folder, path), text)
    return folder


def test_spring_server_runs_on_the_newest_jdk():
    with Nvim(cwd=workdir("spring-jdk"), settle=2) as nvim:
        found = nvim.lua("""
            local java = require("plugins.java.Container").get()
            return { java.spring:opts().java_cmd, java.spring.jdks:latest().home }
        """)

    assert found[0] == os.path.join(found[1], "bin", "java") and os.access(found[0], os.X_OK), found


def test_root_of_a_spring_project():
    folder = shared_repository("spring-root", {
        "app/pom.xml": SPRING_POM,
        "app/src/main/java/A.java": "class A {}\n",
        "plain/pom.xml": "<project/>\n",
        "plain/A.java": "class A {}\n",
    })

    with Nvim(cwd=workdir("spring-root-run"), settle=2) as nvim:
        found = nvim.lua(f"""
            local spring = require("plugins.java.Container").get().spring
            local found = {{}}
            for _, file in ipairs({{ "app/src/main/java/A.java", "plain/A.java" }}) do
                spring:root_dir(vim.fn.bufadd([==[{folder}]==] .. "/" .. file), function(root)
                    table.insert(found, root)
                end)
            end
            return found
        """)

    assert found == [os.path.join(folder, "app")], found


def test_no_spring_server_elsewhere():
    folder = shared_repository("spring-none", {
        "plain/pom.xml": "<project/>\n",
        "plain/A.java": "class A {}\n",
        "app/pom.xml": SPRING_POM,
        "app/docker-compose.yml": "services: {}\n",
    })

    with starting_jdtls(), Nvim("plain/A.java", cwd=folder) as nvim:
        assert (nvim.lua(SPRING_CLIENTS) or []) == []
        nvim.send(":edit app/docker-compose.yml\r", wait=3)
        assert (nvim.lua(SPRING_CLIENTS) or []) == [], nvim.lua(SPRING_CLIENTS)
        assert jdtls_clients(nvim) == [os.path.join(folder, "plain")], jdtls_clients(nvim)


# Says whether the Java setup was loaded at all
LOADED = """
    local plugins = require("lazy.core.config").plugins
    return {
        container = package.loaded["plugins.java.Container"] ~= nil,
        spring = plugins["spring-boot.nvim"]._.loaded ~= nil,
        jdtls = plugins["nvim-jdtls"]._.loaded ~= nil,
    }
"""


def test_another_yaml_file_loads_nothing_of_java():
    folder = shared_repository("spring-other-yaml", {
        "app/pom.xml": SPRING_POM,
        "app/docker-compose.yml": "services: {}\n",
    })

    with Nvim("app/docker-compose.yml", cwd=folder) as nvim:
        assert nvim.lua("return vim.bo.filetype") == "yaml"
        assert nvim.lua(LOADED) == {"container": False, "spring": False, "jdtls": False}, nvim.lua(LOADED)
        assert "[java]" not in nvim.messages(), nvim.messages()


def test_a_new_configuration_file_gets_the_spring_server():
    folder = shared_repository("spring-new", {
        "app/pom.xml": SPRING_POM,
        "app/src/main/resources/.keep": "",
    })

    with starting_jdtls(), Nvim("app/src/main/resources/application-dev.properties", cwd=folder) as nvim:
        nvim.wait_for("return #vim.lsp.get_clients({ bufnr = 0, name = 'spring-boot' }) == 1", 60)


# The Spring package is missing, and the check of everything Java needs records that it ran
WITHOUT_PACKAGE = """lua package.preload['plugins.java.SpringBundle'] = function()
    return { SpringBundle = { new = function()
        local package = { 'vscode-spring-boot-tools@2.2.0' }
        return { jars = function() return {} end, commands = function() return {} end,
                 missing = function() return package end }
    end } }
end package.preload['plugins.java.Preflight'] = function()
    return { Preflight = { new = function()
        return { check = function() _G.checked = true end }
    end } }
end""".replace("\n", " ")


def test_without_the_package_a_configuration_file_only_names_it():
    folder = shared_repository("spring-missing-yml", {
        "app/pom.xml": SPRING_POM,
        "app/application.yml": "server: {}\n",
        "plain/pom.xml": "<project/>\n",
        "plain/application.yml": "server: {}\n",
    })

    with Nvim("--cmd", WITHOUT_PACKAGE, "plain/application.yml", cwd=folder, columns=80) as nvim:
        assert "[java]" not in nvim.messages(), nvim.messages()

    with Nvim("--cmd", WITHOUT_PACKAGE, "app/application.yml", cwd=folder, columns=80) as nvim:
        said = [line for line in nvim.messages().splitlines() if "[java]" in line]
        assert said == ["[java] run :MasonInstall vscode-spring-boot-tools@2.2.0"], nvim.messages()
        assert not nvim.lua("return _G.checked == true"), "the whole check ran, which may download Lombok"
        assert b"Press ENTER" not in nvim.output


def test_application_yml_first():
    folder = shared_repository("spring-yml", {
        "app/pom.xml": SPRING_POM,
        "app/src/main/resources/application.yml": "server:\n  port: 8080\n",
    })
    app = os.path.join(folder, "app")

    with starting_jdtls(), Nvim("app/src/main/resources/application.yml", cwd=folder) as nvim:
        nvim.wait_for("return #vim.lsp.get_clients({ bufnr = 0, name = 'spring-boot' }) == 1", 60)
        assert nvim.lua(SPRING_CLIENTS) == [app], nvim.lua(SPRING_CLIENTS)
        assert jdtls_clients(nvim) == [app], (jdtls_clients(nvim), nvim.messages())
        assert nvim.lua("""
            return vim.tbl_count(vim.lsp.get_clients({ name = "jdtls" })[1].attached_buffers)
        """) == 0


# Two servers per project: whatever one asks of the other has to reach the other of the same project
BRIDGE = """
    _G.sent, _G.pushed = {}, {}
    local function client(id, root)
        return {
            id = id,
            config = { root_dir = root },
            is_stopped = function() return false end,
            request = function(_, method, params, handler)
                table.insert(_G.sent, { id, params.command, params.arguments })
                if handler and not _G.silent then
                    vim.schedule(function() handler(nil, "from " .. id) end)
                end
                return true
            end,
        }
    end
    _G.client = client
    _G.servers = {
        jdtls = { client(1, "/a"), client(2, "/b"), client(3, "/plain"), client(4, "/late") },
        ["spring-boot"] = { client(11, "/a"), client(12, "/b") },
    }
    _G.bridge = require("plugins.java.SpringBridge").SpringBridge.new({
        clients = function(name) return _G.servers[name] end,
        client = function(id)
            for _, list in pairs(_G.servers) do
                for _, found in ipairs(list) do
                    if found.id == id then return found end
                end
            end
        end,
        push_settings = function(spring) table.insert(_G.pushed, spring.id) end,
    })
    _G.bridge.SETTLE_MS = 50
    _G.bridge:setup()
    -- as Neovim runs the handler of a server's request: in a coroutine
    function _G.start(method, spring, params)
        local request = {}
        request.thread = coroutine.create(function()
            request.answer = _G.bridge:handlers()[method](nil, params or {}, { client_id = spring })
        end)
        assert(coroutine.resume(request.thread))
        return request
    end
    function _G.ask(method, spring, params)
        local request = _G.start(method, spring, params)
        vim.wait(2000, function() return coroutine.status(request.thread) == "dead" end)
        return request.answer
    end
    function _G.command(name, jdtls, arguments)
        return vim.lsp.commands[name](arguments, { client_id = jdtls })
    end
"""


def test_each_spring_server_talks_to_the_jdtls_of_its_project():
    with Nvim(cwd=workdir("spring-bridge"), settle=2) as nvim:
        nvim.lua(BRIDGE)
        result = nvim.lua("""
            local listen = "vscode-spring-boot.ls.start"
            local results = {}
            local function took()
                local sent = _G.sent
                _G.sent = {}
                return sent
            end

            -- jdtls of "b" asks for listening, then one of a project without a Spring server
            results.answer_is_nil = _G.command(listen, 2) == vim.NIL
            results.listen = took()
            _G.command(listen, 3)
            results.plain = took()

            -- the Spring server which starts after its jdtls asked
            _G.command(listen, 4)
            local late = _G.client(14, "/late")
            table.insert(_G.servers["spring-boot"], late)
            _G.bridge:connect(late)
            _G.bridge:connect(_G.client(19, "/nobody"))
            results.late = took()

            results.added = _G.ask("sts/addClasspathListener", 12, { callbackCommandId = "cb-b" })
            results.add = took()
            -- the classpath comes back through the editor, from jdtls
            results.forwarded = _G.command("cb-b", 2, { "classpath" }) == vim.NIL
            results.back = took()
            vim.wait(300)
            results.pushed = _G.pushed

            results.type = _G.ask("sts/javaType", 11, { name = "x" })
            results.typed = took()
            _G.ask("sts/removeClasspathListener", 12, { callbackCommandId = "cb-b" })
            results.removed = took()
            results.registered = vim.lsp.commands["cb-b"] ~= nil

            -- a Spring server whose project has no jdtls
            table.insert(_G.servers["spring-boot"], _G.client(15, "/alone"))
            results.alone = _G.ask("sts/javaType", 15) == vim.NIL
            results.nothing = took()
            return results
        """)

    listen = "sts.vscode-spring-boot.enableClasspathListening"
    assert result["answer_is_nil"] and result["listen"] == [[12, listen, [True]]], result["listen"]
    assert result["plain"] in ([], {}), result["plain"]
    assert result["late"] == [[14, listen, [True]]], result["late"]
    assert result["add"] == [[2, "sts.java.addClasspathListener", ["cb-b"]]] and result["added"] == "from 2", result
    assert result["forwarded"] and result["back"] == [[12, "cb-b", ["classpath"]]], result["back"]
    assert result["pushed"] == [12], result["pushed"]
    assert result["type"] == "from 1" and result["typed"] == [[1, "sts.java.type", {"name": "x"}]], result
    assert result["removed"] == [[2, "sts.java.removeClasspathListener", ["cb-b"]]] and not result["registered"], result
    assert result["alone"] and result["nothing"] in ([], {}), result


def test_a_slow_jdtls_is_waited_for_without_blocking():
    with Nvim(cwd=workdir("spring-slow"), settle=2) as nvim:
        nvim.lua(BRIDGE)
        result = nvim.lua("""
            _G.silent = true
            _G.bridge.TIMEOUT_MS = 100
            local request = _G.start("sts/javaType", 11)
            local results = { waiting = coroutine.status(request.thread) }
            vim.wait(2000, function() return coroutine.status(request.thread) == "dead" end)
            results.given_up = request.answer == vim.NIL
            return results
        """)

    assert result == {"waiting": "suspended", "given_up": True}, result


def test_a_restarted_jdtls_gets_a_new_listener():
    with Nvim(cwd=workdir("spring-restart"), settle=2) as nvim:
        nvim.lua(BRIDGE)
        result = nvim.lua("""
            local listen = "vscode-spring-boot.ls.start"
            _G.silent = false
            _G.command(listen, 2)
            _G.sent = {}
            _G.command(listen, 2)
            local results = { again = _G.sent }
            _G.sent = {}
            _G.servers.jdtls[2] = _G.client(21, "/b")
            _G.command(listen, 21)
            vim.wait(2000, function() return #_G.sent == 2 end)
            results.restarted = _G.sent
            return results
        """)

    listen = "sts.vscode-spring-boot.enableClasspathListening"
    assert result["again"] == [[12, listen, [True]]], result
    assert result["restarted"] == [[12, listen, [False]], [12, listen, [True]]], result


def test_the_bridge_is_wired_into_the_spring_client():
    with Nvim(cwd=workdir("spring-wired"), settle=2) as nvim:
        result = nvim.lua("""
            local spring = require("plugins.java.Container").get().spring
            local connected = {}
            spring.bridge.connect = function(_, client) table.insert(connected, client.id) end
            spring.boot.ready = function() end
            local server = spring:opts().server
            server.on_init({ id = 7 })
            local handlers = server.handlers or {}
            return {
                listener = handlers["sts/addClasspathListener"] ~= nil,
                java = handlers["sts/javaType"] ~= nil,
                connected = connected,
            }
        """)

    assert result == {"listener": True, "java": True, "connected": [7]}, result


def test_typing_goes_on_while_jdtls_is_busy():
    folder = shared_repository("spring-busy", {
        "app/pom.xml": SPRING_POM,
        "app/src/main/resources/application.yml": "server:\n  port: 8080\n",
    })
    files = workdir("spring-busy-files")
    asked = os.path.join(files, "asked")
    environment = {
        "STAND_IN_COMMAND": "vscode-spring-boot.ls.start",
        "STAND_IN_ANSWER": os.path.join(files, "answer"),
        "STAND_IN_SILENT": "sts.java.addClasspathListener",
        "STAND_IN_ASKED": asked,
    }
    os.environ.update(environment)

    try:
        with starting_jdtls(), Nvim("app/src/main/resources/application.yml", cwd=folder) as nvim:
            deadline = time.time() + 60
            while not os.path.exists(asked) and time.time() < deadline:
                time.sleep(0.2)
            assert os.path.exists(asked), nvim.messages()

            typed = time.time()
            nvim.send("Goextra: 1\x1b", wait=1)
            found = nvim.lua("return vim.fn.search('extra', 'nw')")
            waited = time.time() - typed
            assert found > 0 and waited < 4, (found, waited)
    finally:
        for name in environment:
            del os.environ[name]


def test_the_command_of_jdtls_is_answered():
    folder = shared_repository("spring-command", {
        "app/pom.xml": SPRING_POM,
        "app/src/main/resources/application.yml": "server:\n  port: 8080\n",
    })
    answer = os.path.join(workdir("spring-answer"), "answer")
    os.environ.update(STAND_IN_COMMAND="vscode-spring-boot.ls.start", STAND_IN_ANSWER=answer)

    try:
        with starting_jdtls(), Nvim("app/src/main/resources/application.yml", cwd=folder) as nvim:
            nvim.wait_for(f"return vim.fn.getfsize([==[{answer}]==]) > 0", 60)
            assert "SERVER_REQUEST_HANDLER_ERROR" not in nvim.messages(), nvim.messages()
    finally:
        del os.environ["STAND_IN_COMMAND"], os.environ["STAND_IN_ANSWER"]

    with open(answer, encoding="utf-8") as file:
        message = json.load(file)
    assert "error" not in message and "result" in message, message


def listening_ports() -> list:
    """Every TCP port something listens on: in the sandbox's own network, only what this editor started."""
    ports = []
    for table in ("/proc/net/tcp", "/proc/net/tcp6"):
        with open(table, encoding="utf-8") as file:
            ports += [line.split()[1] for line in file.readlines()[1:] if line.split()[3] == "0A"]
    return ports


def test_the_spring_server_opens_no_port():
    folder = shared_repository("spring-port", {
        "app/pom.xml": SPRING_POM,
        "app/src/main/resources/application.yml": "server:\n  port: 8080\n",
    })

    with starting_jdtls(), Nvim("app/src/main/resources/application.yml", cwd=folder) as nvim:
        nvim.wait_for("return #vim.lsp.get_clients({ bufnr = 0, name = 'spring-boot' }) == 1", 60)
        time.sleep(15)  # the embedded server comes up after the language server
        assert listening_ports() == [], listening_ports()
        assert "MCP" not in nvim.messages(), nvim.messages()


def test_without_the_package_only_one_message():
    missing = """lua package.preload['plugins.java.SpringBundle'] = function()
        return { SpringBundle = { new = function()
            local package = { 'vscode-spring-boot-tools@2.2.0' }
            return { jars = function() return {} end, commands = function() return {} end,
                     missing = function() return package end }
        end } }
    end""".replace("\n", " ")
    folder = shared_repository("spring-missing", {"app/pom.xml": SPRING_POM, "app/A.java": "class A {}\n"})

    with starting_jdtls(), Nvim("--cmd", missing, "app/A.java", cwd=folder, columns=80) as nvim:
        assert "MasonInstall vscode-spring-boot-tools" in nvim.messages(), nvim.messages()
        assert not nvim.lua("return vim.lsp.is_enabled('spring-boot')")
        assert b"Press ENTER" not in nvim.output


def test_spring_jars_are_bundled():
    with Nvim(cwd=workdir("spring-jars"), settle=2) as nvim:
        bundles = nvim.lua("""
            return require("plugins.java.Container").get().config:build(vim.fn.getcwd()).init_options.bundles
        """)

    assert any(jar.endswith("jdt-ls-extension.jar") for jar in bundles), bundles
