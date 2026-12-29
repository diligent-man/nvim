--[[
Names the folder jdtls keeps its data of one project in. One per project root and editor: two projects never share an
index, and a second Neovim on the same project gets a folder of its own.
]]

---@class Workspace
---@field base string the folder which holds them all
---@field lock WorkspaceLock
---@field chosen table<string, string> the folder of each root in this editor
local Workspace = {
    -- a folder name is at most 255 bytes, the digest behind it needs 17
    NAME_BYTES = 40,
    -- more editors on one project than this are a lock which fails for another reason: share then, do not hang
    MAX_NUMBER = 20,
}

Workspace.__index = Workspace

---@param deps {base: string, lock: WorkspaceLock}
---@return Workspace
function Workspace.new(deps)
    return setmetatable({ base = deps.base, lock = deps.lock, chosen = {} }, Workspace)
end

--- The root's own name, for a person who looks into the folder, with plain characters only, and a digest of the whole
--- path, which tells two projects of the same name apart. A number follows if another editor has the folder
---@param root string
---@return string
function Workspace:dir(root)
    if self.chosen[root] then
        return self.chosen[root]
    end

    local name = (vim.fs.basename(root):gsub("[^A-Za-z0-9_.%-]", "_")):sub(1, self.NAME_BYTES)
    local first = vim.fs.joinpath(self.base, name .. "-" .. vim.fn.sha256(root):sub(1, 16))
    local dir, number = first, 1

    while number < self.MAX_NUMBER and not self.lock:claim(dir) do
        number = number + 1
        dir = first .. "-" .. number
    end

    self.chosen[root] = dir

    return dir
end

return {
    Workspace = Workspace,
}
