--[[
Finds the project a Java file belongs to: the outermost folder with a build file, looking upward from the file's folder
and no further than a repository's own folder. A plain ".git" rule would take a whole folder of unrelated projects
which happens to be one repository.
]]

---@class ProjectRoot
---@field build_files string[] the names which make a folder part of a build
local ProjectRoot = {}

ProjectRoot.__index = ProjectRoot

---@param deps {build_files: string[]}
---@return ProjectRoot
function ProjectRoot.new(deps)
    return setmetatable({ build_files = deps.build_files }, ProjectRoot)
end

---@param folder string
---@return boolean
function ProjectRoot:has_build_file(folder)
    for _, name in ipairs(self.build_files) do
        if vim.uv.fs_stat(vim.fs.joinpath(folder, name)) then
            return true
        end
    end

    return false
end

---@param path string full path of a file
---@return string the project's folder, the file's own when there is no build file
function ProjectRoot:find(path)
    local own = vim.fs.dirname(path)
    local folders = { own }

    for parent in vim.fs.parents(own) do
        table.insert(folders, parent)
    end

    local root = own

    for _, folder in ipairs(folders) do
        if self:has_build_file(folder) then
            root = folder
        end

        if vim.uv.fs_stat(vim.fs.joinpath(folder, ".git")) then
            break
        end
    end

    return root
end

return {
    ProjectRoot = ProjectRoot,
}
