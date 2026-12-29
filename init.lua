-- First of all: no command is built from a name which holds a line break, see core/line_breaks.lua
require("core.line_breaks")

-- Lua 5.2's name, which LuaJIT (Lua 5.1) does not have
table.unpack = table.unpack or unpack

---@type table
local os_ops = require("ext_lua.os_ops")

---@type function
local os_name = os_ops.os_name

if os_name() == "unix" then
    ---@type string
    local LUA_PATH = os.getenv("LUA_PATH")

    if LUA_PATH ~= nil then
        package.path = package.path .. ";" .. LUA_PATH
    end
end

-- The core config (options, keymaps, backups and what is kept out of them) does not depend on the plugins: it also
-- loads when they can't, e.g. an interrupted install or no git for the first one
local loaded, reason = pcall(require, "utils.PluginManager")

if not loaded then
    vim.notify("Plugins not loaded: " .. tostring(reason), vim.log.levels.ERROR)
end

require("core")
