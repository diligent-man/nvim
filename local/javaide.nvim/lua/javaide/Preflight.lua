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
---@field install_hint string what to do when there is no "jdtls" command
---@field said table<string, boolean>
local Preflight = {
    -- what is left of an 80 column terminal's command line behind "[java] "
    LINE = 61,
}

Preflight.__index = Preflight

---@param deps table the fields above but "said"; "install_hint" is optional
---@return Preflight
function Preflight.new(deps)
    return setmetatable({
        has_command = deps.has_command,
        jdks = deps.jdks,
        lombok = deps.lombok,
        providers = deps.providers,
        notify = deps.notify,
        install_hint = deps.install_hint or "install it",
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

--- One message for all packages, short enough for one line: a second line, or a second message, waits for a key
---@return void
function Preflight:check_packages()
    local missing = {}

    for _, provider in ipairs(self.providers) do
        vim.list_extend(missing, provider:missing())
    end

    if #missing > 0 then
        local packages = table.concat(missing, " ")
        local line = "run :MasonInstall " .. packages

        if #line > self.LINE then
            line = #missing .. ' Mason packages missing: see "Java" in the README'
        end

        self:say(packages, line)
    end
end

---@return boolean whether the server can be started
function Preflight:check()
    local has_server = self.has_command("jdtls")

    if not has_server then
        self:say("jdtls", "jdtls is not installed: " .. self.install_hint .. ", then restart Neovim")
    end

    self:check_packages()

    self:check_lombok()

    if #self.jdks:list() == 0 then
        self:say("jdk", "no JDK found in " .. self.jdks.jvm_dir .. ": install one, e.g. openjdk-25-jdk")
    end

    return has_server
end

return {
    Preflight = Preflight,
}
