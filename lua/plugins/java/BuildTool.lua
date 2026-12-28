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

--- How to start the tool from the project's folder, as an argument list. The wrapper is named from there: Neovim puts
--- the program it starts into the terminal's name, and a restored session hands that name to a shell, which would run
--- what a folder's name says
---@param root string
---@return string[]
function BuildTool:command(root)
    local wrapper = vim.fs.joinpath(root, self.wrapper)

    if vim.fn.executable(wrapper) == 1 then
        -- jobstart() takes no program relative to its "cwd". The wrapper still runs by its own first line, and no shell
        -- reads the goals: they follow as arguments
        return { "sh", "-c", 'exec "$0" "$@"', "./" .. self.wrapper }
    end

    if vim.uv.fs_stat(wrapper) then
        return { "sh", "./" .. self.wrapper } -- checked out without its executable bit
    end

    return { self.executable }
end

return {
    BuildTool = BuildTool,
}
