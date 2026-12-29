--[[
Loads a class of a library into its "jdt://" buffer. nvim-jdtls asks the server of the alternate buffer, which during a
jump names another file: with two projects open, the wrong server answers with nothing. Here each server is asked until
one has the class.
]]

---@class LibraryClass
---@field notify fun(message: string, level?: integer)
---@field jdtls fun(): table the nvim-jdtls module
---@field clients fun(): vim.lsp.Client[] the Java servers
local LibraryClass = {
    -- how long a jump waits for the class, to put the cursor into it
    TIMEOUT_MS = 5000,
}

LibraryClass.__index = LibraryClass

---@param deps {notify: fun(message: string, level?: integer), jdtls: fun(): table, clients: fun(): table[]}
---@return LibraryClass
function LibraryClass.new(deps)
    return setmetatable({ notify = deps.notify, jdtls = deps.jdtls, clients = deps.clients }, LibraryClass)
end

---@param buf integer
---@param client vim.lsp.Client
---@param source string
---@return void
function LibraryClass:fill(buf, client, source)
    vim.bo[buf].modifiable = true
    vim.bo[buf].swapfile = false
    vim.bo[buf].buftype = "nofile" -- before the file type, which would start a server for a buffer of a file
    vim.bo[buf].filetype = "java"
    vim.api.nvim_buf_set_lines(buf, 0, -1, false, vim.split((source:gsub("\r\n", "\n")), "\n", { plain = true }))
    vim.bo[buf].modifiable = false
    vim.lsp.buf_attach_client(buf, client.id)
end

---@return void
function LibraryClass:report_unknown()
    -- short enough for one line: a second line waits for a key
    self.notify("no server has this class. Open its project, then :edit", vim.log.levels.WARN)
end

--- Ask all servers at once: the first which has the class fills the buffer, however long it takes
---@param buf integer
---@param uri string
---@return void
function LibraryClass:open(buf, uri)
    local clients = self.clients()
    local pending, settled = #clients, #clients == 0

    if settled then
        self:report_unknown()
    end

    for _, client in ipairs(clients) do
        client:request("java/classFileContents", { uri = uri }, function(_, source)
            pending = pending - 1

            if settled or not vim.api.nvim_buf_is_loaded(buf) then -- closed by the user meanwhile
                return
            end

            if type(source) == "string" and source ~= "" then
                settled = true
                self:fill(buf, client, source)
            elseif pending == 0 then
                settled = true
                self:report_unknown()
            end
        end, buf)
    end

    -- whoever opened the buffer goes on to set the cursor in it
    if not vim.wait(self.TIMEOUT_MS, function()
        return settled
    end) then
        self.notify("still looking for this class")
    end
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
