local api = vim.api
local cr_aucmd = api.nvim_create_autocmd
local cr_augroup = api.nvim_create_augroup
local SCROLLOFF_PERCENT = require("utils.constant").SCROLLOFF_PERCENT
local SIDESCROLLOFF_PERCENT = require("utils.constant").SIDESCROLLOFF_PERCENT


---@param win? integer window id, default: current window
---@return number
local function get_scrolloff(window_id)
    return math.floor(api.nvim_win_get_height(window_id or 0) * SCROLLOFF_PERCENT)
end


---@param win? integer window id, default: current window
---@return number
local function get_sidescrolloff(window_id)
    return math.floor(api.nvim_win_get_width(window_id or 0) * SIDESCROLLOFF_PERCENT)
end


-- 'scrolloff' / 'sidescrolloff' are percentages of the window size, so they must follow it:
-- set them on every (non-floating) window, and as the global default for windows created later.
---@return void
local function apply_scrolloff()
    vim.go.scrolloff = get_scrolloff()
    vim.go.sidescrolloff = get_sidescrolloff()

    for _, window_id in ipairs(api.nvim_list_wins()) do
        if api.nvim_win_get_config(window_id).relative == "" then
            vim.wo[window_id].scrolloff = get_scrolloff(window_id)
            vim.wo[window_id].sidescrolloff = get_sidescrolloff(window_id)
        end
    end
end


-- Re-apply when the layout changes (terminal resize, split/close, window moved to another tab) and
-- when entering a window (it may have been created by something that bypassed the events above).
---@return void
local function setup_scrolloff_autocmds()
    cr_aucmd({ "VimResized", "WinResized", "WinNew", "WinEnter", "TabEnter" }, {
        group = cr_augroup("ScrolloffPercent", { clear = true }),
        callback = apply_scrolloff,
    })
end


return {
    apply_scrolloff = apply_scrolloff,
    setup_scrolloff_autocmds = setup_scrolloff_autocmds,
}
