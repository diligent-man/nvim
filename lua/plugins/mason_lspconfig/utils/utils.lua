local api = vim.api
local cr_aucmd = api.nvim_create_autocmd
local cr_augroup = api.nvim_create_augroup
local cl_aucmds = api.nvim_clear_autocmds
local has = vim.fn.has
local lsp = vim.lsp


---@param bufnr number
---@return void
local function highlight_symbol(bufnr)
--Highlight references of the word under your cursor when your cursor rests there for a little while.
    local group = cr_augroup("highlight_symbol", { clear = false })

    cl_aucmds({ buffer = bufnr, group = group })

    cr_aucmd(
    { "CursorHold", "CursorHoldI" },
    {
        group = group,
        buffer = bufnr,
        callback = lsp.buf.document_highlight
    }
    )

    cr_aucmd(
    { "CursorMoved", "CursorMovedI" },
    {
        group = group,
        buffer = bufnr,
        callback = lsp.buf.clear_references,
    }
    )

    cr_aucmd(
    { "LspDetach" },
    {
        group = group,
        buffer = bufnr,
        callback = function(_)
            lsp.buf.clear_references()
            cl_aucmds{ group = group, buffer = bufnr }
        end
    }
    )
end


---@param triggerChr? string[] the server's triggerCharacters, optional in the protocol
---@return boolean
local function check_triggeredChr(triggerChr)
    local cur_line = api.nvim_get_current_line()
    local pos = api.nvim_win_get_cursor(0)[2]

    -- At column 0 nothing was typed yet; sub(-1, -1) below would read the end of the line
    if triggerChr == nil or pos == 0 then
        return false
    end

    local prev_char = cur_line:sub(pos - 1, pos - 1)
    local cur_char = cur_line:sub(pos, pos)

    for _, char in ipairs(triggerChr) do
        if cur_char == char or prev_char == char then
            return true
        end
    end
    return false
end


---@param client table
---@param method table
---@param bufnr? integer some lsp support methods only in specific files
---@return boolean
local function is_method_supported(client, method, bufnr)
-- This function resolves a difference between neovim nightly (version 0.11) and stable (version 0.10)
    if has("nvim-0.11") == 1 then
        return client:supports_method(method, bufnr)
    else
        return client.supports_method(method, { bufnr = bufnr })
    end
end


-- Close the hover info window of the current buffer.
---@return boolean true when a window was closed
local function close_hover()
    -- vim.lsp.util.open_floating_preview() stores the float's window id in the source buffer
    local win = vim.b.lsp_floating_preview
    if win and api.nvim_win_is_valid(win) then
        api.nvim_win_close(win, true)
        return true
    end
    return false
end


-- Show the hover info of the symbol under the cursor, or hide it when it is already shown.
---@return void
local function toggle_hover()
    if not close_hover() then
        -- 'winborder' is empty in this config, so without this the window has no border at all
        lsp.buf.hover({ border = "rounded" })
    end
end


return {
    highlight_symbol = highlight_symbol,
    check_triggeredChr = check_triggeredChr,
    is_method_supported = is_method_supported,
    close_hover = close_hover,
    toggle_hover = toggle_hover,
}
