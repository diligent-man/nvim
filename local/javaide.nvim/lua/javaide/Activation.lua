--[[
Loads what a Java buffer needs, once: at the first one, or when the Spring server asks for jdtls from a configuration
file.
]]

---@class Activation
---@field debugger DebuggerSetup
---@field load_jdtls fun() loads nvim-jdtls
---@field classes LibraryClass
---@field server JdtServer
---@field active boolean
local Activation = {}

Activation.__index = Activation

---@param deps table the fields above but "active"
---@return Activation
function Activation.new(deps)
    return setmetatable({
        debugger = deps.debugger,
        load_jdtls = deps.load_jdtls,
        classes = deps.classes,
        server = deps.server,
        active = false,
    }, Activation)
end

---@return void
function Activation:activate()
    if self.active then
        return
    end

    self.active = true -- first: starting a server asks for this again
    self.debugger:setup() -- nvim-jdtls gives the debugger its part when a server attaches
    self.load_jdtls() -- with its loaders of library classes, which the next line replaces
    self.classes:setup()
    self.server:setup()
end

--- Now, if there is a Java buffer, else at the first one
---@return void
function Activation:setup()
    for _, bufnr in ipairs(vim.api.nvim_list_bufs()) do
        if vim.api.nvim_buf_is_loaded(bufnr) and vim.bo[bufnr].filetype == "java" then
            self:activate()
            return
        end
    end

    vim.api.nvim_create_autocmd("FileType", {
        group = vim.api.nvim_create_augroup("JavaActivation", {}),
        pattern = "java",
        desc = "Load Java support",
        callback = function()
            self:activate()
            return true -- once
        end,
    })
end

return {
    Activation = Activation,
}
