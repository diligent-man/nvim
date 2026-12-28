-- Java: jdtls started by nvim-jdtls, one server per project. The classes beside this file do the work; Container.lua
-- wires them together
return {
    "mfussenegger/nvim-jdtls",

    -- the newest release tag is far behind, so pin the commit
    branch = "master",
    commit = "6e9d953f0b82bccdb834cfde0e893f3119c22592",
    pin = true,

    ft = "java",
    dependencies = {
        "mason-org/mason.nvim",
        "saghen/blink.cmp",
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
                -- the panel opens with the program's output, and only when asked for otherwise
                require("dap-view").setup({ auto_toggle = "open_term" })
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
