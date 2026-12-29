--[[
jdtls: its client for each project, what it says, and what is asked of it for the source code.
]]

---@class javaide.ServerDeps
---@field options table see Options.lua
---@field notify fun(message: string, level?: integer)
---@field project_root ProjectRoot
---@field toolchain {jdks: JdkCatalog, lombok: Lombok, providers: table[], preflight: Preflight}
---@field format_profile string an Eclipse formatter profile named "nvim"
---@field on_attach fun(client: vim.lsp.Client, bufnr: integer)
---@field before_start fun() loads what a server needs, before one is started

---@param deps javaide.ServerDeps
---@return {server: JdtServer, config: ServerConfig, readiness: Readiness, messages: ServerMessages,
---  classes: LibraryClass, editor: Editor}
local function build(deps)
    local ffi = require("ffi")
    pcall(ffi.cdef, "int flock(int fd, int operation);")

    local function jdtls()
        return require("jdtls")
    end

    local readiness = require("javaide.server.Readiness").Readiness.new()
    local messages = require("javaide.server.ServerMessages").ServerMessages.new({ notify = deps.notify })

    local config = require("javaide.server.ServerConfig").ServerConfig.new({
        workspace = require("javaide.server.Workspace").Workspace.new({
            base = vim.fs.joinpath(deps.options.cache_dir, "jdtls"),
            lock = require("javaide.server.WorkspaceLock").WorkspaceLock.new({
                -- 6 is LOCK_EX + LOCK_NB. Windows has no flock: there two editors still share the folder
                flock = function(fd)
                    return ffi.os == "Windows" or ffi.C.flock(fd, 6) == 0
                end,
            }),
        }),
        jdks = deps.toolchain.jdks,
        lombok = deps.toolchain.lombok,
        providers = deps.toolchain.providers,
        readiness = readiness,
        messages = messages,
        capabilities = function()
            -- vim.lsp.start() does not add the capabilities which the completion plugin registers for all servers
            local found, blink = pcall(require, "blink.cmp")
            return found and blink.get_lsp_capabilities() or {}
        end,
        on_attach = deps.on_attach,
        format_profile = deps.format_profile,
        max_heap = deps.options.jdtls.max_heap,
    })

    local server = require("javaide.server.JdtServer").JdtServer.new({
        project_root = deps.project_root,
        config = config,
        preflight = deps.toolchain.preflight,
        jdtls = function()
            deps.before_start() -- also when it is the Spring server which starts it, from a configuration file
            return jdtls()
        end,
    })

    local classes = require("javaide.server.LibraryClass").LibraryClass.new({
        notify = deps.notify,
        jdtls = jdtls,
        clients = function()
            return vim.lsp.get_clients({ name = "jdtls" })
        end,
    })

    local editor = require("javaide.server.Editor").Editor.new({
        jdtls = jdtls,
        clients = function(bufnr)
            return vim.lsp.get_clients({ bufnr = bufnr, name = "jdtls" })
        end,
        notify = deps.notify,
    })

    return {
        server = server,
        config = config,
        readiness = readiness,
        messages = messages,
        classes = classes,
        editor = editor,
    }
end

return {
    build = build,
}
