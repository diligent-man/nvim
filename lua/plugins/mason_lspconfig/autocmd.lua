local cr_aucmd = vim.api.nvim_create_autocmd
local cr_augroup = vim.api.nvim_create_augroup
local lsp = vim.lsp

---@type table
local utils = require("plugins.mason_lspconfig.utils.utils")

---@type function
local is_method_supported = utils.is_method_supported

---@type function
local highlight_symbol = utils.highlight_symbol

---@type function
local on_attach = require("plugins.mason_lspconfig.utils.on_attach").on_attach

-- nvim-lspconfig's command gives the name of the other file, which is one of the project, to vim.cmd.edit(): that runs
-- the backticks in it. This is the same command with the name taken literally
---@param client vim.lsp.Client
---@param bufnr number
local function literal_switch_source_header(client, bufnr)
    vim.api.nvim_buf_create_user_command(bufnr, "LspClangdSwitchSourceHeader", function()
        local params = lsp.util.make_text_document_params(bufnr)
        client:request("textDocument/switchSourceHeader", params, function(err, result)
            if err or not result then
                vim.notify(err and tostring(err.message) or "corresponding file cannot be determined")
                return
            end
            vim.cmd.edit({ args = { vim.uri_to_fname(result) }, magic = { file = false, bar = false } })
        end, bufnr)
    end, { desc = "Switch between source/header" })
end

cr_aucmd({ "LspAttach" }, {
    desc = "Configureed functionalities on LSP Attach. For keymap, check utils/on_attach.lua",
    group = cr_augroup("LspAttach", { clear = true }),
    callback = function(e)
        ---@type table
        local client = lsp.get_client_by_id(e.data.client_id)

        ---@type number
        local bufnr = e.buf

        -- Completion is blink.cmp's job (plugins/autocomplete): no built-in vim.lsp.completion here
        if client then
            on_attach(client, bufnr)
        end

        -- Scheduled: the server's own on_attach, which defines the command, runs after this autocommand
        if client and client.name == "clangd" then
            vim.schedule(function()
                if vim.api.nvim_buf_is_valid(bufnr) then
                    literal_switch_source_header(client, bufnr)
                end
            end)
        end

        --client.server_capabilities.documentHighlightProvider = false
        if client and is_method_supported(client, vim.lsp.protocol.Methods.textDocument_documentHighlight, bufnr) then
            highlight_symbol(bufnr)
        end
    end,
})
