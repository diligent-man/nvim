--[[
Finds the project a Java file belongs to, looking upward from the file's folder and no further than a repository's own
folder (a whole folder of unrelated projects may be one repository):

- under a Maven build, the build which takes the nearest module in, as the module lists say (MavenModules.lua)
- under a Gradle build, the outermost folder with a build file
- without a build file, the folder of an IDE's project files, else the file's own
]]

---@class ProjectRoot
---@field build_files string[] the names which make a folder part of a build
---@field modules MavenModules
local ProjectRoot = {
    -- what an IDE keeps at the top of a source tree which has no build file
    IDE_FILES = { ".classpath", ".project" },
}

ProjectRoot.__index = ProjectRoot

---@param deps {build_files: string[], modules: MavenModules}
---@return ProjectRoot
function ProjectRoot.new(deps)
    return setmetatable({ build_files = deps.build_files, modules = deps.modules }, ProjectRoot)
end

---@param folder string
---@param names string[]
---@return boolean
function ProjectRoot:holds(folder, names)
    for _, name in ipairs(names) do
        if vim.uv.fs_stat(vim.fs.joinpath(folder, name)) then
            return true
        end
    end

    return false
end

---@param folders string[]
---@param names string[]
---@return string|nil the first of the folders which holds one of the names
function ProjectRoot:first_with(folders, names)
    for _, folder in ipairs(folders) do
        if self:holds(folder, names) then
            return folder
        end
    end
end

---@param folder string
---@return string[] the folder and those above it, up to the one which is a repository
function ProjectRoot:folders(folder)
    local folders = { folder }

    if not self:holds(folder, { ".git" }) then
        for parent in vim.fs.parents(folder) do
            table.insert(folders, parent)

            if self:holds(parent, { ".git" }) then
                break
            end
        end
    end

    return folders
end

---@param path string full path of a file
---@return string the project's folder
function ProjectRoot:find(path)
    local own = vim.fs.dirname(path)
    local folders = self:folders(own)
    local nearest = self:first_with(folders, self.build_files)

    if not nearest then
        return self:first_with(folders, self.IDE_FILES) or own
    end

    if self.modules:has_pom(nearest) then
        return self.modules:aggregator(nearest, folders)
    end

    -- From the outside: a Gradle build is the outermost folder with one of its files. A pom.xml above it is not one
    local gradle_files = vim.tbl_filter(function(name)
        return name ~= "pom.xml"
    end, self.build_files)

    return self:first_with(vim.iter(folders):rev():totable(), gradle_files) or nearest
end

return {
    ProjectRoot = ProjectRoot,
}
