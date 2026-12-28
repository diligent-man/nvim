--[[
The jars one Mason package adds to jdtls (debugging, tests).

A BundleProvider is anything with these three methods:
  jars()     -> string[]  the jars jdtls should load
  missing()  -> string[]  what has to be installed for them, as "package@version"; empty when all is there
  commands() -> string[]  the commands the jars add to jdtls
]]

---@class MasonBundle
---@field share string Mason's "share" folder
---@field package string
---@field version string
---@field pattern string a Lua pattern the file names of the wanted jars match
---@field exclude string[] file names which jdtls must not load
---@field provides string[] the command ids in the jars' "plugin.xml"
local MasonBundle = {}

MasonBundle.__index = MasonBundle

---@param deps {share: string, package: string, version: string, pattern: string, exclude?: string[], commands?: string[]}
---@return MasonBundle
function MasonBundle.new(deps)
    return setmetatable({
        share = deps.share,
        package = deps.package,
        version = deps.version,
        pattern = deps.pattern,
        exclude = deps.exclude or {},
        provides = deps.commands or {},
    }, MasonBundle)
end

---@return string
function MasonBundle:folder()
    return vim.fs.joinpath(self.share, self.package)
end

---@return string[]
function MasonBundle:jars()
    local folder = self:folder()
    local names = {}

    for name in vim.fs.dir(folder, { plain = true }) do
        if name:find(self.pattern) and not vim.tbl_contains(self.exclude, name) then
            table.insert(names, name)
        end
    end

    table.sort(names)

    local jars, taken = {}, {}

    for _, name in ipairs(names) do
        local path = vim.fs.joinpath(folder, name)
        -- Mason also links a jar under a name without its version: jdtls can't load one bundle twice
        local real = vim.uv.fs_realpath(path)

        if real and not taken[real] then
            taken[real] = true
            table.insert(jars, path)
        end
    end

    return jars
end

--- Also a package whose folder has none of its jars: an uninstall or a broken install leaves such a folder
---@return string[]
function MasonBundle:missing()
    if #self:jars() > 0 then
        return {}
    end

    return { self.package .. "@" .. self.version }
end

---@return string[] none while the package is not there
function MasonBundle:commands()
    return #self:jars() > 0 and self.provides or {}
end

return {
    MasonBundle = MasonBundle,
}
