-- A path in a tool call of the agent is data: it names a file. The plugin hands it to bufadd() and loads that buffer,
-- and a name like "term://.//1:cmd" is not loaded from a file but run as a command (review: SES-7).
local M = {}

-- Without the "//" (or "\\") behind a ":" no form of the name can reach a "scheme://" handler: not the path itself and
-- not the shorter one the plugin makes of it below the current folder, where "./term://x" or "<cwd>/term://x" would be
-- "term://x" again. Repeated slashes name the same file.
-- Neovim also leaves a "scheme:/x" name relative, like a URL: "./" makes it an ordinary one (not "C:/", a drive).
---@param path string
---@return string
function M.as_file_name(path)
    path = path:gsub("(:[/\\])[/\\]+", "%1")
    return path:find("^%a[%w+.-]+:[/\\]") and "./" .. path or path
end

-- Every tool call, its updates and permission requests get their path through this one function
function M.install()
    local client = require("agentic.acp.acp_client")
    local build = client.__build_tool_call_message

    client.__build_tool_call_message = function(self, update)
        local message = build(self, update)

        if type(message.file_path) == "string" then
            message.file_path = M.as_file_name(message.file_path)
        end

        return message
    end
end

return M
