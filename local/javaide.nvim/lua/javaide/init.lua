--[[
javaide.nvim: Java in Neovim on top of nvim-jdtls, nvim-dap and spring-boot.nvim. setup() is all a config calls; the
classes beside this file do the work, and Container.lua wires them together.
]]

-- Lua 5.2's name, which LuaJIT (Lua 5.1) does not have: the plugin does not count on a config to define it
table.unpack = table.unpack or unpack

local Options = require("javaide.Options").Options
local Container = require("javaide.Container")

local options
local support

--- The wired objects, built on first use
---@return JavaSupport
local function get()
    options = options or Options.new():merge()
    support = support or Container.build(options)

    return support
end

---@param given? table the options, see Options.lua
---@return void
local function setup(given)
    local merged, unknown = Options.new():merge(given)
    options, support = merged, nil

    if #unknown > 0 then
        merged.warn("[java] unknown option: " .. table.concat(unknown, ", "))
    end

    local java = get()

    -- first: jdtls needs the commands of spring-boot.nvim when it imports a Spring project
    if merged.spring.enabled then
        java.spring:setup()
    end

    java.activation:setup()
end

--- Start jdtls for a buffer, or attach it to the one of its project
---@param bufnr integer
---@return void
local function start(bufnr)
    get().server:start(bufnr)
end

---@param result table of the server's "language/status"
---@return void
local function status(result)
    get().messages:status(result)
end

--- A click on a button of the Run window's bar, which can only name a function
---@param button integer
---@return void
local function click_run_window(button)
    get().run_window:click(button)
end

return {
    setup = setup,
    get = get,
    start = start,
    status = status,
    click_run_window = click_run_window,
}
