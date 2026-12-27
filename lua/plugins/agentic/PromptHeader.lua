--[[
Adds the model and effort keys to the prompt header, next to the plugin's own
send and mode hints.

It calls the private `_build_default_header`. Re-check it when moving the
pinned commit.
]]
---@type table
local Config = require("agentic.config")

---@type table
local WindowDecoration = require("agentic.ui.window_decoration")

---@class PromptHeader
local PromptHeader = {
    -- The hints added after the plugin's own: a label and its name in `Config.keymaps.widget`
    HINTS = {
        { label = "model", action = "switch_model" },
        { label = "effort", action = "change_thought_level" },
    },
}

PromptHeader.__index = PromptHeader

---@return PromptHeader
function PromptHeader.new()
    local obj = setmetatable({}, PromptHeader)
    return obj
end

--- The key bound in `mode`, or nil. As in agentic.nvim, a plain string is a normal mode key
---@param value string|table
---@param mode string
---@return string|nil
function PromptHeader:key_for(value, mode)
    for _, entry in ipairs(type(value) == "table" and value or { value }) do
        local lhs, modes = entry, "n"
        if type(entry) == "table" then
            lhs, modes = entry[1], entry.mode or "n"
        end
        if vim.tbl_contains(type(modes) == "table" and modes or { modes }, mode) then
            return lhs
        end
    end
end

--- "submit:" -> "send:" and "change mode:" -> "mode:", so that all the hints fit in the sidebar.
--- `parts` is the plugin's own table, so this changes a copy
---@param parts table
---@return table
function PromptHeader:shorten(parts)
    return vim.tbl_extend("force", parts, {
        suffix = parts.suffix and parts.suffix:gsub("submit:", "send:"):gsub("change mode:", "mode:"),
    })
end

--- The default prompt header, followed by the hints for the keys bound in the current mode
---@return string
function PromptHeader:header(parts, session_state)
    local header = WindowDecoration._build_default_header("input", self:shorten(parts), session_state)

    local mode = vim.api.nvim_get_mode().mode:sub(1, 1)
    for _, hint in ipairs(self.HINTS) do
        local key = self:key_for(Config.keymaps.widget[hint.action], mode)
        if key then
            header = string.format("%s | %s: %s", header, hint.label, key)
        end
    end
    return header
end

return {
    PromptHeader = PromptHeader,
}
