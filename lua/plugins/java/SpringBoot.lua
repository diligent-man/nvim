--[[
Says where the Spring Boot language server runs, and with which Java. spring-boot.nvim starts it; this changes what it
does not do right here: it takes the repository for the project, and the shell's Java, which is too old for the server.
]]

---@class SpringBoot
---@field project_root ProjectRoot
---@field jdks JdkCatalog
---@field server JdtServer
---@field bundle SpringBundle
---@field bridge SpringBridge
---@field notify fun(message: string, level?: integer)
---@field boot {gate: fun(bufnr: integer, on_dir: fun()), has_dependency: fun(root: string): boolean,
---  setup: fun(opts: table), ready: fun(client: vim.lsp.Client)}
local SpringBoot = {}

SpringBoot.__index = SpringBoot

---@param deps table the fields above
---@return SpringBoot
function SpringBoot.new(deps)
    return setmetatable({
        project_root = deps.project_root,
        jdks = deps.jdks,
        server = deps.server,
        bundle = deps.bundle,
        bridge = deps.bridge,
        notify = deps.notify,
        boot = deps.boot,
    }, SpringBoot)
end

--- Without the package the plugin is not set up: it would warn by itself at every start
---@return void
function SpringBoot:setup()
    local missing = self.bundle:missing()

    if #missing > 0 then
        self:report(missing)
        return
    end

    self.boot.setup(self:opts())
    self.bridge:setup()
end

--- For a Java file jdtls says everything that is missing. A configuration file of a Spring project gets this one line:
--- nothing else of Java is wanted there, and nothing is to be downloaded for it
---@param missing string[] packages
---@return void
function SpringBoot:report(missing)
    local name = vim.api.nvim_buf_get_name(0)

    if not name:match("%.java$") and self.boot.has_dependency(self.project_root:find(name)) then
        self.notify("run :MasonInstall " .. table.concat(missing, " "), vim.log.levels.WARN)
    end
end

---@return table the options of spring-boot.nvim
function SpringBoot:opts()
    local latest = self.jdks:latest()

    return {
        java_cmd = latest and vim.fs.joinpath(latest.home, "bin", "java") or nil,
        -- no web server inside the language server: it would offer the project's details, without asking who is there,
        -- to every program of the machine
        jvm_args = { "-Dspring.main.web-application-type=none" },
        server = {
            root_dir = function(bufnr, on_dir)
                self:root_dir(bufnr, on_dir)
            end,
            handlers = self.bridge:handlers(),
            on_init = function(client)
                self.boot.ready(client)
                self.bridge:connect(client)
            end,
        },
    }
end

--- For a Spring Boot project only. A configuration file opened before any Java file starts jdtls for the project too:
--- the Spring server learns the classpath from it
---@param bufnr integer
---@param on_dir fun(root: string) not called where the server has nothing to do
---@return void
function SpringBoot:root_dir(bufnr, on_dir)
    -- the plugin's own gate: the server is there, and a yaml or properties file is one of Spring's
    self.boot.gate(bufnr, function()
        local root = self.project_root:find(vim.api.nvim_buf_get_name(bufnr))

        if not self.boot.has_dependency(root) then
            return
        end

        if vim.bo[bufnr].filetype ~= "java" then
            self.server:start(bufnr, { attach = false, root = root })
        end

        on_dir(root)
    end)
end

return {
    SpringBoot = SpringBoot,
}
