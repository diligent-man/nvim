--[[
What the debugger needs for Java, set up once: the debug panel, and the hooks which put a program's command and output
into the Run window.
]]

---@class DebuggerSetup
---@field dap fun(): table
---@field panel fun(): table nvim-dap-view
---@field command RunCommand
---@field run_window RunWindow
---@field done boolean
local DebuggerSetup = {}

DebuggerSetup.__index = DebuggerSetup

---@param deps table the fields above but "done"
---@return DebuggerSetup
function DebuggerSetup.new(deps)
    return setmetatable({
        dap = deps.dap,
        panel = deps.panel,
        command = deps.command,
        run_window = deps.run_window,
        done = false,
    }, DebuggerSetup)
end

---@return void
function DebuggerSetup:setup()
    if self.done then
        return
    end

    self.done = true
    -- The panel opens only when asked for. The output of a Java program is in the Run window, not in it
    self.panel().setup({
        auto_toggle = "open_term",
        windows = { terminal = { hide = { "java" } } },
    })

    local listeners = self.dap().listeners

    listeners.before.initialize["java-command"] = function(session)
        if session.config.type == "java" then
            self.command:watch(session)
        end
    end

    listeners.after.launch["java-output"] = function(session, failed)
        -- a launch which failed has no program; an attached one has no terminal
        if not failed and session.config.type == "java" and session.term_buf then
            self.run_window:show(session)
        end
    end
end

return {
    DebuggerSetup = DebuggerSetup,
}
