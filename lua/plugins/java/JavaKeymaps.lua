--[[
The Java keys. Those which need a Java file are set when jdtls attaches, and only there. Those of a debug session work
everywhere: it is stepped through from the program's terminal and the panel too.
]]

---@class JavaKeymaps
---@field editor Editor
---@field runner JavaRunner
---@field session DebugSession
---@field goals GoalRunner
---@field project_root ProjectRoot
local JavaKeymaps = {}

JavaKeymaps.__index = JavaKeymaps

---@param deps table the fields above
---@return JavaKeymaps
function JavaKeymaps.new(deps)
    return setmetatable({
        editor = deps.editor,
        runner = deps.runner,
        session = deps.session,
        goals = deps.goals,
        project_root = deps.project_root,
    }, JavaKeymaps)
end

---@param client vim.lsp.Client
---@param bufnr integer
---@return void
function JavaKeymaps:attach(client, bufnr)
    -- A class of a library is no file: nothing there can be changed
    if vim.bo[bufnr].buftype ~= "" then
        return
    end

    local function map(mode, lhs, action, desc)
        vim.keymap.set(mode, lhs, action, { buffer = bufnr, desc = desc })
    end

    map("n", "<leader>jo", function()
        self.editor:organize_imports()
    end, "Organize imports")

    for key, kind in pairs({ jv = "variable", jc = "constant", jm = "method" }) do
        local desc = "Extract " .. kind

        map("n", "<leader>" .. key, function()
            self.editor:extract(kind, false)
        end, desc)
        map("x", "<leader>" .. key, function()
            vim.cmd("normal! \27") -- the marks of a selection are set when it is left
            self.editor:extract(kind, true)
        end, desc)
    end

    map({ "n", "x" }, "gbf", function()
        self.editor:format()
    end, "Format")
    map("n", "<leader>ju", function()
        self.editor:reload()
    end, "Reload project")

    map("n", "<leader>jr", function()
        self.runner:main()
    end, "Run main class")
    map("n", "<leader>jg", function()
        self.goals:run(self.project_root:find(vim.api.nvim_buf_get_name(bufnr)))
    end, "Run goals")

    for _, test in ipairs({
        { "jt", "method", false, "Run test method" },
        { "jT", "class", false, "Run test class" },
        { "jd", "method", true, "Debug test method" },
        { "jD", "class", true, "Debug test class" },
    }) do
        local key, scope, debug, desc = unpack(test)

        map("n", "<leader>" .. key, function()
            self.runner:test(scope, debug)
        end, desc)
    end
end

---@return void
function JavaKeymaps:global_debug()
    for _, debug in ipairs({
        { "db", "toggle_breakpoint", "Breakpoint" },
        { "dB", "conditional_breakpoint", "Conditional breakpoint" },
        { "dc", "continue", "Start or continue" },
        { "dn", "step_over", "Step over" },
        { "di", "step_into", "Step into" },
        { "do", "step_out", "Step out" },
        { "dt", "terminate", "Stop debugging" },
        { "du", "toggle_panel", "Debug panel" },
        { "da", "attach", "Attach to :5005" },
    }) do
        local key, method, desc = unpack(debug)

        vim.keymap.set("n", "<leader>" .. key, function()
            self.session[method](self.session)
        end, { desc = desc })
    end
end

return {
    JavaKeymaps = JavaKeymaps,
}
