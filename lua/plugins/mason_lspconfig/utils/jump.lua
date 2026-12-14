--[[
  Go to definition, and back/forward between those jumps (like JetBrains' Navigate Back/Forward).

  Neovim's jumplist (<C-o>) is not used for going back: it also holds every file opened before,
  e.g. from the file tree, so "back" before any definition jump lands in the tree. Here only the
  jumps made by go_to_definition() are remembered.
]]

---@class JumpLocation
---@field buf integer
---@field pos integer[]  {row, col} as in nvim_win_get_cursor()


---@type integer
local MAX_HISTORY = 100

---@type {back: JumpLocation[], forward: JumpLocation[]}
local history = {back = {}, forward = {}}


---@return JumpLocation
local function current_location()
    return {buf = vim.api.nvim_get_current_buf(), pos = vim.api.nvim_win_get_cursor(0)}
end


---@param a JumpLocation
---@param b JumpLocation
---@return boolean
local function same_location(a, b)
    return a.buf == b.buf and a.pos[1] == b.pos[1] and a.pos[2] == b.pos[2]
end


---@param stack JumpLocation[]
---@param loc JumpLocation
---@return void
local function push(stack, loc)
    table.insert(stack, loc)
    if #stack > MAX_HISTORY then
        table.remove(stack, 1)
    end
end


---@param loc JumpLocation
---@return boolean false when the buffer no longer exists
local function go_to(loc)
    if not vim.api.nvim_buf_is_valid(loc.buf) then
        return false
    end
    vim.api.nvim_set_current_buf(loc.buf)
    local last_line = vim.api.nvim_buf_line_count(loc.buf)
    pcall(vim.api.nvim_win_set_cursor, 0, {math.min(loc.pos[1], last_line), loc.pos[2]})
    return true
end


-- Move to the newest location of `from` that still exists and differs from the current one;
-- the current location goes onto `to`. Does nothing when `from` is empty.
---@param from JumpLocation[]
---@param to JumpLocation[]
---@return void
local function step(from, to)
    local origin = current_location()
    while #from > 0 do
        local loc = table.remove(from)
        if not same_location(loc, origin) and go_to(loc) then
            push(to, origin)
            return
        end
    end
end


---@return void
local function go_to_definition()
    local origin = current_location()

    vim.lsp.buf.definition({
        on_list = function(opts)
            if #opts.items == 0 then
                vim.notify("No definition found", vim.log.levels.INFO)
                return
            end

            push(history.back, origin)
            history.forward = {}

            local item = opts.items[1]
            local client = opts.context and vim.lsp.get_client_by_id(opts.context.client_id)
            if #opts.items == 1 and item.user_data and client then
                vim.lsp.util.show_document(item.user_data, client.offset_encoding, {reuse_win = true, focus = true})
            else
                -- Several definitions: let the user pick from the quickfix list (what Neovim does by default)
                vim.fn.setqflist({}, " ", opts)
                vim.cmd(#opts.items == 1 and "cfirst" or "copen")
            end
        end,
    })
end


---@return void
local function back()
    step(history.back, history.forward)
end


return {
    go_to_definition = go_to_definition,
    back = back,
}
