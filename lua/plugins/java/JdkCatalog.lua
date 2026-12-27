--[[
The JDKs installed on this machine, one per Java version. jdtls is told about them, so that a project is checked
against the Java library of the version it targets.

A JDK is a real folder with a javac: a distribution also keeps symlinks to them and folders with a part of one.
]]

---@class Jdk
---@field major integer 8, 17, ...
---@field home string

---@class JdkCatalog
---@field jvm_dir string the folder which holds the JDKs
local JdkCatalog = {}

JdkCatalog.__index = JdkCatalog

---@param deps {jvm_dir: string}
---@return JdkCatalog
function JdkCatalog.new(deps)
    return setmetatable({ jvm_dir = deps.jvm_dir }, JdkCatalog)
end

--- "17.0.21" and "25" say their version first, "1.8.0_392" says it second
---@param text string
---@return integer|nil
function JdkCatalog:major_of(text)
    return tonumber(text:match("^1%.(%d+)") or text:match("^(%d+)"))
end

--- From the JDK's "release" file, else (Java 8 packages have none with a version) from the folder's name, such as
--- "java-8-openjdk-amd64" or "jdk1.8.0_202"
---@param home string
---@return integer|nil
function JdkCatalog:version(home)
    local release = vim.fs.joinpath(home, "release")
    local stat = vim.uv.fs_stat(release)

    if stat and stat.type == "file" then
        local file = io.open(release, "rb")

        if file then
            local text = file:read(65536) or ""
            file:close()
            local version = text:match('JAVA_VERSION="([^"]*)"')

            if version then
                return self:major_of(version)
            end
        end
    end

    local from_name = vim.fs.basename(home):match("^%a+%-?(%d[%d%.]*)")

    return from_name and self:major_of(from_name)
end

---@return Jdk[] sorted by version
function JdkCatalog:list()
    local names = {}

    for name, kind in vim.fs.dir(self.jvm_dir, { plain = true }) do
        if kind == "directory" then
            table.insert(names, name)
        end
    end

    table.sort(names)

    local by_major = {}

    for _, name in ipairs(names) do
        local home = vim.fs.joinpath(self.jvm_dir, name)
        local major = vim.fn.executable(vim.fs.joinpath(home, "bin", "javac")) == 1 and self:version(home)

        if major and not by_major[major] then
            by_major[major] = { major = major, home = home }
        end
    end

    local jdks = vim.tbl_values(by_major)
    table.sort(jdks, function(a, b)
        return a.major < b.major
    end)

    return jdks
end

---@return Jdk|nil the newest one
function JdkCatalog:latest()
    local jdks = self:list()

    return jdks[#jdks]
end

---@return {name: string, path: string, default?: boolean}[] the list as jdtls takes it, the newest as the default
function JdkCatalog:runtimes()
    local jdks = self:list()

    return vim.iter(ipairs(jdks))
        :map(function(index, jdk)
            return {
                name = jdk.major == 8 and "JavaSE-1.8" or "JavaSE-" .. jdk.major,
                path = jdk.home,
                default = index == #jdks or nil,
            }
        end)
        :totable()
end

return {
    JdkCatalog = JdkCatalog,
}
