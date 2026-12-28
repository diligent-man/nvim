--[[
Changes Java source on request: imports, extractions, formatting, and the reload after a build file changed.
]]

---@class Editor
---@field jdtls fun(): table the nvim-jdtls module
---@field clients fun(bufnr: integer): vim.lsp.Client[] the Java servers of a buffer
---@field notify fun(message: string, level?: integer)
---@field pending table<integer, integer> the server which a buffer's format was asked of, until it answers
local Editor = {
    EXTRACTIONS = { variable = "extract_variable", constant = "extract_constant", method = "extract_method" },
}

Editor.__index = Editor

---@param deps {jdtls: fun(): table, clients: fun(bufnr: integer): table[], notify: fun(message: string, level?: integer)}
---@return Editor
function Editor.new(deps)
    return setmetatable({ jdtls = deps.jdtls, clients = deps.clients, notify = deps.notify, pending = {} }, Editor)
end

---@return void
function Editor:organize_imports()
    self.jdtls().organize_imports()
end

---@param kind "variable"|"constant"|"method"
---@param visual boolean extract the selection which was just left, not what is at the cursor
---@return void
function Editor:extract(kind, visual)
    self.jdtls()[self.EXTRACTIONS[kind]]({ visual = visual })
end

--- The selection, which is left. Neovim's own format takes a block for no selection at all, so it is its lines here
---@param bufnr integer
---@param encoding string
---@return table|nil range as LSP has it, nil outside visual mode
function Editor:selection(bufnr, encoding)
    local mode = vim.api.nvim_get_mode().mode:sub(1, 1)

    if mode ~= "v" and mode ~= "V" and mode ~= "\22" then
        return
    end

    vim.cmd("normal! \27") -- the marks of a selection are set when it is left
    local from = vim.api.nvim_buf_get_mark(bufnr, "<")
    local to = vim.api.nvim_buf_get_mark(bufnr, ">")

    if mode == "v" then
        return vim.lsp.util.make_given_range_params(from, to, bufnr, encoding).range
    end

    -- not through the function above: it goes one past the end, which on an empty line is the next one
    local last = vim.api.nvim_buf_get_lines(bufnr, to[1] - 1, to[1], true)[1]

    return {
        start = { line = from[1] - 1, character = 0 },
        ["end"] = { line = to[1] - 1, character = vim.str_utfindex(last, encoding) },
    }
end

--- The file, or the selection in visual mode. Indented as the buffer is, so a project's ".editorconfig" counts.
--- In the background: the first format of a server takes many seconds
---@return void
function Editor:format()
    local bufnr = vim.api.nvim_get_current_buf()
    local client = self.clients(bufnr)[1]

    if not client then
        self.notify("no Java server is attached to this file", vim.log.levels.WARN)
        return
    end

    if self.pending[bufnr] == client.id then -- another id: that server is gone, and no answer will come
        self.notify("still formatting")
        return
    end

    local params = vim.lsp.util.make_formatting_params()
    params.range = self:selection(bufnr, client.offset_encoding)
    local method = params.range and "textDocument/rangeFormatting" or "textDocument/formatting"
    local text = vim.api.nvim_buf_get_lines(bufnr, 0, -1, false)
    self.pending[bufnr] = client.id

    local sent = client:request(method, params, function(err, edits)
        self.pending[bufnr] = nil

        if not vim.api.nvim_buf_is_loaded(bufnr) then
            return
        end

        if err then
            self.notify("not formatted: " .. err.message, vim.log.levels.WARN)
        elseif not vim.deep_equal(vim.api.nvim_buf_get_lines(bufnr, 0, -1, false), text) then
            -- the edits are for the text which was sent: in another one they would cut it up
            self.notify("not formatted: the file changed meanwhile", vim.log.levels.WARN)
        elseif edits then
            vim.lsp.util.apply_text_edits(edits, bufnr, client.offset_encoding)
        end
    end, bufnr)

    if not sent then
        self.pending[bufnr] = nil -- the server is stopping
    end
end

--- Read the build files again, of all projects of the server
---@return void
function Editor:reload()
    self.jdtls().update_projects_config({ select_mode = "all" })
end

return {
    Editor = Editor,
}
