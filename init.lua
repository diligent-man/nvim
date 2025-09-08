---@type table
local os_ops = require("ext_lua.os_ops")

---@type function
local os_name = os_ops.os_name


if os_name() =="unix" then
    ---@type string
    local LUA_PATH = os.getenv("LUA_PATH")

    if LUA_PATH ~= nil then
        package.path = package.path .. ";" .. LUA_PATH
    end
end

--if os_name() =="win" then
--    ---@type string
--    local LUA_PATH = "C:\\Users\\NDT\\AppData\\Roaming\\Luarocks\\lib\\lua\\5.1\\?.dll"
--
--    if LUA_PATH ~= nil then
--        package.cpath = package.cpath .. ";" .. LUA_PATH
--    end
--end

_G["IS_LEADER_MAP"] = false

require("utils.PluginManager")
require("core")
