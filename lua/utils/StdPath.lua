---@return Notifier
local Notifier = require("utils.Notifier").Notifier

---@return table
local os_ops = require("ext_lua.os_ops")

---@return function
local os_name = os_ops.os_name

---@class StdPath
---@field __notifier Notifier
---@field __paths table
local StdPath = {
    __notifier = Notifier.new(),

    __paths = {
        "state",
        "cache",
        "log",
        "config",
        "data",
        "run",
        "config_dirs",
        "data_dirs",
    },
}

---@field self self
---@field key string
---@return string
StdPath.__index = function(self, key)
    ---@type table
    local _paths = getmetatable(self).__paths

    assert(
        vim.tbl_contains(_paths, key),
        string.format('Attr should be in %s. Get "%s" instead', vim.json.encode(_paths), key)
    )

    if key == "config_dirs" or key == "data_dirs" then
        local prompt = string.format('Additional "%s"', string.gsub(key, "_", " "))

        if os_name() == "win" then
            prompt = prompt .. "in Windows in not applicable"
            error(prompt)
        else
            for _, word in pairs(vim.split(key, "_")) do
                prompt = prompt .. " MUST be changed to " .. string.format('"%s" by stdpath("%s")', word, word)
                break
            end

            getmetatable(self).__notifier:notify(prompt, "WARN")
            key = vim.split(key, "_")[1]
        end
    end
    return vim.fn.stdpath(key)
end

---@return StdPath
function StdPath.new()
    local obj = setmetatable({}, StdPath)
    return obj
end

return {
    StdPath = StdPath,
}
