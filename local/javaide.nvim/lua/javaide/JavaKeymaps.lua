--[[
The Java keys. Those which need the server are set in a Java file when jdtls attaches, and only there. Those of a debug
session work everywhere, since it is stepped through from the program's terminal and the panel too; so does the key of
the Run window, and so do the goals, which need no server and are wanted beside a build file. Which key is which,
Options.lua says.
]]

---@class JavaKeymaps
---@field keys table<string, string|false> a key of each action, see Options.lua
---@field editor Editor
---@field runner JavaRunner
---@field session DebugSession
---@field run_window RunWindow
---@field goals GoalRunner
---@field project_root ProjectRoot
local JavaKeymaps = {}

JavaKeymaps.__index = JavaKeymaps

---@param deps table the fields above
---@return JavaKeymaps
function JavaKeymaps.new(deps)
    return setmetatable({
        keys = deps.keys,
        editor = deps.editor,
        runner = deps.runner,
        session = deps.session,
        run_window = deps.run_window,
        goals = deps.goals,
        project_root = deps.project_root,
    }, JavaKeymaps)
end

---@param mode string|string[]
---@param name string of the action
---@param action fun()
---@param opts table as for vim.keymap.set()
---@return void
function JavaKeymaps:map(mode, name, action, opts)
    local lhs = self.keys[name]

    if lhs and lhs ~= "" then
        vim.keymap.set(mode, lhs, action, opts)
    end
end

---@param client vim.lsp.Client
---@param bufnr integer
---@return void
function JavaKeymaps:attach(client, bufnr)
    -- A class of a library is no file: nothing there can be changed
    if vim.bo[bufnr].buftype ~= "" then
        return
    end

    local function map(mode, name, action, desc)
        self:map(mode, name, action, { buffer = bufnr, desc = desc })
    end

    map("n", "organize_imports", function()
        self.editor:organize_imports()
    end, "Organize imports")

    for _, kind in ipairs({ "variable", "constant", "method" }) do
        local name, desc = "extract_" .. kind, "Extract " .. kind

        map("n", name, function()
            self.editor:extract(kind, false)
        end, desc)
        map("x", name, function()
            vim.cmd("normal! \27") -- the marks of a selection are set when it is left
            self.editor:extract(kind, true)
        end, desc)
    end

    map({ "n", "x" }, "format", function()
        self.editor:format()
    end, "Format")
    map("n", "reload", function()
        self.editor:reload()
    end, "Reload project")

    map("n", "run", function()
        self.runner:main()
    end, "Run main class")

    for _, test in ipairs({
        { "test_method", "method", false, "Run test method" },
        { "test_class", "class", false, "Run test class" },
        { "debug_test_method", "method", true, "Debug test method" },
        { "debug_test_class", "class", true, "Debug test class" },
    }) do
        local name, scope, debug, desc = unpack(test)

        map("n", name, function()
            self.runner:test(scope, debug)
        end, desc)
    end
end

--- The project of the current file, or of the editor's folder from a window which shows none
---@return void
function JavaKeymaps:run_goals()
    local name = vim.api.nvim_buf_get_name(0)

    if vim.bo.buftype ~= "" or name == "" then
        name = vim.fs.joinpath(vim.fn.getcwd(), ".")
    end

    self.goals:run(self.project_root:find(name))
end

---@return void
function JavaKeymaps:global_keys()
    self:map("n", "goals", function()
        self:run_goals()
    end, { desc = "Run goals" })

    -- In terminal mode too: it is typed where the program reads its input
    self:map({ "n", "t" }, "run_window", function()
        self.run_window:toggle()
    end, { desc = "Run window" })

    for _, debug in ipairs({
        { "breakpoint", "toggle_breakpoint", "Breakpoint" },
        { "conditional_breakpoint", "conditional_breakpoint", "Conditional breakpoint" },
        { "continue", "continue", "Start or continue" },
        { "step_over", "step_over", "Step over" },
        { "step_into", "step_into", "Step into" },
        { "step_out", "step_out", "Step out" },
        { "terminate", "terminate", "Stop debugging" },
        { "panel", "toggle_panel", "Debug panel" },
        { "attach", "attach", "Attach to :" .. self.session.port },
    }) do
        local name, method, desc = unpack(debug)

        self:map("n", name, function()
            self.session[method](self.session)
        end, { desc = desc })
    end
end

return {
    JavaKeymaps = JavaKeymaps,
}
