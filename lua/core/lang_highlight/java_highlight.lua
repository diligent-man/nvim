--[[
  Java colors live in the colorscheme (dracula-pro.nvim, colors/dracula_pro_base.vim,
  section "LSP Semantic Tokens & Java (IntelliJ)").

  Left here is the one rule a colorscheme cannot express: IntelliJ's STATIC_FINAL_FIELD.
  Neovim gives each semantic-token modifier its own highlight group, so "static AND final"
  needs a runtime check. The color itself is the colorscheme's LspStaticFinalField group.
]]

vim.api.nvim_create_autocmd("LspTokenUpdate", {
    group = vim.api.nvim_create_augroup("JavaStaticFinalField", { clear = true }),
    callback = function(args)
        local token = args.data.token
        if
            vim.bo[args.buf].filetype == "java"
            and token.type == "property"
            and token.modifiers.static
            and token.modifiers.readonly
        then
            vim.lsp.semantic_tokens.highlight_token(token, args.buf, args.data.client_id, "LspStaticFinalField")
        end
    end,
})
