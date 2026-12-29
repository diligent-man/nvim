--[[
The "/" command menu of the chat input, drawn by blink.cmp instead of Neovim's own popup:
one line per command, "/name  description", with the command's origin at the right.

A SlashMenu is the blink.cmp source. It also makes the parts of the menu's look which
plugins/autocomplete/setup.lua plugs into the shared menu; other buffers keep theirs.
]]

---@class SlashMenu
---@field max_height integer height of the command menu, with its border
---@field other_height integer|nil height of the other menus, known after the first one is drawn
local SlashMenu = {
    max_height = 10, -- 8 commands and the border
}

SlashMenu.__index = SlashMenu

---@param opts? {max_height?: integer}
---@return SlashMenu
function SlashMenu.new(opts)
    return setmetatable(vim.tbl_extend("force", {}, opts or {}), SlashMenu)
end

--- Whether the cursor is in a command being typed: "/..." at the start of the chat input
---@return boolean
function SlashMenu:active()
    if vim.bo.filetype ~= "AgenticInput" then
        return false
    end

    local row, col = table.unpack(vim.api.nvim_win_get_cursor(0))
    return row == 1 and vim.api.nvim_get_current_line():sub(1, col):match("^/%S*$") ~= nil
end

--- The agent marks the origin in the description: "(plugin) text" or "text (user)"
---@param description string
---@return string description without the mark
---@return string tag the origin, "" when unknown
function SlashMenu:split_tag(description)
    local text = vim.trim((description:gsub("%s+", " ")))
    local tag, rest = text:match("^%(([^()]+)%) (.*)$")

    if tag then
        return rest, tag
    end

    rest, tag = text:match("^(.-) %(([%w_%- ]+)%)$")

    if tag == "user" or tag == "project" then
        return rest, tag
    end
    return text, ""
end

---@param text string
---@param width integer display cells
---@return string text cut to the width, with "…" when something is missing
function SlashMenu:fit(text, width)
    if vim.fn.strdisplaywidth(text) <= width then
        return text
    end

    local chars = math.min(vim.fn.strchars(text), width)

    while chars > 0 and vim.fn.strdisplaywidth(vim.fn.strcharpart(text, 0, chars)) >= width do
        chars = chars - 1
    end
    return width > 0 and vim.fn.strcharpart(text, 0, chars) .. "…" or ""
end

-- The blink.cmp source -------------------------------------------------------------------------

---@return boolean
function SlashMenu:enabled()
    return self:active()
end

---@return string[]
function SlashMenu:get_trigger_characters()
    return { "/" }
end

---@param context table blink.cmp.Context
---@param callback fun(response: table)
function SlashMenu:get_completions(context, callback)
    local items = {}

    if self:active() then
        local row, col = table.unpack(context.cursor)

        for index, command in ipairs(require("agentic.states").getSlashCommands()) do
            local description, tag = self:split_tag(command.menu or "")

            table.insert(items, {
                label = command.word,
                sortText = string.format("%05d", index), -- the agent's order
                -- not a function: blink would add "()"
                kind = require("blink.cmp.types").CompletionItemKind.Text,
                slash = { description = description, tag = tag },
                -- All that follows the "/": names may hold ":", which ends a keyword
                textEdit = {
                    newText = command.word,
                    range = {
                        start = { line = row - 1, character = 1 },
                        ["end"] = { line = row - 1, character = col },
                    },
                },
            })
        end
    end

    callback({ items = items, is_incomplete_forward = false, is_incomplete_backward = false })
end

-- The look of the shared menu -------------------------------------------------------------------

--- The one component of a row: the whole line
---@return table blink.cmp.DrawComponent
function SlashMenu:component()
    return {
        ellipsis = false,

        text = function(ctx)
            -- the input's width, less the border and the padding
            local width = vim.api.nvim_win_get_width(0) - 4
            local slash = ctx.item.slash
            local name = "/" .. ctx.label
            local tag = self:fit(slash.tag, math.floor(width / 4))
            local room = width - vim.fn.strdisplaywidth(name) - vim.fn.strdisplaywidth(tag) - 4
            local left = name .. "  " .. self:fit(slash.description, math.max(room, 0))
            local gap = math.max(width - vim.fn.strdisplaywidth(left) - vim.fn.strdisplaywidth(tag), 1)

            ctx.slash_tag = tag
            ctx.slash_line = left .. string.rep(" ", gap) .. tag
            return ctx.slash_line
        end,

        highlight = function(ctx)
            local name_end = #ctx.label + 1
            local tag_start = #ctx.slash_line - #ctx.slash_tag
            local highlights = {
                { 0, name_end, group = "BlinkCmpLabel" },
                { name_end, tag_start, group = "Comment" },
                { tag_start, #ctx.slash_line, group = "NonText" },
            }

            for _, index in ipairs(ctx.label_matched_indices) do
                table.insert(highlights, { index + 1, index + 2, group = "BlinkCmpLabelMatch" })
            end
            return highlights
        end,
    }
end

--- Chooses the columns and the size of the shared menu for what is about to be drawn
---@param columns table the columns of every other menu
---@return fun(context: table): table
function SlashMenu:columns(columns)
    return function(_)
        local active = self:active()
        local menu = require("blink.cmp.config").completion.menu

        self.other_height = self.other_height or menu.max_height
        menu.max_height = active and self.max_height or self.other_height
        require("blink.cmp.completion.windows.menu").win.config.max_height = menu.max_height
        -- "kind_icon" is not among the columns of the command menu
        menu.draw.align_to = active and "none" or "kind_icon"

        return active and { { "agentic_slash" } } or columns
    end
end

---@return string[] above the input first for the command menu
function SlashMenu:direction_priority()
    return self:active() and { "n", "s" } or { "s", "n" }
end

return {
    SlashMenu = SlashMenu,
    new = SlashMenu.new, -- blink.cmp makes its source with the module's new()
}
