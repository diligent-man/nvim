--[[
Says what jdtls reports: its progress, and why it stopped.
]]

---@class ServerMessages
---@field notify fun(message: string, level?: integer)
local ServerMessages = {
    -- the exit status of Java after the editor stopped it
    STOPPED = 143,
}

ServerMessages.__index = ServerMessages

---@param deps {notify: fun(message: string, level?: integer)}
---@return ServerMessages
function ServerMessages.new(deps)
    return setmetatable({ notify = deps.notify }, ServerMessages)
end

--- The server's progress, as text on one line. nvim-jdtls and nvim-lspconfig show it with 'echo "<message>"', which
--- evaluates what a quote in the message is followed by
---@param result {message: string}
---@return void
function ServerMessages:status(result)
    local message = result.message:gsub("%s+", " ")
    vim.api.nvim_echo({ { message:sub(1, vim.v.echospace), "ModeMsg" } }, false, {})
end

--- Neovim reports an exit too; this adds what it most likely was and where to look
---@param code integer
---@param log string
---@return void
function ServerMessages:stopped(code, log)
    if code == 0 or code == self.STOPPED then
        return
    end

    vim.schedule(function()
        self.notify(
            string.format("jdtls stopped (exit %d). Is this project open in another Neovim? Log: %s", code, log),
            vim.log.levels.ERROR
        )
    end)
end

return {
    ServerMessages = ServerMessages,
}
