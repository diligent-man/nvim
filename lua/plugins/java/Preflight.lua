--[[
Reports what Java support is missing, each thing once, with what to do about it. Only without the jdtls command the
server can't start; without the rest it runs with less.
]]

---@class Preflight
---@field has_command fun(name: string): boolean
---@field jdks JdkCatalog
---@field lombok Lombok
---@field providers table[] each with missing(), see MasonBundle.lua
---@field notify fun(message: string, level?: integer)
---@field said table<string, boolean>
local Preflight = {}

Preflight.__index = Preflight

---@param deps table the fields above but "said"
---@return Preflight
function Preflight.new(deps)
    return setmetatable({
        has_command = deps.has_command,
        jdks = deps.jdks,
        lombok = deps.lombok,
        providers = deps.providers,
        notify = deps.notify,
        said = {},
    }, Preflight)
end

---@param key string what is missing
---@param message string
---@return boolean whether this is the first time
function Preflight:say(key, message)
    if self.said[key] then
        return false
    end

    self.said[key] = true
    self.notify(message, vim.log.levels.WARN)

    return true
end

---@return void
function Preflight:check_lombok()
    if self.lombok:jar() then
        return
    end

    if not self:say("lombok", "no Lombok jar found: downloading it. Restart Neovim when it is done") then
        return
    end

    self.lombok:download(function(ok, message)
        if ok then
            self.notify("Lombok downloaded. Restart Neovim to use it")
        else
            self.notify("Lombok was not downloaded: " .. message, vim.log.levels.ERROR)
        end
    end)
end

---@return boolean whether the server can be started
function Preflight:check()
    local has_server = self.has_command("jdtls")

    if not has_server then
        self:say("jdtls", "jdtls is not installed: run scripts/install_jdtls.sh, then restart Neovim")
    end

    for _, provider in ipairs(self.providers) do
        for _, package in ipairs(provider:missing()) do
            self:say(package, string.format("%s is missing: run :MasonInstall %s, then restart Neovim", package, package))
        end
    end

    self:check_lombok()

    if #self.jdks:list() == 0 then
        self:say("jdk", "no JDK found in " .. self.jdks.jvm_dir .. ": install one, e.g. openjdk-25-jdk")
    end

    return has_server
end

return {
    Preflight = Preflight,
}
