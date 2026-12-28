--[[
The jars the Spring Boot tools add to jdtls, which give their language server the classpath and the Java types. A
BundleProvider like MasonBundle; which of the package's jars are meant, spring-boot.nvim knows.
]]

---@class SpringBundle
---@field extensions fun(): string[] spring-boot.nvim's list of the jars
local SpringBundle = {
    PACKAGE = "vscode-spring-boot-tools@2.2.0",
}

SpringBundle.__index = SpringBundle

---@param deps {extensions: fun(): string[]}
---@return SpringBundle
function SpringBundle.new(deps)
    return setmetatable({ extensions = deps.extensions }, SpringBundle)
end

---@return string[] none without the plugin or the package
function SpringBundle:jars()
    local found, jars = pcall(self.extensions)

    return found and jars or {}
end

---@return string[]
function SpringBundle:missing()
    return #self:jars() > 0 and {} or { self.PACKAGE }
end

--- spring-boot.nvim sends their commands without looking them up in the server's list
---@return string[]
function SpringBundle:commands()
    return {}
end

return {
    SpringBundle = SpringBundle,
}
