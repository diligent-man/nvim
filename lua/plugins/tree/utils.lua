local list_wins = vim.api.nvim_list_wins
local win_close = vim.api.nvim_win_close
local win_get_buf = vim.api.nvim_win_get_buf
local win_get_tabpage = vim.api.nvim_win_get_tabpage
local tabpage_list_wins = vim.api.nvim_tabpage_list_wins
local getbufinfo = vim.fn.getbufinfo
local vicmd = vim.cmd
local schedule = vim.schedule
local map = vim.tbl_map
local filter = vim.tbl_filter
local isempty = vim.tbl_isempty

--- Popups (which-key, Mason, Telescope, ...) are not part of the window layout
---@param winnr number
---@return boolean
local function is_floating(winnr)
    return vim.api.nvim_win_get_config(winnr).relative ~= ""
end

local function autoclose_tab_buffer(winnr)
    --[[
This will:
    Close the tab if nvim-tree is the last buffer in the tab (after closing a buffer)
    Close vim if nvim-tree is the last buffer (after closing a buffer)
    Close nvim-tree across all tabs when one nvim-tree buffer is manually closed if and only if tabs.sync.close is set.
Ref: https://github.com/nvim-tree/nvim-tree.lua/wiki/Auto-Close#background (@rwblokzijl)
]]
    local api = require("nvim-tree.api")

    if is_floating(winnr) then
        return
    end

    local tabnr = win_get_tabpage(winnr)

    local bufnr = win_get_buf(winnr)
    local buf_info = getbufinfo(bufnr)[1]

    local tab_wins = filter(function(w)
        return w ~= winnr and not is_floating(w)
    end, tabpage_list_wins(tabnr))
    local tab_bufs = map(win_get_buf, tab_wins)

    -- close buffer was nvim tree
    if buf_info.name:match(".*NvimTree_%d*$") then
        -- Close all nvim tree on :q
        if not isempty(tab_bufs) then -- and was not the last window (not closed automatically by code below)
            api.tree.close()
        end
    else -- else closed buffer was normal buffer
        if #tab_bufs == 1 then -- if there is only 1 buffer left in the tab
            local last_buf_info = getbufinfo(tab_bufs[1])[1]

            if last_buf_info.name:match(".*NvimTree_%d*$") then -- and that buffer is nvim tree
                schedule(function()
                    if not vim.api.nvim_win_is_valid(tab_wins[1]) then
                        return
                    end

                    local layout_wins = filter(function(w)
                        return not is_floating(w)
                    end, list_wins())
                    if #layout_wins == 1 then -- if its the last buffer in vim
                        vicmd("quit") -- then close all of vim
                    else -- else there are more tabs open
                        win_close(tab_wins[1], true) -- then close only the tab
                    end
                end)
            end
        end
    end
end

return {
    autoclose_tab_buffer = autoclose_tab_buffer,
}
