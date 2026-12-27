--[[
Names the folder jdtls keeps its data of one project in. One per project root: two projects never share an index, and
two editors on different projects do not lock each other out.
]]

---@class Workspace
---@field base string the folder which holds them all
local Workspace = {
    -- a folder name is at most 255 bytes, the digest behind it needs 17
    NAME_BYTES = 40,
}

Workspace.__index = Workspace

---@param deps {base: string}
---@return Workspace
function Workspace.new(deps)
    return setmetatable({ base = deps.base }, Workspace)
end

--- The root's own name, for a person who looks into the folder, with plain characters only, and a digest of the whole
--- path, which tells two projects of the same name apart
---@param root string
---@return string
function Workspace:dir(root)
    local name = (vim.fs.basename(root):gsub("[^A-Za-z0-9_.%-]", "_")):sub(1, self.NAME_BYTES)

    return vim.fs.joinpath(self.base, name .. "-" .. vim.fn.sha256(root):sub(1, 16))
end

return {
    Workspace = Workspace,
}
