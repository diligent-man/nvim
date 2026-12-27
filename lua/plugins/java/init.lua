-- Java: jdtls started by nvim-jdtls, one server per project. The classes beside this file do the work; Container.lua
-- wires them together
return {
    "mfussenegger/nvim-jdtls",

    -- the newest release tag is far behind, so pin the commit
    branch = "master",
    commit = "6e9d953f0b82bccdb834cfde0e893f3119c22592",
    pin = true,

    ft = "java",
    dependencies = { "mason-org/mason.nvim", "saghen/blink.cmp" },

    config = function()
        require("plugins.java.Container").get().server:setup()
    end,
}
