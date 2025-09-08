return {
    "saghen/blink.cmp",

    version = "v1.6.0",
    pin = true,

    dependencies = {"echasnovski/mini.icons", version = "*"},

    config = function ()
        require("blink.cmp").setup({
            keymap = {preset = "default"},

            --appearance = {
            --    nerd_font_variant = "mono"
            --},

            -- (Default) Only show the documentation popup when manually triggered
            completion = {
                keyword = {range = "full"},
                accept = {auto_brackets = {enabled = false }},
                list = {selection = {preselect = false, auto_insert = true}},

                menu = {
                    auto_show = false,
                    border = "single",

                    draw = {
                        components = {
                            label = {
                                highlight = function(ctx)
                                    print(ctx, ctx.kind_hl)
                                    return {{ group = ctx.kind_hl, priority = 20000}}
                                end
                                },


                            --kind_icon = {
                            --    text = function(ctx)
                            --        local kind_icon, _, _ = require('mini.icons').get('lsp', ctx.kind)
                            --        return kind_icon
                            --    end,
                            --    -- (optional) use highlights from mini.icons
                            --    --highlight = function(ctx)
                            --    --    local _, hl, _ = require("mini.icons").get("lsp", ctx.kind)
                            --    --    return hl
                            --    --end,
                            --},

                            --kind = {
                            --    highlight = function(ctx)
                            --        local _, hl, _ = require('mini.icons').get('lsp', ctx.kind)
                            --        return hl
                            --    end,
                            --}
                        },

                        columns = {
                            {"label"}
                            --{"kind_icon", gap = 1, "label", "label_description"},
                            --{"kind", gap = 1, "source_name"}
                        },

                    }
                },

                documentation = {
                    auto_show = false,
                    auto_show_delay_ms = 500,
                    window = {border = "single"}
                },

                ghost_text = { enabled = true },

            },

            -- Default list of enabled providers defined so that you can extend it
            -- elsewhere in your config, without redefining it, due to `opts_extend`
            sources = {
                default = {"lsp", "path", "snippets", "buffer"},
                -- Complete by cwd
                providers = {
                    path = {
                        opts = {
                            get_cwd = function(_)
                                return vim.fn.getcwd()
                            end,
                        },
                    },
                }
            },

            snippets = {preset = "default"},

           signature = { enabled = true, window = {border = "single"}},

            -- (Default) Rust fuzzy matcher for typo resistance and significantly better performance
            -- You may use a lua implementation instead by using `implementation = "lua"` or fallback to the lua implementation,
            -- when the Rust fuzzy matcher is not available, by using `implementation = "prefer_rust"`
            --
            -- See the fuzzy documentation for more information
            fuzzy = {
                implementation = "prefer_rust_with_warning",
                prebuilt_binaries = {
                    force_version = "v1.6.0"
                },
                sorts = {
                    "exact",
                    "score",
                    "sort_text",
                }
            },
            --opts_extend = { "sources.default"}
        })
    end
}
