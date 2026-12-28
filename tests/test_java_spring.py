"""Spring Boot (lua/plugins/java/SpringBoot.lua and SpringBundle.lua) with the real Spring language server. jdtls is
the stand-in which never finishes its import: these tests are about which server starts where, and with what."""
import os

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


def test_spring_jars_are_bundled():
    with Nvim(cwd=workdir("spring-jars"), settle=2) as nvim:
        bundles = nvim.lua("""
            return require("plugins.java.Container").get().config:build(vim.fn.getcwd()).init_options.bundles
        """)

    assert any(jar.endswith("jdt-ls-extension.jar") for jar in bundles), bundles
