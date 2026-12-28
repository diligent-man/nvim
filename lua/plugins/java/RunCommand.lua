--[[
Shows the command a program is started with as the first line of its output, as in IntelliJ. java-debug hands the command
to nvim-dap to run in a terminal; a shell prints it there first.
]]

---@class RunCommand
local RunCommand = {
    SHELL = "/bin/sh",
    -- "$1" is the line to show and the rest is the command: none of it is part of the script. "exec" keeps the process,
    -- so the debugger and Stop get the program's own
    SCRIPT = [[printf '\033[90m%s\033[0m\n' "$1"; shift; exec "$@"]],
}

RunCommand.__index = RunCommand

---@return RunCommand
function RunCommand.new()
    return setmetatable({}, RunCommand)
end

---@param args string[] of a command
---@return string the command as a shell takes it. A control character of an argument is shown as "?": the terminal
--- would read it
function RunCommand:line(args)
    local words = vim.tbl_map(function(arg)
        local shown = arg:gsub("%c", "?")

        if shown:match("^[%w_%-%./:=,@+]+$") then
            return shown
        end

        return "'" .. shown:gsub("'", [['\'']]) .. "'"
    end, args)

    return table.concat(words, " ")
end

---@param args string[] of a command
---@return string[] the command which prints its line and then is it
function RunCommand:announced(args)
    return vim.list_extend({ self.SHELL, "-c", self.SCRIPT, "sh", self:line(args) }, args)
end

--- To be called before the launch is sent: the adapter asks for the terminal only after it
---@param session table of nvim-dap
---@return void
function RunCommand:watch(session)
    if vim.fn.executable(self.SHELL) == 0 then
        return
    end

    local handlers = session.handlers.reverse_requests -- this session's own
    local run_in_terminal = handlers.runInTerminal

    handlers.runInTerminal = function(lsession, request)
        request.arguments.args = self:announced(request.arguments.args)
        run_in_terminal(lsession, request)
    end
end

return {
    RunCommand = RunCommand,
}
