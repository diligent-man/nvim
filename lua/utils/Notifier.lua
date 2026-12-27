---@return string[] the names of vim.log.levels (TRACE, DEBUG, ...), sorted
local function get_log_levels()
    local levels = vim.tbl_keys(vim.log.levels)
    table.sort(levels)
    return levels
end

---@class Notifier
---@field __opts table
---@field __level string
---@field __log_levels string[]
local Notifier = {
    __opts = {},
    __level = "WARN",
    __log_levels = get_log_levels(),
}

Notifier.__index = Notifier

---@return Notifier
function Notifier.new()
    local obj = setmetatable({}, Notifier)
    return obj
end

---@param msg string
---@param level string: [TRACE| DEBUG| INFO| WARN| ERROR| OFF]. Default: WARN
---@param opts table: Default: {}
---@return void
function Notifier:notify(msg, level, opts)
    assert(msg ~= nil, "Get none msg")

    if level == nil then
        level = self.__level
    else
        level = level:upper()
        assert(
            vim.tbl_contains(self.__log_levels, level),
            string.format("Invalid level. Should be in %s", vim.json.encode(self.__log_levels))
        )
    end

    vim.notify(string.format("%s: %s", level, msg), vim.log.levels[level], opts or self.__opts)
end

return {
    Notifier = Notifier,
}
