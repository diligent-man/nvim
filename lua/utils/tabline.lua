--[[
    Tab line that shows only the file name of the current window of each tab.
Set as 'tabline' in core/options/global.lua.
]]
---@return string
local function render()
    local current = vim.api.nvim_get_current_tabpage()
    local parts = {}

    for number, tabpage in ipairs(vim.api.nvim_list_tabpages()) do
        local buf = vim.api.nvim_win_get_buf(vim.api.nvim_tabpage_get_win(tabpage))
        local name = vim.fn.fnamemodify(vim.api.nvim_buf_get_name(buf), ":t")
        if name == "" then
            name = "[No Name]"
        end

        -- "%<number>T" makes the label clickable; "%" in a file name must be doubled
        table.insert(
            parts,
            string.format(
                "%%#%s#%%%dT %s ",
                tabpage == current and "TabLineSel" or "TabLine",
                number,
                (name:gsub("%%", "%%%%"))
            )
        )
    end

    return table.concat(parts) .. "%#TabLineFill#%T"
end

return {
    render = render,
}
