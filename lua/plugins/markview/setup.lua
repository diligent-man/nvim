return {
    "OXY2DEV/markview.nvim",

    version = "v29.0.0",
    pin = true,

    -- Markview lazy-loads itself; lazy-loading it again only delays previews (see its README).
    -- It loads after the colorscheme (priority 1000), so it picks up the theme's highlight groups.
    lazy = false,

    dependencies = {
        "nvim-treesitter/nvim-treesitter", -- parsers: markdown, markdown_inline, html, yaml
        "echasnovski/mini.icons",
    },

    config = function()
        require("plugins.markview.keymap")
        require("markview").setup({
            preview = {
                -- mini.icons is set up in plugins/mini_icons.lua
                icon_provider = "mini",

                filetypes = { "markdown", "quarto", "rmd" },
                ignore_buftypes = { "nofile" },

                -- Render in normal & command mode; insert mode shows raw text.
                modes = { "n", "no", "c" },

                -- Hybrid mode: in normal mode the cursor's line shows raw text, the rest stays rendered.
                -- linewise = only that line; otherwise the whole block under the cursor is raw.
                hybrid_modes = { "n" },
                linewise_hybrid_mode = true,

                -- Above this many lines only the visible part is rendered.
                max_buf_lines = 1000,
            },
        })
    end,
}
