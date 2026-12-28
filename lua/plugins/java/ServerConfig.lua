--[[
The LSP client config of jdtls for one project: how the server is started and what it is told.
]]

---@class ServerConfig
---@field workspace Workspace
---@field jdks JdkCatalog
---@field lombok Lombok
---@field providers table[] each with jars(), see MasonBundle.lua
---@field readiness Readiness
---@field messages ServerMessages
---@field capabilities fun(): table what the completion plugin adds to the client's capabilities
---@field on_attach fun(client: vim.lsp.Client, bufnr: integer)
---@field format_profile string an Eclipse formatter profile named "nvim"
local ServerConfig = {
    -- the heap: enough for a build with hundreds of modules, well below what Java would take by itself
    MAX_HEAP = "4G",
}

ServerConfig.__index = ServerConfig

---@param deps table the fields above
---@return ServerConfig
function ServerConfig.new(deps)
    return setmetatable({
        workspace = deps.workspace,
        jdks = deps.jdks,
        lombok = deps.lombok,
        providers = deps.providers,
        readiness = deps.readiness,
        messages = deps.messages,
        capabilities = deps.capabilities,
        on_attach = deps.on_attach,
        format_profile = deps.format_profile,
    }, ServerConfig)
end

---@param data string the project's workspace
---@return string[]
function ServerConfig:command(data)
    local cmd = { "jdtls" }
    local jar = self.lombok:jar()

    if jar then
        table.insert(cmd, "--jvm-arg=-javaagent:" .. jar)
    end

    return vim.list_extend(cmd, {
        "--jvm-arg=-Xmx" .. self.MAX_HEAP,
        -- no .project, .classpath and .settings in the user's folders
        "--jvm-arg=-Djava.import.generatesMetadataFilesAtProjectRoot=false",
        "-configuration",
        vim.fs.joinpath(data, "config"),
        "-data",
        vim.fs.joinpath(data, "data"),
    })
end

---@return string[]
function ServerConfig:bundles()
    local jars = {}

    for _, provider in ipairs(self.providers) do
        vim.list_extend(jars, provider:jars())
    end

    return jars
end

---@return table
function ServerConfig:settings()
    return {
        java = {
            configuration = { runtimes = self.jdks:runtimes() },
            format = { settings = { url = self.format_profile, profile = "nvim" } },
            -- types of the JDK's insides, and the other "List": organize imports would ask which one is meant
            completion = {
                filteredTypes = {
                    "java.awt.List",
                    "com.sun.tools.javac.*",
                    "com.sun.org.*",
                    "jdk.internal.*",
                    "sun.*",
                },
            },
        },
    }
end

---@param root string the project's folder
---@return vim.lsp.ClientConfig
function ServerConfig:build(root)
    local data = self.workspace:dir(root)
    local settings = self:settings()

    return {
        name = "jdtls",
        cmd = self:command(data),
        root_dir = root,
        settings = settings,
        init_options = { bundles = self:bundles(), settings = settings },
        capabilities = self.capabilities(),
        handlers = {
            ["language/status"] = function(_, result)
                self.messages:status(result)
            end,
        },
        on_init = function(client)
            self.readiness:watch(client)
        end,
        on_attach = self.on_attach,
        on_exit = function(code)
            self.messages:stopped(code, vim.fs.joinpath(data, "data", ".metadata", ".log"))
        end,
    }
end

return {
    ServerConfig = ServerConfig,
}
