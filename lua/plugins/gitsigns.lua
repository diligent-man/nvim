--TODO: Keymap set later

-- ":Gitsigns diffthis" and ":Gitsigns show" name a revision's buffer "gitsigns://<git folder>//..." and give that
-- name to :diffsplit and :edit, which run the backticks in a folder's name. Load the module which does it with a
-- "vim.cmd" which takes a name literally. Re-check when moving the pinned commit
local function harden()
    ---@param command string
    ---@return function
    local function literal(command)
        return function(args)
            args = type(args) == "table" and args or { args }
            return vim.cmd[command](vim.tbl_extend("force", args, { magic = { file = false, bar = false } }))
        end
    end

    local cmd = setmetatable({ diffsplit = literal("diffsplit"), edit = literal("edit") }, { __index = vim.cmd })
    -- The module's other globals are the real ones, also those it sets
    local env = setmetatable(
        { vim = setmetatable({ cmd = cmd }, { __index = vim }) },
        { __index = _G, __newindex = _G }
    )

    package.preload["gitsigns.diffthis"] = function(name)
        local path = vim.api.nvim_get_runtime_file("lua/gitsigns/diffthis.lua", false)[1]
        return setfenv(assert(loadfile(assert(path))), env)(name)
    end
end

return {
    "lewis6991/gitsigns.nvim",
    version = "v1.0.2",
    pin = true,

    config = function()
        harden()
        require("gitsigns").setup({
            signs = {
                add = { text = "+" },
                change = { text = "~" },
                delete = { text = "-" },
                topdelete = { text = "‾" },
                changedelete = { text = "`" },
                untracked = { text = "┆" },
            },

            signs_staged = {
                add = { text = "+" },
                change = { text = "~" },
                delete = { text = "-" },
                topdelete = { text = "‾" },
                changedelete = { text = "`" },
                untracked = { text = "┆" },
            },

            signs_staged_enable = true,
            signcolumn = true, -- Toggle with `:Gitsigns toggle_signs`
            numhl = false, -- Toggle with `:Gitsigns toggle_numhl`
            linehl = true, -- Toggle with `:Gitsigns toggle_linehl`
            word_diff = false, -- Toggle with `:Gitsigns toggle_word_diff`
            watch_gitdir = {
                follow_files = true,
            },

            attach_to_untracked = true,
            current_line_blame = false, -- Toggle with `:Gitsigns toggle_current_line_blame`

            current_line_blame_opts = {
                virt_text = true,
                virt_text_pos = "eol", -- "eol" | "overlay" | "right_align"
                delay = 1000,
                ignore_whitespace = false,
                virt_text_priority = 100,
                use_focus = true,
            },

            current_line_blame_formatter = "<author>, <author_time:%R> - <summary>",
            sign_priority = 6,
            update_debounce = 100,
            status_formatter = nil, -- Use default
            max_file_length = nil, -- Disable if file is longer than this (in lines)
            preview_config = {
                -- Options passed to nvim_open_win
                style = "minimal",
                relative = "cursor",
                row = 0,
                col = 1,
            },
        })
    end,
}
