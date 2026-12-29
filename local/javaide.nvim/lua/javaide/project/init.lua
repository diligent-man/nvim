--[[
The project a file belongs to, and its build tool's goals. A new build tool is one more entry in the list here.
]]

---@param deps {notify: fun(message: string, level?: integer)}
---@return {root: ProjectRoot, goals: GoalRunner}
local function build(deps)
    local BuildTool = require("javaide.project.BuildTool").BuildTool
    local tools = {
        BuildTool.new({ name = "Maven", build_files = { "pom.xml" }, wrapper = "mvnw", executable = "mvn" }),
        BuildTool.new({
            name = "Gradle",
            build_files = { "settings.gradle", "settings.gradle.kts", "build.gradle", "build.gradle.kts" },
            wrapper = "gradlew",
            executable = "gradle",
        }),
    }
    local build_files = vim.iter(tools)
        :map(function(tool)
            return tool.build_files
        end)
        :flatten()
        :totable()

    local root = require("javaide.project.ProjectRoot").ProjectRoot.new({
        build_files = build_files,
        modules = require("javaide.project.MavenModules").MavenModules.new(),
    })

    local goals = require("javaide.project.GoalRunner").GoalRunner.new({
        tools = tools,
        project_root = root,
        has_command = function(name)
            return vim.fn.executable(name) == 1
        end,
        input = vim.fn.input,
        terminal = function(argv, cwd)
            -- started in a hidden buffer and shown without going there: the user stays in the file, and nothing sets
            -- insert mode, in which what is typed ahead would become text
            local buf = vim.api.nvim_create_buf(true, false)
            vim.api.nvim_buf_call(buf, function()
                vim.fn.jobstart(argv, { term = true, cwd = cwd })
            end)
            local win = vim.api.nvim_open_win(buf, false, { split = "below", win = -1 })
            -- a terminal follows its output while the cursor is at its end
            vim.api.nvim_win_set_cursor(win, { vim.api.nvim_buf_line_count(buf), 0 })
        end,
        notify = deps.notify,
    })

    return { root = root, goals = goals }
end

return {
    build = build,
}
