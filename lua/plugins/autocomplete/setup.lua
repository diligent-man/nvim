---@type table
local keymap = require("plugins.autocomplete.keymap")

---@type table
local shell_names = require("plugins.autocomplete.shell_names")

return {
    "saghen/blink.cmp",

    version = "v1.6.0",
    pin = true,

    lazy = false,
    dependencies = {
        "echasnovski/mini.icons",
        "L3MON4D3/LuaSnip",
    },

    config = function()
        shell_names.install()

        ---@type SlashMenu
        local slash_menu = require("plugins.agentic.slash_menu").SlashMenu.new()
        local function in_slash_command()
            return slash_menu:active()
        end

        require("blink.cmp").setup({
            keymap = keymap,
            --snippets = {preset = "default"},
            snippets = { preset = "luasnip" },
            completion = {
                keyword = { range = "full" },
                -- trigger = {},
                list = {
                    max_items = 9999,
                    cycle = { from_top = true, from_bottom = true },
                    selection = { preselect = in_slash_command, auto_insert = true },
                },
                --accept = {},
                menu = {
                    max_height = 12,
                    scrolloff = 3,
                    -- Not while a snippet jump is pending: <C-j> / <C-k> would move in the menu, and auto_insert would
                    -- write an item into the placeholder. <C-Space> still opens it. (trigger.show_in_snippet = false
                    -- would also hide it for a trigger word that is merely expandable.)
                    auto_show = function()
                        local ls = require("luasnip")
                        local node = require("luasnip.session").current_nodes[vim.api.nvim_get_current_buf()]

                        -- With history = true the finished snippet stays current (its exit node, pos 0):
                        -- nothing is pending there, unless it is the exit of a snippet nested in another one
                        local pending = node ~= nil
                            and ls.in_snippet()
                            and (node.pos ~= 0 or node.parent.parent_node ~= nil)
                        return not pending
                    end,
                    scrollbar = false,
                    border = "rounded",
                    direction_priority = function()
                        return slash_menu:direction_priority()
                    end,
                    draw = {
                        treesitter = { "lsp" },
                        align_to = "kind_icon",
                        columns = slash_menu:columns({
                            { "item_idx" },
                            { "kind_icon" },
                            { "label", gap = 1, "label_description" },
                            { "source_name" },
                        }),
                        components = {
                            agentic_slash = slash_menu:component(),
                            label = {
                                width = { fill = false, max = 60 },
                            },
                            label_description = {
                                width = { max = 50 },
                                text = function(ctx)
                                    --[[
                                Some data fields
                                    label_description,
                                    label_detail
                                    source_id (e.g. lsp, buffer, cmdline),
                                    source_name (e.g. LSP, Buffer, Cmdkine)
                                ]]
                                    if ctx.source_id == "lsp" then
                                        if ctx.label_description:len() > 0 then
                                            return "(" .. ctx.label_description .. ")"
                                        else
                                            return " "
                                        end
                                    else
                                        return ctx.label_description
                                    end
                                end,
                                highlight = function(_)
                                    return { { group = "DraculaComment" } }
                                end,
                            },
                            kind_icon = {
                                text = function(ctx)
                                    local kind_icon, _, _ = require("mini.icons").get("lsp", ctx.kind)
                                    return kind_icon
                                end,

                                highlight = function(ctx)
                                    local _, hl, _ = require("mini.icons").get("lsp", ctx.kind)
                                    return hl
                                end,
                            },
                            item_idx = {
                                highlight = "BlinkCmpItemIdx",
                                text = function(ctx)
                                    if ctx.idx <= 10 then
                                        return tostring(ctx.idx - 1)
                                    else
                                        return " "
                                    end
                                end,
                            },
                        },
                    },
                },
                documentation = {
                    auto_show = false,
                    auto_show_delay_ms = 200,
                    treesitter_highlighting = true, -- Turn off if lag
                    window = {
                        scrollbar = true,
                        border = "rounded",
                        winhighlight = "Normal:BlinkCmpDoc,FloatBorder:BlinkCmpDocBorder,EndOfBuffer:BlinkCmpDoc",
                    },
                },
                ghost_text = { enabled = true },
            },

            -- Experimental (Used built-in LSP instead)
            signature = {
                enabled = false,
                window = { border = "rounded" },
            },

            -- (Default) Rust fuzzy matcher for typo resistance and significantly better performance
            -- You may use a lua implementation instead by using `implementation = "lua"` or fallback to the lua implementation,
            -- when the Rust fuzzy matcher is not available, by using `implementation = "prefer_rust"`
            -- See the fuzzy documentation for more information
            fuzzy = {
                implementation = "prefer_rust_with_warning",
                prebuilt_binaries = {
                    force_version = "v1.6.0",
                },
                sorts = {
                    -- Style 1: by kind and name first. <Tab> then takes the alphabetically first loose match
                    -- (":!rm test<Tab>" gives "attest.py" instead of "test.py")
                    --"exact", "kind", "label", "score", "sort_text",

                    -- Style 2: the best match first
                    "exact",
                    "score",
                    "sort_text",
                    "kind",
                    "label",
                },
            },

            -- Default list of enabled providers defined so that you can extend it
            -- elsewhere in your config, without redefining it, due to `opts_extend`
            sources = {
                default = function(_)
                    local success, node = pcall(vim.treesitter.get_node)

                    ---@type table
                    local comment_signs = { "comment", "line_comment", "block_comment" }

                    if success and node and vim.tbl_contains(comment_signs, node:type()) then
                        return { "buffer" }
                    else
                        return { "snippets", "lsp", "path", "buffer" }
                    end
                end,

                -- optionally inherit from the `default` sources
                -- Note: markview.nvim registers its own "markview" provider (callouts, checkboxes) and
                -- appends it to the markdown sources, so don't declare it here (duplicate id => assert error).
                per_filetype = {
                    -- The chat input: only its commands while one is typed
                    AgenticInput = function()
                        if in_slash_command() then
                            return { "agentic_slash" }
                        end
                        return { "snippets", "lsp", "path", "buffer" }
                    end,
                    -- lua = { inherit_defaults = true, 'lsp', 'path' },
                },

                providers = {
                    agentic_slash = { name = "agentic", module = "plugins.agentic.slash_menu" },
                    -- Names completed into ":!" and ":terminal" are escaped for the shell
                    cmdline = { transform_items = shell_names.transform_items },
                },
            },

            cmdline = {},
            term = {},
        })
    end,
}
