---@type function
local set_mappings = require("utils.keymap").set_mappings

---@type Notifier
local Notifier = require("utils.Notifier").Notifier

---@type Notifier
local notifier = Notifier.new()

---@param leader string
---@param new_leader_val string
---@param new_local_leader_val string
---@return void
local function set_leader(leader, new_leader_val, new_local_leader_val)
    leader = leader or "<Space>"
    new_leader_val = new_leader_val or " "
    new_local_leader_val = new_local_leader_val or "\\"

    -- reset mapleader
    set_mappings({ { "", leader, "<Nop>" } })

    -- set new val
    vim.g.mapleader = new_leader_val
    vim.g.maplocalleader = new_local_leader_val
end

---@return string 'titlestring' value: "host (system-version) --- " and the full path of the current file
local function make_title_str()
    ---@type table
    local sys_info = vim.uv.os_uname()

    ---@type string|nil only Ubuntu's version string has the "~" part
    local version = sys_info["version"]:match("~([0-9a-zAZ].*-%a*)")

    ---@type string
    local prefix =
        string.format("%s (%s%s)", vim.uv.os_gethostname(), sys_info["sysname"], version and "-" .. version or "")

    -- 'titlestring' has the format of 'statusline', so a path pasted into it would be evaluated ("%{...}" in a
    -- file name would run code). Name the file with the "%F" item instead, which also follows buffer switches.
    return (prefix:gsub("%%", "%%%%")) .. " --- %F"
end

---@return string
local function get_curr_buf_fpath()
    return vim.api.nvim_buf_get_name(0)
end

---@param arg string
---@return void
local function open_help_next_tab(arg)
    -- Priority: Nvim user-defined cmd called > Directly called
    local topic = arg.args or arg or ""

    if topic:len() == 0 then
        notifier:notify("Get empty topic for help redirect to help.txt", "WARN", { "open_help_next_tab" })
    end

    vim.cmd("tab help " .. topic)
end

return {
    set_leader = set_leader,
    make_title_str = make_title_str,
    get_curr_buf_fpath = get_curr_buf_fpath,
    open_help_next_tab = open_help_next_tab,
}
