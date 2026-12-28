--[[
Says whose a workspace folder is. jdtls does not lock it: two editors would write one index, and nobody would notice.
A file beside the folder holds the process id of the Neovim which has it. It is never removed: an editor which is gone
holds nothing.
]]

---@class WorkspaceLock
local WorkspaceLock = {}

WorkspaceLock.__index = WorkspaceLock

---@return WorkspaceLock
function WorkspaceLock.new()
    return setmetatable({}, WorkspaceLock)
end

--- Another program may have got the number of an editor which is gone, so the name counts too
---@param pid integer
---@return boolean whether a Neovim runs under this number
function WorkspaceLock:is_editor(pid)
    local found, process = pcall(vim.api.nvim_get_proc, pid)
    local own = vim.api.nvim_get_proc(vim.uv.os_getpid())

    return found and type(process) == "table" and process.name == own.name
end

---@param path string
---@param mode string "wx" fails if the file exists: of two editors which come at once, one gets it
---@return boolean
function WorkspaceLock:write(path, mode)
    local file = vim.uv.fs_open(path, mode, 420)

    if not file then
        return false
    end

    vim.uv.fs_write(file, tostring(vim.uv.os_getpid()))
    vim.uv.fs_close(file)

    return true
end

--- Take the folder for this editor
---@param dir string
---@return boolean false only if another editor has it
function WorkspaceLock:claim(dir)
    local path = dir .. ".lock"
    pcall(vim.fn.mkdir, vim.fs.dirname(path), "p")

    if self:write(path, "wx") then
        return true
    end

    local read, lines = pcall(vim.fn.readfile, path, "", 1)
    local holder = read and tonumber(lines[1])

    if holder and holder ~= vim.uv.os_getpid() and self:is_editor(holder) then
        return false
    end

    -- a folder which can't be written is for jdtls to report: no other number would be better
    self:write(path, "w")

    return true
end

return {
    WorkspaceLock = WorkspaceLock,
}
