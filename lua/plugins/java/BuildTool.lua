--[[
What one build tool looks like in a project: the files which show it is used, and how it is started. Maven and Gradle
are two of these with different names.
]]

---@class BuildTool
---@field name string
---@field build_files string[] any of them in a folder means the tool builds it
---@field wrapper string the script a project brings to run its own version of the tool
---@field executable string the tool on PATH, for a project without the script
local BuildTool = {}

BuildTool.__index = BuildTool

---@param deps {name: string, build_files: string[], wrapper: string, executable: string}
---@return BuildTool
function BuildTool.new(deps)
    return setmetatable({
        name = deps.name,
        build_files = deps.build_files,
        wrapper = deps.wrapper,
        executable = deps.executable,
    }, BuildTool)
end

---@param root string
---@return boolean
function BuildTool:matches(root)
    for _, name in ipairs(self.build_files) do
        if vim.uv.fs_stat(vim.fs.joinpath(root, name)) then
            return true
        end
    end

    return false
end

--- How to start the tool in this project, as an argument list: no shell reads the folder's name
---@param root string
---@return string[]
function BuildTool:command(root)
    local wrapper = vim.fs.joinpath(root, self.wrapper)

    if vim.fn.executable(wrapper) == 1 then
        return { wrapper }
    end

    if vim.uv.fs_stat(wrapper) then
        return { "sh", wrapper } -- checked out without its executable bit
    end

    return { self.executable }
end

return {
    BuildTool = BuildTool,
}
