--[[
The keys of a Java buffer. They are set when jdtls attaches, and only there.
]]

---@class JavaKeymaps
---@field editor Editor
local JavaKeymaps = {}

JavaKeymaps.__index = JavaKeymaps

---@param deps {editor: Editor}
---@return JavaKeymaps
function JavaKeymaps.new(deps)
    return setmetatable({ editor = deps.editor }, JavaKeymaps)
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
end

return {
    JavaKeymaps = JavaKeymaps,
}
