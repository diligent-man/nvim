--- Preview in the file tree that can be closed again (nvim-tree has no action for that)
local api = require("nvim-tree.api")

local last -- what the latest preview replaced

local function buffers_by_window()
    local shown = {}
    for _, win in ipairs(vim.api.nvim_tabpage_list_wins(0)) do
        local buf = vim.api.nvim_win_get_buf(win)
        shown[win] = { buf = buf, name = vim.api.nvim_buf_get_name(buf) }
    end
    return shown
end

local function close()
    local p = last
    if not p or not vim.api.nvim_win_is_valid(p.win) or vim.api.nvim_win_get_buf(p.win) ~= p.buf then
        return false
    end
    -- edited, or opened for real with <CR>: not a preview any more
    if vim.bo[p.buf].modified or (p.temporary and vim.bo[p.buf].bufhidden ~= "delete") then
        return false
    end
    last = nil
    local previous = p.previous
    -- the window itself stays open: closing the last one beside the tree quits Neovim
    if not previous or not vim.api.nvim_buf_is_valid(previous) then
        previous = vim.api.nvim_create_buf(true, false)
    end
    vim.api.nvim_win_set_buf(p.win, previous)
    return true
end

local function toggle()
    local node = api.tree.get_node_under_cursor()
    local path = node and node.absolute_path
    -- pressed again on the previewed file: close it
    if last and last.path == path and close() then
        return
    end

    local before = buffers_by_window()
    api.node.open.preview()
    for win, now in pairs(buffers_by_window()) do
        local buf, old = now.buf, before[win] or {}
        -- the name too: Neovim reuses an empty buffer for the file, so the number can stay the same
        if (buf ~= old.buf or now.name ~= old.name) and vim.bo[buf].filetype ~= "NvimTree" then
            local previous = old.buf
            if previous == buf then
                previous = nil
            end -- the reused empty buffer: nothing to go back to
            -- several previews in a row: keep the buffer from before the first one
            if last and last.win == win and last.buf == previous then
                previous = last.previous
            end
            local temporary = vim.bo[buf].bufhidden == "delete"
            last = { win = win, buf = buf, previous = previous, temporary = temporary, path = path }
        end
    end
end

return { toggle = toggle }
