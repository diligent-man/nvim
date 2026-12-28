-- Java: jdtls started by nvim-jdtls, one server per project. The classes beside this file do the work; Container.lua
-- wires them together
-- Spring Boot's language server, for Java, application.yml and application.properties. Any other yaml or properties
-- file loads nothing of Java
local configuration_files = "{application,bootstrap}*.{yml,yaml,properties}"

local spring_boot = {
    "JavaHello/spring-boot.nvim",

    commit = "9880be48170a21d97444b1eba75853fd3bad33c3",
    pin = true,

    ft = "java",
    event = { "BufReadPre " .. configuration_files, "BufNewFile " .. configuration_files },
    dependencies = { "mason-org/mason.nvim" },

    config = function()
        require("plugins.java.Container").get().spring:setup()
    end,
}

local jdtls = {
    "mfussenegger/nvim-jdtls",

    -- the newest release tag is far behind, so pin the commit
    branch = "master",
    commit = "6e9d953f0b82bccdb834cfde0e893f3119c22592",
    pin = true,

    ft = "java",
    dependencies = {
        "mason-org/mason.nvim",
        "saghen/blink.cmp",
        "JavaHello/spring-boot.nvim", -- its commands have to be there before jdtls imports a Spring project
        {
            "mfussenegger/nvim-dap",
            branch = "master",
            commit = "844fb68fb8716fb85e68e133668f4f195ac7aa5f",
            pin = true,
            lazy = true,
            dependencies = {
                {
                    "igorlfs/nvim-dap-view",
                    version = "v1.4.0",
                    commit = "9006e21a7a7fe6e9d9f2543e714f49a829a729d1",
                    pin = true,
                    lazy = true,
                },
            },
            config = function()
                -- The panel opens only when asked for. The output of a Java program is in the Run window, not in it
                require("dap-view").setup({
                    auto_toggle = "open_term",
                    windows = { terminal = { hide = { "java" } } },
                })

                require("dap").listeners.before.initialize["java-command"] = function(session)
                    if session.config.type == "java" then
                        require("plugins.java.Container").get().command:watch(session)
                    end
                end

                require("dap").listeners.after.launch["java-output"] = function(session, failed)
                    -- a launch which failed has no program; an attached one has no terminal
                    if not failed and session.config.type == "java" and session.term_buf then
                        require("plugins.java.Container").get().run_window:show(session)
                    end
                end
            end,
        },
    },

    -- Neovim's ":LspRestart" and ":LspStart" enable a server by its name. Without this, that is the jdtls of
    -- nvim-lspconfig: beside or instead of ours, with files written into the project, and showing its status with
    -- 'echo "<message>"'
    init = function()
        local function java()
            return require("plugins.java.Container").get()
        end

        vim.lsp.config("jdtls", {
            -- "on_dir" is never called, so Neovim starts no client itself: ours is started here
            root_dir = function(bufnr)
                java().server:start(bufnr)
            end,
            handlers = {
                ["language/status"] = function(_, result)
                    java().messages:status(result)
                end,
            },
        })
    end,

    config = function()
        local java = require("plugins.java.Container").get()
        java.classes:setup() -- the plugin's own loader of library classes is there by now
        java.server:setup()
    end,
}

return { jdtls, spring_boot }
