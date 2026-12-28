--[[
Loads a class of a library into its "jdt://" buffer. nvim-jdtls asks the server of the alternate buffer, which during a
jump names another file: with two projects open, the wrong server answers with nothing. Here each server is asked until
one has the class.
]]

---@class LibraryClass
---@field notify fun(message: string, level?: integer)
local LibraryClass = {
    TIMEOUT_MS = 5000,
}

LibraryClass.__index = LibraryClass

---@param deps {notify: fun(message: string, level?: integer)}
---@return LibraryClass
function LibraryClass.new(deps)
    return setmetatable({ notify = deps.notify }, LibraryClass)
end

---@param buf integer
---@param uri string
---@return vim.lsp.Client|nil client the server which has the class
---@return string|nil source
function LibraryClass:find(buf, uri)
    for _, client in ipairs(vim.lsp.get_clients({ name = "jdtls" })) do
        local answer = client:request_sync("java/classFileContents", { uri = uri }, self.TIMEOUT_MS, buf)

        if answer and type(answer.result) == "string" and answer.result ~= "" then
            return client, answer.result
        end
    end
end

---@param buf integer
---@param uri string
---@return void
function LibraryClass:open(buf, uri)
    local client, source = self:find(buf, uri)

    if not source then
        self.notify("no Java server could give this class. Open a Java file of its project, then :edit", vim.log.levels.WARN)
        return
    end

    vim.bo[buf].modifiable = true
    vim.bo[buf].swapfile = false
    vim.bo[buf].buftype = "nofile" -- before the file type, which would start a server for a buffer of a file
    vim.bo[buf].filetype = "java"
    vim.api.nvim_buf_set_lines(buf, 0, -1, false, vim.split((source:gsub("\r\n", "\n")), "\n", { plain = true }))
    vim.bo[buf].modifiable = false
    vim.lsp.buf_attach_client(buf, client.id)
end

--- In place of the one of nvim-jdtls
---@return void
function LibraryClass:setup()
    local group = vim.api.nvim_create_augroup("jdtls", { clear = false }) -- the group of nvim-jdtls
    vim.api.nvim_clear_autocmds({ group = group, event = "BufReadCmd", pattern = "jdt://*" })
    vim.api.nvim_create_autocmd("BufReadCmd", {
        group = group,
        pattern = "jdt://*",
        desc = "Ask the Java servers for a class of a library",
        callback = function(args)
            self:open(args.buf, args.match)
        end,
    })
end

return {
    LibraryClass = LibraryClass,
}
