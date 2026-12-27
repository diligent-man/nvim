-- Ref: https://neovim.io/doc/user/diagnostic.html#vim.diagnostic.config() at vim.diagnostic section

---@type table
local diagnostic_cfg = {
    float = { border = "rounded", source = "if_many" },
    update_in_insert = true, -- instead of on InsertLeave event
    severity_sort = true, -- ERROR > WARN > INFO > HINT
    underline = false,

    -- in-line diagnosed msg
    virtual_text = {
        current_line = false,
        source = "if_many",
        spacing = 0,

        ---@param diagnostic table
        prefix = function(diagnostic)
            return "" -- Add PEP (Python) later
        end,

        ---@param diagnostic table
        suffix = function(diagnostic)
            return "" -- Check later
        end,
    },

    signs = {
        text = {
            [vim.diagnostic.severity.ERROR] = "󰅚",
            [vim.diagnostic.severity.WARN] = "󰀪",
            [vim.diagnostic.severity.HINT] = "󰌶",
            [vim.diagnostic.severity.INFO] = "󰋽",
        },
        numhl = {
            [vim.diagnostic.severity.WARN] = "DraculaYellow",
            [vim.diagnostic.severity.HINT] = "DraculaCyan",
            [vim.diagnostic.severity.ERROR] = "DraculaRed",
            [vim.diagnostic.severity.INFO] = "DraculaLightGreen",
        },
    },
}

vim.diagnostic.config(diagnostic_cfg)
