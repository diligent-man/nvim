--[[
Says whose a workspace folder is. jdtls does not lock it: two editors would write one index, and nobody would notice.
Each editor holds the operating system's lock on a file beside its folder. The system gives it to one of them only and
takes it back when that editor is gone, so the file which stays behind means nothing.
]]

---@class WorkspaceLock
---@field flock fun(fd: integer): boolean lock the open file, without waiting
---@field held table<string, integer> the open file of each folder of this editor, which keeps the lock
local WorkspaceLock = {}

WorkspaceLock.__index = WorkspaceLock

---@param deps {flock: fun(fd: integer): boolean}
---@return WorkspaceLock
function WorkspaceLock.new(deps)
    return setmetatable({ flock = deps.flock, held = {} }, WorkspaceLock)
end

--- Take the folder for this editor
---@param dir string
---@return boolean false only if another editor has it
function WorkspaceLock:claim(dir)
    if self.held[dir] then
        return true
    end

    pcall(vim.fn.mkdir, vim.fs.dirname(dir), "p")
    -- libuv closes it in the programs the editor starts, so jdtls can't keep the lock
    local file = vim.uv.fs_open(dir .. ".lock", "a", 420)

    if not file then
        return true -- a folder which can't be written is for jdtls to report: no other number would be better
    end

    if not self.flock(file) then
        vim.uv.fs_close(file)

        return false
    end

    self.held[dir] = file

    return true
end

return {
    WorkspaceLock = WorkspaceLock,
}
