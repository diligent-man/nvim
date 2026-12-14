--[[
Reference: https://www.youtube.com/playlist?list=PL0EgBggsoPCnZ3a6c0pZuQRMgS_Z8-Fnr
]]
require("utils.alias")

---@type string
local os_name = require("ext_lua.os_ops").os_name()


return {
    "L3MON4D3/LuaSnip",

    version = "v2.*",
    pin = true,

    build = os_name == "unix" and "make install_jsregexp" or nil,
    lazy = true,

    dependencies = {
        "diligent-man/friendly-snippets",
    },

    config = function()
    --require("plugins.luasnip.example_snippets")
        require("plugins.luasnip.keymap")

        ---@type table
        local ls = require("luasnip")

        ls.setup({
            history = true,
            enable_autosnippets = true
        })
    end
}
