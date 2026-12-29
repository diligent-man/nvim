--[[
Controls a debug session: breakpoints, stepping, and attaching to a program which waits for a debugger.
]]

---@class DebugSession
---@field dap fun(): table
---@field panel fun(): table nvim-dap-view
---@field runner JavaRunner
---@field run_window RunWindow
---@field input fun(prompt: string): string
---@field notify fun(message: string, level?: integer)
---@field port integer where a program which is attached to listens
local DebugSession = {
    -- where "-agentlib:jdwp" listens by the usual settings, also of Spring Boot and of Maven's and Gradle's debug flags
    PORT = 5005,
}

DebugSession.__index = DebugSession

---@param deps table the fields above
---@return DebugSession
function DebugSession.new(deps)
    return setmetatable({
        dap = deps.dap,
        panel = deps.panel,
        runner = deps.runner,
        run_window = deps.run_window,
        input = deps.input,
        notify = deps.notify,
        port = deps.port or DebugSession.PORT,
    }, DebugSession)
end

--- Go on, or start a session. From a Java buffer that is the main class: nvim-dap would ask nvim-jdtls, which gives
--- up after 2 s, less than the first lookup of a server takes
---@return void
function DebugSession:continue()
    local dap = self.dap()
    local filetype = vim.bo.filetype

    if not dap.session() and filetype == "java" then
        self.runner:main(true)
    elseif dap.session() or dap.configurations[filetype] then
        dap.continue()
    else
        -- the program's terminal and the panel, from where nvim-dap would ask for a configuration of their own
        self.notify("start debugging from a Java file", vim.log.levels.WARN)
    end
end

---@return void
function DebugSession:attach()
    self.dap().run({
        type = "java",
        request = "attach",
        name = "Attach to :" .. self.port,
        hostName = "127.0.0.1",
        port = self.port,
        -- all five, or nvim-jdtls looks them up, which fails from a class without "main"
        mainClass = "",
        projectName = "",
        modulePaths = {},
        classPaths = {},
        javaExec = "",
    })
end

---@return void
function DebugSession:step_over()
    self.dap().step_over()
end

---@return void
function DebugSession:step_into()
    self.dap().step_into()
end

---@return void
function DebugSession:step_out()
    self.dap().step_out()
end

--- Also ends a program which was launched here: see RunWindow:kill. One which was attached to is left to nvim-dap
---@return void
function DebugSession:terminate()
    local dap = self.dap()
    self.run_window:kill(dap.session())
    dap.terminate()
end

---@return void
function DebugSession:toggle_breakpoint()
    self.dap().toggle_breakpoint()
end

---@return void
function DebugSession:conditional_breakpoint()
    local asked, condition = pcall(self.input, "Breakpoint condition: ") -- <C-c> at the prompt is an error

    if asked and condition ~= "" then
        self.dap().set_breakpoint(condition)
    end
end

---@return void
function DebugSession:toggle_panel()
    self.panel().toggle()
end

return {
    DebugSession = DebugSession,
}
