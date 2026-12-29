--[[
Spring Boot: its language server beside jdtls, and the jars it adds to jdtls.
]]

--- Apart from the rest: jdtls, which the rest needs, takes these jars
---@return SpringBundle
local function bundle()
    return require("javaide.spring.SpringBundle").SpringBundle.new({
        extensions = function()
            return require("spring_boot").java_extensions()
        end,
    })
end

---@param deps {project_root: ProjectRoot, jdks: JdkCatalog, server: JdtServer, bundle: SpringBundle, notify: fun(message: string, level?: integer)}
---@return SpringBoot
local function build(deps)
    return require("javaide.spring.SpringBoot").SpringBoot.new({
        project_root = deps.project_root,
        jdks = deps.jdks,
        server = deps.server,
        bundle = deps.bundle,
        notify = deps.notify,
        bridge = require("javaide.spring.SpringBridge").SpringBridge.new({
            clients = function(name)
                return vim.lsp.get_clients({ name = name })
            end,
            client = vim.lsp.get_client_by_id,
            push_settings = function(client)
                require("spring_boot.settings").push(client)
            end,
        }),
        boot = {
            gate = function(bufnr, on_dir)
                require("spring_boot.launch").root_dir(bufnr, on_dir)
            end,
            has_dependency = function(root)
                return require("spring_boot.util").has_spring_boot_dependency(root)
            end,
            setup = function(opts)
                require("spring_boot").setup(opts)
            end,
            ready = function(client)
                require("spring_boot.util").boot_ls_init(client)
            end,
        },
    })
end

return {
    bundle = bundle,
    build = build,
}
