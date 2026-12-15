require("utils.alias")
require("utils.constant")

---@type table
local OPTS = DEFAULT_KEYMAP_OPTS

--- General keys: quit, leave terminal mode, move the cursor with <C-k> / <C-l> and move lines with <A-j> / <A-k>
---@return void
local function set_common_mappings()
    ---@type table
    local mappings = {
        --- Confirm & Autowrite were set to true as default in options
        { { "n", "v" }, "<leader>qq", ":q<CR>", { desc = "Quit" } },
        { { "n", "v" }, "<leader>qa", ":qa<CR>", { desc = "Quit all" } },
        { { "t" }, "<Esc>", "<C-\\><C-n>", { desc = "Exit term mode" } },

        -- <C-h> and <C-j> already move left and down (built-in); give <C-k> and <C-l> the matching moves.
        -- This replaces the built-in <C-l> (redraw and clear search highlight)
        { { "n", "x" }, "<C-k>", "k", { desc = "Move cursor up" } },
        { { "n", "x" }, "<C-l>", "l", { desc = "Move cursor right" } },


        --- Line moving
        { { "n" }, "<A-k>", ":m .-2<CR>==", { desc = "Move line up" } },
        { { "n" }, "<A-j>", ":m +1<CR>==", { desc = "Move line down" } },

        { { "i" }, "<A-k>", "<ESC>:m .-2<CR>==gi", { desc = "Move line up" } },
        { { "i" }, "<A-j>", "<ESC>:m .+1<CR>==gi", { desc = "Move line down" } },

        { { "v" }, "<A-k>", ":m '<-2<CR>gv=gv", { desc = "Move line up" } },
        { { "v" }, "<A-j>", ":m '>+1<CR>gv=gv", { desc = "Move line down" } },
    }

    for _, mapping in pairs(mappings) do
        local modes, lhs, rhs, other = unpack(mapping)
        keymap(modes, lhs, rhs, other, OPTS)
    end
end


--- Unused Alt keys ---
-- Neovim reads an unmapped <A-key> as <Esc> followed by the key, which can run commands by accident, so map
-- them to nothing. Mappings made later (LSP, plugins) still take over. Terminal mode is left alone: the shell
-- uses Alt, e.g. <A-b> and <A-f>.
---@return void
local function disable_unused_alt_keys()
    ---@type table<string, string>
    local key_names = { ["<"] = "lt", ["|"] = "Bar", ["\\"] = "Bslash", [" "] = "Space" }

    for code = 32, 126 do
        -- space and every printable ASCII character
        local char = string.char(code)
        local lhs = "<M-" .. (key_names[char] or char) .. ">"

        for _, mode in ipairs({ "n", "i", "x", "s", "o", "c" }) do
            if next(vim.fn.maparg(lhs, mode, false, true)) == nil then
                keymap(mode, lhs, "<NOP>")
            end
        end
    end
end

set_common_mappings()
-- Keep this last: it skips the keys that are already mapped
disable_unused_alt_keys()
