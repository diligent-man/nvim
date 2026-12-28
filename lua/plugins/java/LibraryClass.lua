--[[
Loads a class of a library into its "jdt://" buffer. nvim-jdtls asks the server of the alternate buffer, which during a
jump names another file: with two projects open, the wrong server answers with nothing. Here each server is asked until
one has the class.
]]

---@class LibraryClass
---@field notify fun(message: string, level?: integer)
---@field jdtls fun(): table the nvim-jdtls module
local LibraryClass = {
    TIMEOUT_MS = 5000,
}

LibraryClass.__index = LibraryClass

---@param deps {notify: fun(message: string, level?: integer), jdtls: fun(): table}
---@return LibraryClass
function LibraryClass.new(deps)
    return setmetatable({ notify = deps.notify, jdtls = deps.jdtls }, LibraryClass)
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
        -- short enough for one line: a second line waits for a key
        self.notify("no server has this class. Open its project, then :edit", vim.log.levels.WARN)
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

--- In place of the loaders of nvim-jdtls. It has two, for "jdt://*" and "*.class", and a "jdt://" name ends in
--- ".class": both would run
---@return void
function LibraryClass:setup()
    local group = vim.api.nvim_create_augroup("jdtls", { clear = false }) -- the group of nvim-jdtls
    vim.api.nvim_clear_autocmds({ group = group, event = "BufReadCmd" })
    vim.api.nvim_create_autocmd("BufReadCmd", {
        group = group,
        pattern = "jdt://*",
        desc = "Ask the Java servers for a class of a library",
        callback = function(args)
            self:open(args.buf, args.match)
        end,
    })
    vim.api.nvim_create_autocmd("BufReadCmd", {
        group = group,
        pattern = "*.class",
        desc = "Decompile a class file",
        callback = function(args)
            if not vim.startswith(args.match, "jdt://") then
                self.jdtls().open_classfile(args.buf, args.match)
            end
        end,
    })
end

return {
    LibraryClass = LibraryClass,
}
