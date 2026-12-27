--[[
Knows which projects jdtls has finished importing. The server answers before that, but it has no classpath, main classes
or tests yet.
]]

---@class Readiness
---@field ready table<integer, boolean> per client id
local Readiness = {}

Readiness.__index = Readiness

---@return Readiness
function Readiness.new()
    return setmetatable({ ready = {} }, Readiness)
end

--- Listen for the server's "ServiceReady" status, then hand every status on as before. On the client, not in its
--- config: nvim-jdtls drops statuses once the buffer it started for is gone
---@param client vim.lsp.Client
---@return void
function Readiness:watch(client)
    local show = client.handlers["language/status"]

    client.handlers["language/status"] = function(err, result, ctx, config)
        if result and result.type == "ServiceReady" then
            self.ready[client.id] = true
        end

        if show then
            return show(err, result, ctx, config)
        end
    end
end

---@param bufnr integer
---@return boolean whether the server of this buffer is ready
function Readiness:is_ready(bufnr)
    for _, client in ipairs(vim.lsp.get_clients({ bufnr = bufnr, name = "jdtls" })) do
        if self.ready[client.id] then
            return true
        end
    end

    return false
end

return {
    Readiness = Readiness,
}
