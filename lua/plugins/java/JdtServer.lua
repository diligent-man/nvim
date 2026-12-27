--[[
Starts jdtls for Java buffers and attaches them: one server per project.
]]

---@class JdtServer
---@field project_root ProjectRoot
---@field config ServerConfig
---@field preflight Preflight
---@field jdtls fun(): table the nvim-jdtls module
local JdtServer = {}

JdtServer.__index = JdtServer

---@param deps table the fields above
---@return JdtServer
function JdtServer.new(deps)
    return setmetatable({
        project_root = deps.project_root,
        config = deps.config,
        preflight = deps.preflight,
        jdtls = deps.jdtls,
    }, JdtServer)
end

--- Attach the buffer to the server of its project, starting it if needed
---@param bufnr integer
---@param opts? {attach?: boolean, root?: string} attach = false only starts the server
---@return integer|nil client id
function JdtServer:start(bufnr, opts)
    opts = opts or {}
    local name = vim.api.nvim_buf_get_name(bufnr)

    -- Only files: not a scratch buffer and not a class of a library, which has a "jdt://" name
    if name == "" or vim.bo[bufnr].buftype ~= "" or not vim.startswith(vim.uri_from_bufnr(bufnr), "file://") then
        return
    end

    if not self.preflight:check() then
        return
    end

    local config = self.config:build(opts.root or self.project_root:find(name))

    -- In the buffer itself: nvim-jdtls writes a new file before it attaches, and takes the current buffer for it
    return vim.api.nvim_buf_call(bufnr, function()
        return self.jdtls().start_or_attach(
            config,
            { dap = { hotcodereplace = "auto" } },
            { bufnr = bufnr, attach = opts.attach }
        )
    end)
end

--- From now on, and for the Java buffers which are already there
---@return void
function JdtServer:setup()
    vim.api.nvim_create_autocmd("FileType", {
        group = vim.api.nvim_create_augroup("JavaServer", { clear = true }),
        pattern = "java",
        desc = "Start jdtls, or attach to the one of the project",
        callback = function(args)
            self:start(args.buf)
        end,
    })

    for _, bufnr in ipairs(vim.api.nvim_list_bufs()) do
        if vim.api.nvim_buf_is_loaded(bufnr) and vim.bo[bufnr].filetype == "java" then
            self:start(bufnr)
        end
    end
end

return {
    JdtServer = JdtServer,
}
