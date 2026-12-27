--[[
  Installs servers that Mason cannot (install_method = "manual" in servers.lua).

  A manual server names its command and install script:
      install_method = "manual",
      manual = {cmd = "jdtls", script = "scripts/install_jdtls.sh"},   -- script: relative to the nvim config

  At startup, if the command is not found, the script runs in the background with the server's
  version as its argument. Neovim is not blocked; a notification reports the result.
  The scripts are bash scripts for Linux: on Windows a warning asks to install the server by hand.
]]

---@type StdPath
local std_path = require("utils.StdPath").StdPath.new()

---@type function
local ensure_local_bin_on_path = require("utils.path").ensure_local_bin_on_path

---@param server string
---@param cfg table
---@return void
local function ensure_installed(server, cfg)
    local manual = cfg.manual
    if not (manual and manual.cmd and manual.script) then
        return
    end

    ensure_local_bin_on_path()
    if vim.fn.executable(manual.cmd) == 1 then
        return
    end

    if vim.fn.has("win32") == 1 then
        vim.notify(
            string.format("[%s] not installed. Put the '%s' command on PATH to use it.", server, manual.cmd),
            vim.log.levels.WARN
        )
        return
    end

    local script = vim.fs.joinpath(std_path.config, manual.script)
    if vim.fn.filereadable(script) == 0 then
        vim.notify(string.format("[%s] install script not found: %s", server, script), vim.log.levels.ERROR)
        return
    end

    vim.notify(string.format("[%s] not installed, installing %s in the background...", server, cfg.version))

    vim.system({ "bash", script, cfg.version }, { text = true }, function(result)
        vim.schedule(function()
            if result.code == 0 then
                vim.notify(
                    string.format(
                        "[%s] %s installed. Reopen open buffers of that language (:e) to start the server.",
                        server,
                        cfg.version
                    )
                )
            else
                local output = vim.trim((result.stderr or "") .. (result.stdout or ""))
                local lines = vim.split(output, "\n")
                vim.notify(
                    string.format(
                        "[%s] install failed (exit %d):\n%s\nRetry: bash %s %s",
                        server,
                        result.code,
                        table.concat(lines, "\n", math.max(1, #lines - 5)),
                        script,
                        cfg.version
                    ),
                    vim.log.levels.ERROR
                )
            end
        end)
    end)
end

return {
    ensure_installed = ensure_installed,
}
