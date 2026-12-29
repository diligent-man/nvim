--[[
Connects the sub-modules of javaide.nvim: project/, toolchain/, server/, run/ and spring/. Each sets up its own classes
in its init.lua; only those files, this one and javaide/init.lua name classes and the plugins they use.
]]

---@class JavaSupport
---@field server JdtServer
---@field config ServerConfig
---@field readiness Readiness
---@field messages ServerMessages
---@field classes LibraryClass
---@field spring SpringBoot
---@field goals GoalRunner
---@field run_window RunWindow
---@field command RunCommand
---@field keymaps JavaKeymaps
---@field session DebugSession
---@field activation Activation

-- beside the plugin's "lua" folder
local own_format_profile = vim.fs.joinpath(
    vim.fs.dirname(vim.fs.dirname(vim.fs.dirname(debug.getinfo(1, "S").source:sub(2)))),
    "misc",
    "eclipse-format.xml"
)

---@param options table see Options.lua
---@return JavaSupport
local function build(options)
    local function notify(message, level)
        vim.notify("[java] " .. message, level or vim.log.levels.INFO)
    end

    local function warn(message)
        options.warn("[java] " .. message)
    end

    local spring = require("javaide.spring")
    local bundle = spring.bundle()
    local project = require("javaide.project").build({ notify = notify })
    local toolchain = require("javaide.toolchain").build({
        options = options,
        notify = notify,
        providers = options.spring.enabled and { bundle } or {},
    })

    local keymaps, activation -- they need what follows, which calls them only later
    local server = require("javaide.server").build({
        options = options,
        notify = notify,
        project_root = project.root,
        toolchain = toolchain,
        format_profile = options.jdtls.format_profile or own_format_profile,
        on_attach = function(client, bufnr)
            keymaps:attach(client, bufnr)
        end,
        before_start = function()
            activation:activate()
        end,
    })

    local run = require("javaide.run").build({
        options = options,
        notify = notify,
        warn = warn,
        readiness = server.readiness,
    })

    keymaps = require("javaide.JavaKeymaps").JavaKeymaps.new({
        keys = options.keys,
        goals = project.goals,
        project_root = project.root,
        editor = server.editor,
        runner = run.runner,
        run_window = run.window,
        session = run.session,
    })
    keymaps:global_keys()

    activation = require("javaide.Activation").Activation.new({
        debugger = run.debugger,
        load_jdtls = function()
            require("jdtls")
        end,
        classes = server.classes,
        server = server.server,
    })

    return {
        server = server.server,
        config = server.config,
        readiness = server.readiness,
        messages = server.messages,
        classes = server.classes,
        spring = spring.build({
            project_root = project.root,
            jdks = toolchain.jdks,
            server = server.server,
            bundle = bundle,
            notify = notify,
        }),
        goals = project.goals,
        run_window = run.window,
        command = run.command,
        keymaps = keymaps,
        session = run.session,
        activation = activation,
    }
end

return {
    build = build,
}
