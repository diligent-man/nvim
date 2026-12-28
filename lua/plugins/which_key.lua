-- In conjunction with core/keymap/windows to completely disable built-in commands for <C-w>
-- A function, not "<Nop>": which-key takes over a key mapped to nothing and then waits for a second key
vim.keymap.set("n", "<C-w>", function() end)

return {
    "folke/which-key.nvim",

    version = "v3.17.0",
    pin = true,

    dependencies = { "echasnovski/mini.icons", version = "*" },
    event = "VeryLazy",

    opts = {
        preset = "classic",
        delay = 0,

        -- Keys disabled with <NOP> (see disabled_mappings in mason_lspconfig/utils/on_attach.lua) are still
        -- mappings, so they would be listed; hide them.
        ---@param mapping table
        ---@return boolean
        filter = function(mapping)
            -- Neovim reports a <NOP> mapping with an empty rhs
            local is_nop = (mapping.rhs == "" or (type(mapping.rhs) == "string" and mapping.rhs:lower() == "<nop>"))
                and mapping.callback == nil
            return not is_nop
        end,

        plugins = {
            presets = {
                windows = false,
                nav = true,
                z = true,
                g = true,
            },
        },

        win = {
            border = "rounded", -- the color is WhichKeyBorder (see utils/PluginManager.lua)
            wo = {
                -- value between 0-100 0 for fully opaque and 100 for fully transparent
                winblend = 0,
            },
        },

        layout = { spacing = 1 },
        keys = { scroll_down = "<c-j>", scroll_up = "<c-k>" },
        icons = {
            rules = {
                -- normal case for pattern
                { pattern = "buffer", icon = "", color = "orange" },
                { pattern = "emoji", icon = "😀", color = "yellow" },
                { pattern = "nvim", icon = "", color = "green" },
                { pattern = "help", icon = "󰋖", color = "purple" },
                { pattern = "command", icon = "</>", color = "silver" },
                { pattern = "markdown", icon = "󰍔", color = "azure" },
                { pattern = "java", icon = "\u{e738}", color = "red" },
                { pattern = "debug", icon = "\u{f188}", color = "red" },
                { pattern = "claude", icon = "", color = "orange" },
                { pattern = "whichkey", icon = "󰌌", color = "cyan" },

                { pattern = "register", icon = "📋", color = "white" },
                { pattern = "project", icon = "📚", color = "lightred" },
                { plugin = "nvim-tree.lua", pattern = "explorer", icon = "󰙅", color = "yellow" },
            },
        },
    },

    keys = {
        {
            "<leader>?",
            function()
                require("which-key").show({ global = false })
            end,
            desc = "Whichkey",
        },
    },
}
