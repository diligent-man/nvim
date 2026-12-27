--[[
Installs the chat agent (claude-agent-acp) when its command is missing, e.g. at the
first start on a new machine.

It runs in the background with pnpm, or with npm if there is no working pnpm, and puts
the command into the user's own folder (no root needed, and it stays there after a switch
of the Node version). A notification reports the result; a failed install is tried again
at the next start.
]]
---@type function
local ensure_local_bin_on_path = require("utils.path").ensure_local_bin_on_path

---@class AcpInstaller
---@field cmd string the command the plugin starts
---@field package string
---@field version string
---@field bin_dir string where the command goes
local AcpInstaller = {
    cmd = "claude-agent-acp",
    package = "@agentclientprotocol/claude-agent-acp",
    version = "0.120.1",
    bin_dir = require("utils.constant").LOCAL_BIN,
}

AcpInstaller.__index = AcpInstaller

---@param opts? {cmd?: string, package?: string, version?: string, bin_dir?: string}
---@return AcpInstaller
function AcpInstaller.new(opts)
    return setmetatable(vim.tbl_extend("force", {}, opts or {}), AcpInstaller)
end

--- The full path of a package manager which runs, "" otherwise. A version manager leaves a shim
--- behind which fails when the current Node version does not have the program
---@param name string
---@return string
function AcpInstaller:working(name)
    -- The full path: on Windows these are .cmd files, which a spawn of the bare name does not find
    local path = vim.fn.exepath(name)

    if path == "" then
        return ""
    end

    local ran, result = pcall(function()
        return vim.system({ path, "--version" }, { cwd = vim.fn.expand("~"), timeout = 10000 }):wait()
    end)

    return ran and result.code == 0 and path or ""
end

---@return string[]|nil the install command, nil without a working pnpm or npm
function AcpInstaller:command()
    local spec = self.package .. "@" .. self.version
    local pnpm = self:working("pnpm")

    if pnpm ~= "" then
        return { pnpm, "--config.global-bin-dir=" .. self.bin_dir, "add", "-g", spec }
    end

    local npm = self:working("npm")

    if npm ~= "" then
        -- npm's own global folder may belong to root, or to one Node version of asdf. Under a
        -- prefix it puts commands into <prefix>/bin, on Windows into the prefix itself
        local prefix = vim.fn.has("win32") == 1 and self.bin_dir or vim.fs.dirname(self.bin_dir)
        return { npm, "install", "-g", "--prefix", prefix, spec }
    end
end

---@param msg string
---@param level? integer one of vim.log.levels
---@return void
function AcpInstaller:notify(msg, level)
    vim.notify(string.format("[%s] %s", self.cmd, msg), level)
end

--- Reports the end of the install. Exit code 0 is not enough: the command must be there
---@param command string[]
---@param result vim.SystemCompleted
---@return void
function AcpInstaller:report(command, result)
    local output = vim.trim((result.stderr or "") .. (result.stdout or ""))

    if result.code == 0 then
        if vim.fn.executable(self.cmd) == 1 then
            self:notify(self.version .. " installed.")
            return
        end

        output = string.format("%s ran, but there is no '%s' command on PATH", command[1], self.cmd)
    end

    local lines = vim.split(output, "\n")
    self:notify(
        string.format(
            "install failed (exit %d):\n%s\nRetry: %s",
            result.code,
            table.concat(lines, "\n", math.max(1, #lines - 5)),
            table.concat(command, " ")
        ),
        vim.log.levels.ERROR
    )
end

--- Starts the install if the command is missing
---@return boolean true when an install was started
function AcpInstaller:install()
    ensure_local_bin_on_path()

    -- Headless runs (scripts, tests) install nothing
    if #vim.api.nvim_list_uis() == 0 or vim.fn.executable(self.cmd) == 1 then
        return false
    end

    local command = self:command()

    if not command then
        self:notify(
            "not installed, and there is no working pnpm or npm. Install Node.js 22 or newer.",
            vim.log.levels.ERROR
        )
        return false
    end

    vim.fn.mkdir(self.bin_dir, "p")
    self:notify(string.format("not installed, installing %s in the background...", self.version))

    -- It raises when the program can't be started at all, e.g. a script whose interpreter is gone
    local started, reason = pcall(vim.system, command, { text = true, cwd = vim.fn.expand("~") }, function(result)
        vim.schedule(function()
            self:report(command, result)
        end)
    end)

    if not started then
        self:report(command, { code = -1, signal = 0, stderr = tostring(reason) })
    end

    return started
end

return {
    AcpInstaller = AcpInstaller,
}
