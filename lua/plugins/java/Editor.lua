--[[
Changes Java source on request: imports, extractions, formatting, and the reload after a build file changed.
]]

---@class Editor
---@field jdtls fun(): table the nvim-jdtls module
local Editor = {
    -- Neovim waits 1 s by default, and the first format of a server takes longer
    FORMAT_TIMEOUT_MS = 10000,
    EXTRACTIONS = { variable = "extract_variable", constant = "extract_constant", method = "extract_method" },
}

Editor.__index = Editor

---@param deps {jdtls: fun(): table}
---@return Editor
function Editor.new(deps)
    return setmetatable({ jdtls = deps.jdtls }, Editor)
end

---@return void
function Editor:organize_imports()
    self.jdtls().organize_imports()
end

---@param kind "variable"|"constant"|"method"
---@param visual boolean extract the selection which was just left, not what is at the cursor
---@return void
function Editor:extract(kind, visual)
    self.jdtls()[self.EXTRACTIONS[kind]]({ visual = visual })
end

--- The file, or the selection in visual mode. Indented as the buffer is, so a project's ".editorconfig" counts
---@return void
function Editor:format()
    vim.lsp.buf.format({ name = "jdtls", timeout_ms = self.FORMAT_TIMEOUT_MS })
end

--- Read the build files again, of all projects of the server
---@return void
function Editor:reload()
    self.jdtls().update_projects_config({ select_mode = "all" })
end

return {
    Editor = Editor,
}
