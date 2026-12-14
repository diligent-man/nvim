--[[
  Per-buffer treesitter features (the main branch only installs parsers; the features are Neovim's own):
    highlight: vim.treesitter.start(), plus regex syntax underneath
    indent:    nvim-treesitter's indentexpr, except for languages in INDENT_DISABLED
]]

---@type string[]
local INDENT_DISABLED = require("plugins.treesitter.parsers").INDENT_DISABLED


---@type string
local TS_INDENTEXPR = "v:lua.require'nvim-treesitter'.indentexpr()"


-- Undo attach() when a buffer's filetype changes to one without a parser (e.g. :set ft=json on a
-- Python buffer); otherwise the old language's highlighter and regex syntax would keep running.
---@param buf integer
---@return void
local function detach(buf)
    if vim.treesitter.highlighter.active[buf] then
        vim.treesitter.stop(buf)  -- also re-applies the regex syntax of the new filetype
    end
    if vim.bo[buf].indentexpr == TS_INDENTEXPR then
        vim.bo[buf].indentexpr = ""
    end
end


---@param buf integer
---@return void
local function attach(buf)
    local lang = vim.treesitter.language.get_lang(vim.bo[buf].filetype)
    if not lang or not pcall(vim.treesitter.start, buf, lang) then
        detach(buf)  -- no parser for this filetype
        return
    end

    -- start() turns regex syntax off; keep it underneath, as master's
    -- additional_vim_regex_highlighting did (the colorscheme's after/syntax files use it).
    -- Exception: markdown. Neovim's own ftplugin/markdown.lua and markview start treesitter again
    -- after this autocmd, which turns regex syntax back off; treesitter colors are unaffected.
    vim.bo[buf].syntax = "ON"

    if vim.tbl_contains(INDENT_DISABLED, lang) or not vim.treesitter.query.get(lang, "indents") then
        if vim.bo[buf].indentexpr == TS_INDENTEXPR then
            vim.bo[buf].indentexpr = ""  -- left over from a previous filetype
        end
    else
        vim.bo[buf].indentexpr = TS_INDENTEXPR
    end
end


return {
    attach = attach,
    detach = detach,
}
