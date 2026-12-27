--[[
  LSP results (references, implementations, document symbols) listed in Telescope: searchable, with a file preview.

  Telescope is required when a function is called, not when this module loads, so it costs nothing at startup.
  When Telescope is not installed (or fails to load), Neovim's own quickfix / location list is used instead.
]]

-- The file preview is hidden by default for Telescope pickers (see plugins/telescope/utils/default_setup.lua);
-- here it is shown from the start, since the point is to look at the code. <C-p> toggles it.
---@type table
local SHOW_PREVIEW = {
    preview = { hide_on_startup = false },
}

---@type boolean
local warned = false

-- Options for the references / implementations pickers: the preview, and file / line / column / code in
-- different colors (see result_format.lua).
---@return table
local function picker_opts()
    return vim.tbl_extend("force", SHOW_PREVIEW, {
        entry_maker = require("plugins.mason_lspconfig.utils.result_format").telescope_entry_maker(),
    })
end

-- Telescope's pickers, or nil (with one warning) when Telescope is not available.
---@return table | nil
local function get_builtin()
    local ok, builtin = pcall(require, "telescope.builtin")
    if ok then
        return builtin
    end

    if not warned then
        warned = true
        vim.notify(
            "[telescope] not available, using Neovim's built-in list instead:\n" .. tostring(builtin),
            vim.log.levels.WARN
        )
    end
    return nil
end

---@return void
local function lsp_references()
    local builtin = get_builtin()
    if builtin then
        builtin.lsp_references(picker_opts())
    else
        vim.lsp.buf.references()
    end
end

---@return void
local function lsp_implementations()
    local builtin = get_builtin()
    if builtin then
        builtin.lsp_implementations(picker_opts())
    else
        vim.lsp.buf.implementation()
    end
end

---@return void
local function lsp_document_symbols()
    local builtin = get_builtin()
    if builtin then
        builtin.lsp_document_symbols(SHOW_PREVIEW)
    else
        vim.lsp.buf.document_symbol()
    end
end

return {
    lsp_references = lsp_references,
    lsp_implementations = lsp_implementations,
    lsp_document_symbols = lsp_document_symbols,
}
