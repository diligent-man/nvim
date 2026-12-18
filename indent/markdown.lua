-- Neovim has no indent script for Markdown, and "=" without one indents as for C, which strips the indentation of list
-- items and fenced code. -1 keeps a line's indentation; unlike an empty 'indentexpr' it also turns 'smartindent' off.
if vim.b.did_indent then
    return
end
vim.b.did_indent = true

vim.bo.indentexpr = "-1"
vim.b.undo_indent = "setlocal indentexpr<"
