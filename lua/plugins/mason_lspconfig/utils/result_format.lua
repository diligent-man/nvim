--[[
  Colors for the parts of an LSP result (references, implementations): file name, line, column and code.
  The same scheme is used by Telescope's results and by the built-in quickfix list, which is the
  fallback when Telescope is not available (see pickers.lua).

  Highlight groups (colors are set in utils/PluginManager.lua):
      LspResultFile  file name
      LspResultLine  line number
      LspResultCol   column
  The code text keeps the normal text color.
]]


-- Telescope: the default entry maker of references / implementations prints "file:line:col:code" in one
-- color; this one prints the same text and colors each part.
---@param opts? table
---@return function entry_maker
local function telescope_entry_maker(opts)
    opts = opts or {}

    local make_entry = require("telescope.make_entry")
    local utils = require("telescope.utils")
    local default_maker = make_entry.gen_from_quickfix(opts)

    ---@param item table
    ---@return table | nil
    return function(item)
        local entry = default_maker(item)
        if not entry then
            return entry
        end

        entry.display = function(e)
            local file = utils.transform_path(opts, e.filename)
            local line = tostring(e.lnum)
            local col = tostring(e.col)

            local text = e.text
            if opts.trim_text then
                text = vim.trim(text)
            end
            text = text:gsub(".* | ", "")

            -- 0-based byte offsets, end exclusive
            local line_start = #file + 1
            local col_start = line_start + #line + 1
            local display = file .. ":" .. line .. ":" .. col .. ":" .. text

            return display, {
                { { 0, #file }, "LspResultFile" },
                { { line_start, line_start + #line }, "LspResultLine" },
                { { col_start, col_start + #col }, "LspResultCol" },
            }
        end

        return entry
    end
end


-- Quickfix / location list lines look like "file.java|18 col 18-50| code".
-- Neovim's syntax colors "18 col 18-50" as one piece (qfLineNr); split out the line number and the column.
---@return void
local function setup_quickfix_syntax()
    -- Runs on "Syntax" and is deferred: the syntax file is loaded by an autocmd defined after this one, and it
    -- clears everything defined before it.
    vim.api.nvim_create_autocmd("Syntax", {
        group = vim.api.nvim_create_augroup("QuickfixResultColors", { clear = true }),
        pattern = "qf",
        callback = function(args)
            vim.schedule(function()
                if not vim.api.nvim_buf_is_valid(args.buf) or vim.bo[args.buf].syntax ~= "qf" then
                    return
                end
                vim.api.nvim_buf_call(args.buf, function()
                    vim.cmd([[
                        syntax match LspResultLine /\(|\)\@<=\d\+/ contained containedin=qfLineNr
                        syntax match LspResultCol  /\(\<col \)\@<=[0-9-]\+/ contained containedin=qfLineNr
                    ]])
                end)
            end)
        end,
    })
end


return {
    telescope_entry_maker = telescope_entry_maker,
    setup_quickfix_syntax = setup_quickfix_syntax,
}
