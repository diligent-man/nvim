--[[
Shows the 5-hour and weekly Claude quota in the chat header.

The adapter reports them through `quota/status`, which agentic.nvim does not
handle, so this overrides the private `ACPClient:_handle_notification` and calls
the private `_build_default_header` and `_send_request`. Re-check all three when
moving the pinned commit.
]]
---@type table
local ACPClient = require("agentic.acp.acp_client")

---@type table
local AgentInstance = require("agentic.acp.agent_instance")

---@type table
local Config = require("agentic.config")

---@type table
local WidgetRegistry = require("agentic.ui.widget_registry")

---@type table
local WindowDecoration = require("agentic.ui.window_decoration")

---@class UsageQuotaChecker
---@field private summary string|nil  e.g. "5h 49%% · wk 87%%", nil until known
local UsageQuotaChecker = {
    LABELS = { five_hour = "5h", seven_day = "wk" },
}

UsageQuotaChecker.__index = UsageQuotaChecker

---@return UsageQuotaChecker
function UsageQuotaChecker.new()
    local obj = setmetatable({}, UsageQuotaChecker)
    return obj
end

--- Starts listening for the quota the adapter pushes. Call once, before setup
function UsageQuotaChecker:install()
    local checker = self
    local handle_notification = ACPClient._handle_notification

    ACPClient._handle_notification = function(client, message_id, method, params)
        if method == "quota/status_update" then
            vim.schedule(function()
                checker:update(params or {})
            end)
            return
        end
        return handle_notification(client, message_id, method, params)
    end
end

--- The adapter only pushes after a prompt, so ask once when a session opens
function UsageQuotaChecker:fetch()
    local client = AgentInstance.get_instance(Config.provider)
    if not client then
        return
    end
    client:_send_request("quota/status", vim.empty_dict(), function(result)
        if result then
            vim.schedule(function()
                self:update(result)
            end)
        end
    end)
end

---@param value any
---@return table # the value if it is a table, else an empty one
local function as_table(value)
    return type(value) == "table" and value or {}
end

--- The status comes from the adapter: anything of an unexpected type is left out
---@param status any  `{ pools = { { poolId, meters = { { meterId, usedPercent } } } } }`
function UsageQuotaChecker:update(status)
    local parts = {}
    for _, pool in ipairs(as_table(as_table(status).pools)) do
        for _, meter in ipairs(as_table(as_table(pool).poolId == "plan" and pool.meters)) do
            local label = self.LABELS[as_table(meter).meterId]
            if label and type(meter.usedPercent) == "number" then
                -- "%%%%" leaves "%%" in the text, which the winbar draws as "%"
                table.insert(parts, string.format("%s %.0f%%%%", label, meter.usedPercent))
            end
        end
    end

    self.summary = #parts > 0 and table.concat(parts, " · ") or nil
    self:refresh_headers()
end

function UsageQuotaChecker:refresh_headers()
    for bufnr in pairs(WidgetRegistry.all_bufnrs()) do
        WidgetRegistry.get(bufnr):schedule_header_refresh()
    end
end

--- The default chat header with the quota put right after the title, so a
--- narrow sidebar cuts off the tail (`%<`) and not the percentages
---@return string
function UsageQuotaChecker:header(parts, session_state)
    -- The winbar is a 'statusline' string and the model and mode names come from the agent: keep their "%" literal
    local header = WindowDecoration._build_default_header("chat", parts, session_state):gsub("%%", "%%%%")
    if not self.summary then
        return header
    end
    -- The title heads the escaped header, so it is cut off at its escaped length
    local title = parts.title:gsub("%%", "%%%%")
    return title .. " | " .. self.summary .. "%<" .. header:sub(#title + 1)
end

return {
    UsageQuotaChecker = UsageQuotaChecker,
}
