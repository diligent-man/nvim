-- Bracket pairs in the colour of their depth, as IntelliJ's Rainbow Brackets draws them. The colours are set in
-- utils/PluginManager.lua
return {
    "HiPhish/rainbow-delimiters.nvim",
    commit = "65734f76783705255d9ede8a6e4692e1572801a5", -- v0.9.1 + more
    pin = true,

    event = { "BufReadPre", "BufNewFile" },

    -- Read by the plugin when it loads
    init = function()
        vim.g.rainbow_delimiters = {
            highlight = {
                "RainbowBracket1",
                "RainbowBracket2",
                "RainbowBracket3",
                "RainbowBracket4",
                "RainbowBracket5",
            },
            -- where the config's treesitter highlighting is on (plugins/treesitter/attach.lua)
            condition = function(bufnr)
                return vim.treesitter.highlighter.active[bufnr] ~= nil
            end,
        }
    end,
}
