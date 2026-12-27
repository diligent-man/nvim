--[[
Installs the clipboard program which the chat needs to paste images, when it is missing:
wl-clipboard under Wayland, xclip under X11 (Linux only).

These are system packages, so the distribution's package manager runs through pkexec, which
asks for the password in a desktop dialog. A notification reports the result; a failed or
cancelled install is tried again at the next start.
]]

-- The first of these which is there installs the package
local MANAGERS = {
    { "apt-get", "install", "-y" },
    { "dnf", "install", "-y" },
    { "pacman", "-S", "--noconfirm", "--needed" },
    { "zypper", "--non-interactive", "install" },
}

---@class ClipboardInstaller
local ClipboardInstaller = {}

ClipboardInstaller.__index = ClipboardInstaller

---@return ClipboardInstaller
function ClipboardInstaller.new()
    return setmetatable({}, ClipboardInstaller)
end

---@return string|nil cmd the program the session needs
---@return string|nil package its package; nil where there is nothing to install
function ClipboardInstaller:wanted()
    -- Windows, macOS and WSL come with a way to read the clipboard
    if vim.fn.has("linux") == 0 or vim.fn.has("wsl") == 1 then
        return
    end

    if (vim.env.WAYLAND_DISPLAY or "") ~= "" then
        return "wl-paste", "wl-clipboard"
    end

    if (vim.env.DISPLAY or "") ~= "" then
        return "xclip", "xclip"
    end
end

---@param package string
---@return string[]|nil the install command, nil without a known package manager
function ClipboardInstaller:command(package)
    for _, manager in ipairs(MANAGERS) do
        local path = vim.fn.exepath(manager[1])

        if path ~= "" then
            local command = vim.list_extend({ path }, manager, 2)
            table.insert(command, package)
            return command
        end
    end
end

---@param package string
---@param msg string
---@param level? integer one of vim.log.levels
---@return void
function ClipboardInstaller:notify(package, msg, level)
    vim.notify(string.format("[%s] %s", package, msg), level)
end

--- Reports the end of the install. Exit code 0 is not enough: the program must be there
---@param cmd string
---@param package string
---@param command string[]
---@param result vim.SystemCompleted
---@return void
function ClipboardInstaller:report(cmd, package, command, result)
    if result.code == 0 and vim.fn.executable(cmd) == 1 then
        self:notify(package, "installed.")
        return
    end

    local lines = vim.split(vim.trim((result.stderr or "") .. (result.stdout or "")), "\n")
    self:notify(
        package,
        string.format(
            "install failed (exit %d):\n%s\nRetry: sudo %s",
            result.code,
            table.concat(lines, "\n", math.max(1, #lines - 5)),
            table.concat(command, " ")
        ),
        vim.log.levels.ERROR
    )
end

--- Starts the install if the program is missing
---@return boolean true when an install was started
function ClipboardInstaller:install()
    -- Headless runs (scripts, tests) install nothing
    if #vim.api.nvim_list_uis() == 0 then
        return false
    end

    local cmd, package = self:wanted()

    if not (cmd and package) or vim.fn.executable(cmd) == 1 then
        return false
    end

    local command = self:command(package)
    local pkexec = vim.fn.exepath("pkexec")

    if not command or pkexec == "" then
        self:notify(
            package,
            "not installed. Install it with your package manager to paste images.",
            vim.log.levels.WARN
        )
        return false
    end

    self:notify(package, "not installed, installing it; a dialog asks for your password...")

    -- It raises when the program can't be started at all
    local elevated = vim.list_extend({ pkexec }, command)
    local started, reason = pcall(vim.system, elevated, { text = true }, function(result)
        vim.schedule(function()
            self:report(cmd, package, command, result)
        end)
    end)

    if not started then
        self:report(cmd, package, command, { code = -1, signal = 0, stderr = tostring(reason) })
    end

    return started
end

return {
    ClipboardInstaller = ClipboardInstaller,
}
