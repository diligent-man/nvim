--[[
   There are six fields can be configured
        cmd (table): Override the default command used to start the server
        filetypes (table): Override the default list of associated filetypes for the server
        capabilities (table): Override fields in capabilities. Can be used to disable certain LSP features.
        settings (table): Override the default settings passed when initializing the server.
        root_markers (table): A list of files or folders. We will use this to determine the root of the project.

   MUST have fields:
       + version: retrieved from official github
       + doc: url to official doc
       + default_cfg: url to default server config
       + opts
           - filetypes
           - root_markers

   Optional fields: the rest
   enable = false: the server is installed, but something else starts it
]]

---@type table
local servers = {
    ["lua_ls"] = {
        version = "3.15.0",
        doc = "https://luals.github.io/wiki/configuration/",
        default_cfg = "https://github.com/neovim/nvim-lspconfig/blob/master/lua/lspconfig/configs/lua_ls.lua",
        opts = {
            filetypes = { "lua" },
            root_markers = {
                ".luarc.jsonc",
                ".luacheckrc",
                ".stylua.toml",
                "stylua.toml",
                "selene.toml",
                "selene.yml",
                ".luarc.json",
                ".git",
            },
        },
    },

    ["stylua"] = {
        version = "v2.1.0",
        doc = "https://roblox.github.io/lua-style-guide/",
        default_cfg = nil,
        install_method = "mason",
        opts = {
            filetypes = { "lua" },
            root_markers = {
                ".luarc.jsonc",
                ".luacheckrc",
                ".stylua.toml",
                "stylua.toml",
                "selene.toml",
                "selene.yml",
                ".luarc.json",
                ".git",
            },
        },
    },

    ["pyright"] = {
        version = "1.1.403",
        doc = "https://microsoft.github.io/pyright/#/",
        default_cfg = "https://github.com/neovim/nvim-lspconfig/blob/master/lua/lspconfig/configs/pyright.lua",
        opts = {
            root_markers = {
                "pyproject.toml",
                "setup.py",
                "setup.cfg",
                "requirements.txt",
                "Pipfile",
                "pyrightconfig.json",
                ".git",
            },
        },
    },

    ["clangd"] = {
        version = "20.1.8",
        doc = "https://clangd.llvm.org/",
        default_cfg = "https://github.com/neovim/nvim-lspconfig/blob/master/lua/lspconfig/configs/clangd.lua",
        opts = {
            filetypes = { "c", "cpp", "objc", "objcpp", "cuda", "proto" },
            root_markers = { ".git" },
        },
    },

    -- The debugger and the test runner of jdtls: jars which it loads (local/javaide.nvim), not servers
    ["java-debug-adapter"] = {
        version = "0.59.0",
        doc = "https://github.com/microsoft/java-debug",
        default_cfg = nil,
        install_method = "mason",
        opts = { filetypes = { "java" }, root_markers = {} },
    },

    ["java-test"] = {
        version = "0.47.0",
        doc = "https://github.com/microsoft/vscode-java-test",
        default_cfg = nil,
        install_method = "mason",
        opts = { filetypes = { "java" }, root_markers = {} },
    },

    -- Spring Boot's language server and its jdtls jars (local/javaide.nvim): spring-boot.nvim starts the server
    ["vscode-spring-boot-tools"] = {
        version = "2.2.0",
        doc = "https://github.com/spring-projects/sts4",
        default_cfg = nil,
        install_method = "mason",
        opts = { filetypes = { "java" }, root_markers = {} },
    },

    ["jdtls"] = {
        version = "v1.64.0",
        doc = "https://projects.eclipse.org/projects/eclipse.jdt.ls",
        default_cfg = "https://github.com/neovim/nvim-lspconfig/blob/master/lua/lspconfig/configs/jdtls.lua",

        -- Mason's registry points at a deleted Eclipse snapshot, so jdtls is installed outside Mason:
        -- scripts/install_jdtls.sh puts the milestone build in ~/App/jdtls-<version> and a
        -- ~/.local/bin/jdtls wrapper (runs it on Java 25). It runs automatically when jdtls is missing.
        -- To go back to Mason later, delete these two lines and run :MasonUpdate.
        install_method = "manual",
        manual = { cmd = "jdtls", script = "scripts/install_jdtls.sh" },
        -- Not enabled from here: nvim-jdtls starts it, one server per project (local/javaide.nvim)
        enable = false,
        opts = {
            filetypes = { "java" },
            root_markers = {
                -- Multi-module projects
                ".git",
                "build.gradle",
                "build.gradle.kts",

                -- Single-module projects
                "build.xml", -- Ant
                "pom.xml", -- Maven
                "settings.gradle", -- Gradle
                "settings.gradle.kts", -- Gradle
            },
        },
    },

    ["bashls"] = {
        version = "5.6.0",
        doc = "https://github.com/bash-lsp/bash-language-server?tab=readme-ov-file",
        default_cfg = "https://github.com/neovim/nvim-lspconfig/blob/master/lua/lspconfig/configs/bashls.lua",
        opts = {
            filetypes = { "bash", "sh" },
            root_markers = { ".git" },
        },
    },

    -- The installed nvim-lspconfig has no built-in config for this server, so "cmd" must be given here;
    -- without it Neovim never starts the server.
    ["docker_language_server"] = {
        version = "v0.15.0",
        doc = "https://github.com/docker/docker-language-server",
        default_cfg = nil,
        opts = {
            cmd = { "docker-language-server", "start", "--stdio" },
            filetypes = { "dockerfile" },
            root_markers = { "Dockerfile", ".git" },
        },
    },

    -- Database connection ?
    ["sqls"] = {
        version = "v0.2.28",
        doc = "https://github.com/sqls-server/sqls?tab=readme-ov-file",
        default_cfg = "https://github.com/neovim/nvim-lspconfig/blob/master/lua/lspconfig/configs/sqls.lua",
        supported_db = { "MySQL", "PostgreSQL", "SQLite3", "MSSQL", "H2", "Vertica" },
        opts = {
            filetypes = { "sql", "mysql" },
            root_markers = { ".git" },
        },
    },

    ["cmake"] = {
        version = "0.1.11",
        doc = "https://github.com/regen100/cmake-language-server",
        default_cfg = "https://github.com/neovim/nvim-lspconfig/blob/master/lua/lspconfig/configs/cmake.lua",
        opts = {
            filetypes = {
                "cmake",
                "CMakeList.txt", -- added
            },
            root_markers = { ".git" },
        },
    },
}

return {
    servers = servers,
}
