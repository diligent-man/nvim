local cr_aucmd = vim.api.nvim_create_autocmd
local expand = vim.fn.expand


---@type table
local utils = require("plugins.tree.utils")


---@type function
local autoclose_tab_buffer = utils.autoclose_tab_buffer


cr_aucmd(
"WinClosed",
{
    nested = true,
    callback = function()
        local winnr = tonumber(expand("<amatch>"))
        -- Called now: the window is gone once this event is over. What has to wait is scheduled inside
        autoclose_tab_buffer(winnr)
    end
}
)
