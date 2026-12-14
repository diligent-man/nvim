require("utils.alias")
require("utils.constant")


---@type table
local utils = require("plugins.mason_lspconfig.utils.utils")

---@type table
local jump = require("plugins.mason_lspconfig.utils.jump")

---@type table
local pickers = require("plugins.mason_lspconfig.utils.pickers")


---@type table
local OPTS = DEFAULT_KEYMAP_OPTS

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

    -- Type definition and declaration (go to definition is <C-l> / Ctrl+click)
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
    -- (also Vim's own "go to local definition", unused here: use <C-l> / Ctrl+click)

    -- Restart the language server (the :LspRestart command still works)
    { { "n" }, "gblsprs" },
}


for _, mapping in pairs(disabled_mappings) do
    local modes, lhs = unpack(mapping)
    keymap(modes, lhs, "<NOP>")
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
        -- (the <LeftMouse> first moves the cursor to the click); <C-l> does the same for the symbol under the cursor.
        -- Go back (to where the last definition jump started) with the mouse back button or <C-h>;
        -- see utils/jump.lua for why this is not <C-o>.
        { { "n" }, "<C-LeftMouse>", "<LeftMouse><Cmd>lua require('plugins.mason_lspconfig.utils.jump').go_to_definition()<CR>", { desc = "Go to definition (click)", buffer = bufnr } },
        { { "n" }, "<C-l>", jump.go_to_definition, { desc = "Go to definition", buffer = bufnr } },

        { { "n" }, "<X1Mouse>", jump.back, { desc = "Jump back (mouse back button)", buffer = bufnr } },
        { { "n" }, "<C-h>", jump.back, { desc = "Jump back", buffer = bufnr } },
    }

    for _, mapping in pairs(mappings) do
        local modes, lhs, rhs, other = unpack(mapping)
        keymap(modes, lhs, rhs, other, OPTS)
    end

    -- Signature pop up (ref NvChad)
    cr_aucmd(
    { "TextChangedI", "CursorHold", "CursorHoldI", "VimResized" },
    {
        desc = "Auto pop up fn/ method signature with triggerChars in specified events",
        group = cr_augroup("LspSignature", { clear = true }),
        buffer = bufnr,
        callback = function()
            if client.server_capabilities.signatureHelpProvider then
                local triggerChars = client.server_capabilities.signatureHelpProvider.triggerCharacters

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
                        title_pos = "center"
                    })
                end
            end
        end
    }
    )
end


---@param server string
---@param opts table
---@return void
local function override_capabilities(server, capabilities, opts)
    capabilities = capabilities or {}
    local default_capabilities = lsp.protocol.make_client_capabilities()

    if has("nvim-0.11") == 0 then
    -- not tested !
        require("lspconfig")[server].setup(opts)
        require("lspconfig")[server].setup({
            on_attach = on_attach,
            capabilities = deep_extend("force", default_capabilities, capabilities),
        })
    else
        lsp.config(server, opts)
        lsp.config(server, {
            on_attach = on_attach,
            capabilities = deep_extend("force", default_capabilities, capabilities)
        })
    end

    lsp.enable(server)
end


return {
    on_attach = on_attach,
    override_capabilities = override_capabilities,
}
