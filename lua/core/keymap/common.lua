local set_mappings = require("utils.keymap").set_mappings

-- ":m" raises an error past the first or last line, which in insert mode also leaves it there. So the lines go a count
-- of lines, but no further than that. They are the cursor's and, in visual mode, those up to the other end of the
-- selection ("v" is the cursor elsewhere). A closed fold moves as a whole
---@param up boolean
---@param move string  keys which move the lines; "%d" in them is the line to put them behind
---@param reindent string  keys which then indent them again
---@param rest? string  keys after that
---@param distance? number  nil: the count of the mapping
---@return function for an expression mapping
local function move_lines(up, move, reindent, rest, distance)
    return function()
        local top = math.min(vim.fn.line("."), vim.fn.line("v"))
        local bottom = math.max(vim.fn.line("."), vim.fn.line("v"))
        local fold_start, fold_end = vim.fn.foldclosed(top), vim.fn.foldclosedend(bottom)
        top = fold_start == -1 and top or fold_start
        bottom = fold_end == -1 and bottom or fold_end

        local room = up and top - 1 or vim.fn.line("$") - bottom
        local by = math.min(distance or vim.v.count1, room)

        if by == 0 then
            return "<Cmd><CR>" -- does nothing but take the count, which would else go to the next command
        end
        -- Without an indent rule "=" indents as for C, which would strip the indentation of e.g. a text file
        local indents = vim.bo.indentexpr ~= "" or vim.bo.cindent or vim.bo.lisp
        return string.format(move, up and top - by - 1 or bottom + by) .. (indents and reindent or "") .. (rest or "")
    end
end

--- General keys: quit, leave terminal mode, move the cursor with <C-k> / <C-l> and move lines with <A-j> / <A-k>
---@return void
local function set_common_mappings()
    ---@type table
    local mappings = {
        --- Confirm & Autowrite were set to true as default in options
        -- <Cmd>: in visual mode ":" would prefill the range '<,'>, which :q refuses
        { { "n", "v" }, "<leader>qq", "<Cmd>q<CR>", { desc = "Quit" } },
        { { "n", "v" }, "<leader>qa", "<Cmd>qa<CR>", { desc = "Quit all" } },
        { { "t" }, "<Esc>", "<C-\\><C-n>", { desc = "Exit term mode" } },

        -- <C-h> and <C-j> already move left and down (built-in); give <C-k> and <C-l> the matching moves.
        -- This replaces the built-in <C-l> (redraw and clear search highlight)
        { { "n", "x" }, "<C-k>", "k", { desc = "Move cursor up" } },
        { { "n", "x" }, "<C-l>", "l", { desc = "Move cursor right" } },

        --- Line moving
        -- <C-u> takes out the range which ":" makes of a count: it is the distance, not the number of lines to move
        { { "n" }, "<A-k>", move_lines(true, ":<C-u>m %d<CR>", "=="), { expr = true, desc = "Move line up" } },
        { { "n" }, "<A-j>", move_lines(false, ":<C-u>m %d<CR>", "=="), { expr = true, desc = "Move line down" } },

        -- Always one line: v:count is left over from the command which started the insert ("2i"). The address is
        -- relative, as <ESC> then repeats the text and moves the cursor
        {
            { "i" },
            "<A-k>",
            move_lines(true, "<ESC>:m .-2<CR>", "==", "gi", 1),
            { expr = true, desc = "Move line up" },
        },
        {
            { "i" },
            "<A-j>",
            move_lines(false, "<ESC>:m .+1<CR>", "==", "gi", 1),
            { expr = true, desc = "Move line down" },
        },

        { { "v" }, "<A-k>", move_lines(true, ":<C-u>'<,'>m %d<CR>gv", "=gv"), { expr = true, desc = "Move line up" } },
        {
            { "v" },
            "<A-j>",
            move_lines(false, ":<C-u>'<,'>m %d<CR>gv", "=gv"),
            { expr = true, desc = "Move line down" },
        },
    }

    set_mappings(mappings)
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
                vim.keymap.set(mode, lhs, "<NOP>")
            end
        end
    end
end

set_common_mappings()
-- Keep this last: it skips the keys that are already mapped
disable_unused_alt_keys()
