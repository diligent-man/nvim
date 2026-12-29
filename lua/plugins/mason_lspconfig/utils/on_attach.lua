local set_mappings = require("utils.keymap").set_mappings
local cr_aucmd = vim.api.nvim_create_autocmd
local cr_augroup = vim.api.nvim_create_augroup
local cl_aucmds = vim.api.nvim_clear_autocmds
local has = vim.fn.has
local deep_extend = vim.tbl_deep_extend
local lsp = vim.lsp

---@type table
local utils = require("plugins.mason_lspconfig.utils.utils")

---@type table
local jump = require("plugins.mason_lspconfig.utils.jump")

---@type table
local pickers = require("plugins.mason_lspconfig.utils.pickers")

---@type function
local check_triggeredChr = utils.check_triggeredChr

---@type function
local lsp_references = pickers.lsp_references

---@type function
local lsp_implementations = pickers.lsp_implementations

---@type function
local lsp_document_symbols = pickers.lsp_document_symbols

-- { modes, lhs }: mapped to <NOP>
---@type table
local disabled_mappings = {
    -- Neovim's default LSP mappings (replaced by the gb* / <C-l>* ones in on_attach)
    { { "n" }, "grn" }, -- rename symbol          (use gbR)
    { { "n" }, "gra" }, -- code action            (use gbca)
    { { "n" }, "grr" }, -- references             (use gbr)
    { { "n" }, "gri" }, -- implementation         (use gbi)
    { { "n" }, "grt" }, -- type definition
    { { "n" }, "gO" }, -- document symbols       (use gbs)
    { { "n" }, "K" }, -- hover info             (use <C-Space>)

    -- Type definition and declaration (go to definition is <A-i> / Ctrl+click)
    { { "n" }, "gbd" }, -- type definition
    { { "i" }, "<C-l>d" }, -- type definition (insert mode)

    { { "n" }, "gbD" }, -- declaration, e.g. a C/C++ header prototype
    { { "i" }, "<C-l>D" }, -- declaration (insert mode)

    -- Hover info is <C-Space> in normal mode; signature help pops up by itself while typing
    { { "n" }, "gbS" }, -- signature help
    { { "n" }, "gbk" }, -- hover info
    { { "i" }, "<C-l>k" }, -- hover info (insert mode)

    -- Diagnostics
    { { "n" }, "gd" }, -- would show the diagnostics of the current line in a floating window
    -- (also Vim's own "go to local definition", unused here: use <A-i> / Ctrl+click)

    -- Restart the language server (the :LspRestart command still works)
    { { "n" }, "gblsprs" },
}

for _, mapping in pairs(disabled_mappings) do
    local modes, lhs = table.unpack(mapping)
    vim.keymap.set(modes, lhs, "<NOP>")
end

local on_attach = function(client, bufnr)
    ---@type table
    local mappings = {
        --- Buffer-related ---
        -- Be carefule when use
        { { "n" }, "gbR", lsp.buf.rename, { desc = "Rename", buffer = bufnr } },
        { { "i" }, "<C-l>R", lsp.buf.rename, { desc = "Rename", buffer = bufnr } },

        { { "n" }, "gbca", lsp.buf.code_action, { desc = "Code Action", buffer = bufnr } },
        { { "i" }, "<C-l>ca", lsp.buf.code_action, { desc = "Code Action", buffer = bufnr } },

        -- References and implementations are listed in Telescope (searchable, with a preview)
        { { "n" }, "gbr", lsp_references, { desc = "Reference", buffer = bufnr } },
        { { "i" }, "<C-l>r", lsp_references, { desc = "Reference", buffer = bufnr } },

        { { "n" }, "gbi", lsp_implementations, { desc = "Implementation", buffer = bufnr } },
        { { "i" }, "<C-l>i", lsp_implementations, { desc = "Implementation", buffer = bufnr } },

        { { "n" }, "gbs", lsp_document_symbols, { desc = "Doc Symbols", buffer = bufnr } },
        { { "i" }, "<C-l>s", lsp_document_symbols, { desc = "Doc Symbols", buffer = bufnr } },

        -- Like <C-Space> in insert mode (blink.cmp: show / hide the documentation): show or hide the hover info
        { { "n" }, "<C-Space>", utils.toggle_hover, { desc = "Hover info (toggle)", buffer = bufnr } },
        { { "n" }, "<Esc>", utils.close_hover, { desc = "Close hover info", buffer = bufnr } },

        -- Like JetBrains: Ctrl+click jumps to the definition of the symbol under the mouse
        -- (the <LeftMouse> first moves the cursor to the click); <A-i> does the same for the symbol under the cursor.
        -- Go back (to where the last definition jump started) with <A-o>;
        -- see utils/jump.lua for why this is not <C-o>.
        {
            { "n" },
            "<C-LeftMouse>",
            "<LeftMouse><Cmd>lua require('plugins.mason_lspconfig.utils.jump').go_to_definition()<CR>",
            { desc = "Go to definition (click)", buffer = bufnr },
        },
        { { "n" }, "<A-i>", jump.go_to_definition, { desc = "Go to definition", buffer = bufnr } },

        { { "n" }, "<A-o>", jump.back, { desc = "Jump back", buffer = bufnr } },
    }

    set_mappings(mappings)

    -- Signature pop up (ref NvChad)
    local signature_group = cr_augroup("LspSignature", { clear = false })
    cl_aucmds({ group = signature_group, buffer = bufnr }) -- of an earlier client of this buffer only

    cr_aucmd({ "TextChangedI", "CursorHold", "CursorHoldI", "VimResized" }, {
        desc = "Auto pop up fn/ method signature with triggerChars in specified events",
        group = signature_group,
        buffer = bufnr,
        callback = function()
            -- Looked up on each event: the client that attached last may be one without signature help
            local signature_client = lsp.get_clients({ bufnr = bufnr, method = "textDocument/signatureHelp" })[1]

            if signature_client then
                -- A dynamically registered client passes the method filter without a static provider
                local triggerChars = (signature_client.server_capabilities.signatureHelpProvider or {}).triggerCharacters

                if check_triggeredChr(triggerChars) then
                    lsp.buf.signature_help({
                        focus = false,
                        silent = true,
                        max_height = 10,
                        max_width = 80,
                        offset_x = 0,
                        offset_y = 0,
                        border = "double",
                        title = "Document",
                        title_pos = "center",
                    })
                end
            end
        end,
    })
end

-- Configure and enable a server. Keymaps and the signature popup are set up by on_attach() from the
-- LspAttach autocmd (autocmd.lua): a per-server "on_attach" here would replace the one of nvim-lspconfig.
---@param server string
---@param capabilities? table only what the server's entry in servers.lua overrides
---@param opts table
---@return void
local function override_capabilities(server, capabilities, opts)
    if has("nvim-0.11") == 0 then
        -- not tested !
        require("lspconfig")[server].setup(opts)
        require("lspconfig")[server].setup({
            capabilities = deep_extend("force", lsp.protocol.make_client_capabilities(), capabilities or {}),
        })
    else
        lsp.config(server, opts)
        -- Setting the full default capabilities here would override the global ones of blink.cmp
        if capabilities then
            lsp.config(server, { capabilities = capabilities })
        end
    end

    lsp.enable(server)
end

return {
    on_attach = on_attach,
    override_capabilities = override_capabilities,
}
