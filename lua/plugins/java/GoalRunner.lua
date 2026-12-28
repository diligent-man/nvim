--[[
Runs Maven or Gradle goals the way a terminal would: the project's own wrapper if it has one, the shell's JAVA_HOME and
settings, in a split below.
]]

---@class GoalRunner
---@field tools BuildTool[] the first which builds the project runs
---@field input fun(prompt: string): string
---@field terminal fun(argv: string[], cwd: string)
---@field notify fun(message: string, level?: integer)
local GoalRunner = {}

GoalRunner.__index = GoalRunner

---@param deps table the fields above
---@return GoalRunner
function GoalRunner.new(deps)
    return setmetatable({
        tools = deps.tools,
        input = deps.input,
        terminal = deps.terminal,
        notify = deps.notify,
    }, GoalRunner)
end

---@param root string
---@return string[]|nil argv how to start the project's build tool, nil for a project without one
function GoalRunner:command(root)
    for _, tool in ipairs(self.tools) do
        if tool:matches(root) then
            return tool:command(root)
        end
    end
end

---@param text string
---@return string[] the goals and options, none for blank text
function GoalRunner:split(text)
    return vim.split(text, "%s+", { trimempty = true })
end

--- Ask for the goals and run them
---@param root string
---@return void
function GoalRunner:run(root)
    local command = self:command(root)

    if not command then
        local names = vim.tbl_map(function(tool)
            return tool.name
        end, self.tools)
        self.notify("no " .. table.concat(names, " or ") .. " project at " .. root, vim.log.levels.WARN)
        return
    end

    local asked, text = pcall(self.input, "Goals: ") -- <C-c> at the prompt is an error
    local goals = asked and self:split(text) or {}

    if #goals > 0 then
        self.terminal(vim.list_extend(command, goals), root)
    end
end

return {
    GoalRunner = GoalRunner,
}
