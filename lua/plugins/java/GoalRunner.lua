--[[
Runs Maven or Gradle goals the way a terminal would: the project's own wrapper if it has one, the shell's JAVA_HOME and
settings, in a split below.
]]

---@class GoalRunner
---@field tools BuildTool[] the first which builds the project runs
---@field project_root ProjectRoot
---@field has_command fun(name: string): boolean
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
        project_root = deps.project_root,
        has_command = deps.has_command,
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

--- As a shell splits words, quotes included: '-Dexec.args="a b"' is one. No shell reads the text, so nothing else in
--- it means anything
---@param text string
---@return string[] words the goals and options, none for blank text
---@return string|nil quote the one which is not closed
function GoalRunner:split(text)
    local words = {}
    local word, quote

    for char in text:gmatch(".") do
        if quote then
            if char == quote then
                quote = nil
            else
                word = word .. char
            end
        elseif char == '"' or char == "'" then
            quote, word = char, word or ""
        elseif not char:match("%s") then
            word = (word or "") .. char
        elseif word then
            table.insert(words, word)
            word = nil
        end
    end

    table.insert(words, word)

    return words, quote
end

--- The build reads the files on disk. A file is the build's if its project is, wherever it lies: a build can list
--- modules which are beside its folder
---@param root string
---@return void
function GoalRunner:report_unsaved(root)
    local names = {}

    for _, bufnr in ipairs(vim.api.nvim_list_bufs()) do
        local name = vim.api.nvim_buf_get_name(bufnr)

        if
            vim.bo[bufnr].modified
            and vim.bo[bufnr].buftype == ""
            and name ~= ""
            and self.project_root:find(name) == root
        then
            table.insert(names, vim.fs.basename(name))
        end
    end

    if #names > 0 then
        table.sort(names)
        local others = #names > 1 and " +" .. #names - 1 or ""
        self.notify("not saved: " .. names[1] .. others, vim.log.levels.WARN)
    end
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

    if not self.has_command(command[1]) then
        self.notify(command[1] .. " is not on PATH, and the project has no wrapper", vim.log.levels.WARN)
        return
    end

    local asked, text = pcall(self.input, "Goals: ") -- <C-c> at the prompt is an error

    if not asked then
        return
    end

    local goals, quote = self:split(text)

    if quote then
        self.notify("a quote " .. quote .. " is not closed in the goals", vim.log.levels.WARN)
    elseif #goals > 0 then
        self:report_unsaved(root)
        self.terminal(vim.list_extend(command, goals), root)
    end
end

return {
    GoalRunner = GoalRunner,
}
