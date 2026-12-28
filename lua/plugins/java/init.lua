-- Java: jdtls started by nvim-jdtls, one server per project. The classes beside this file do the work; Container.lua
-- wires them together
return {
    "mfussenegger/nvim-jdtls",

    -- the newest release tag is far behind, so pin the commit
    branch = "master",
    commit = "6e9d953f0b82bccdb834cfde0e893f3119c22592",
    pin = true,

    ft = "java",
    dependencies = { "mason-org/mason.nvim", "saghen/blink.cmp" },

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
