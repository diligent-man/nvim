--[[
The reason I put lsp & mason together because mason acts as an LSP manager
]]
require("plugins.mason_lspconfig.autocmd")
require("plugins.mason_lspconfig.keymap")
require("plugins.mason_lspconfig.diagnostic")
require("plugins.mason_lspconfig.utils.result_format").setup_quickfix_syntax()


---@type table
local mason_lspconfig = require("plugins.mason_lspconfig.mason_lspconfig")


return mason_lspconfig
