--[[
Running and debugging: the main class and tests of a buffer, the debug session, and the Run window their programs write
into.
]]

---@class javaide.RunDeps
---@field options table see Options.lua
---@field notify fun(message: string, level?: integer)
---@field warn fun(message: string) for what the user asked and can't be done
---@field readiness Readiness

---@param deps javaide.RunDeps
---@return {runner: JavaRunner, window: RunWindow, command: RunCommand, debugger: DebuggerSetup, session: DebugSession}
local function build(deps)
    local debugger

    local function dap()
        debugger:setup()
        return require("dap")
    end

    local function panel()
        debugger:setup()
        return require("dap-view")
    end

    local runner = require("javaide.run.JavaRunner").JavaRunner.new({
        jdtls_dap = function()
            return require("jdtls.dap")
        end,
        dap = dap,
        pick = function()
            return require("dap.ui")
        end,
        readiness = deps.readiness,
        client = function()
            return vim.lsp.get_clients({ bufnr = 0, name = "jdtls" })[1]
        end,
        notify = deps.notify,
        warn = deps.warn,
    })

    local window = require("javaide.run.RunWindow").RunWindow.new({
        runner = runner,
        dap = dap,
        handler = "v:lua.require'javaide'.click_run_window",
        warn = deps.warn,
        height = deps.options.run_window.height,
    })

    local command = require("javaide.run.RunCommand").RunCommand.new()

    debugger = require("javaide.run.DebuggerSetup").DebuggerSetup.new({
        dap = function()
            return require("dap")
        end,
        panel = function()
            return require("dap-view")
        end,
        command = command,
        run_window = window,
    })

    local session = require("javaide.run.DebugSession").DebugSession.new({
        dap = dap,
        panel = panel,
        runner = runner,
        run_window = window,
        input = vim.fn.input,
        notify = deps.notify,
        port = deps.options.debug.attach_port,
    })

    return { runner = runner, window = window, command = command, debugger = debugger, session = session }
end

return {
    build = build,
}
