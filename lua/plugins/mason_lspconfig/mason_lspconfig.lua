---@type table
local servers = require("plugins.mason_lspconfig.utils.servers").servers

---@type table
local override_capabilities = require("plugins.mason_lspconfig.utils.on_attach").override_capabilities

return {
    "mason-org/mason-lspconfig.nvim",

    branch = "main",
    commit = "5e085efe67fccb13372d54331d849219662a7e93",
    pin = true,

    dependencies = {
        "mason-org/mason.nvim",
        "neovim/nvim-lspconfig",
        "nvim-tree/nvim-web-devicons",
    },

    config = function()
        local mason_registry = require("mason-registry")

        ---@type table
        local ensure_installed = {}
        for server, cfg in pairs(servers) do
            ---@type string | nil
            local install_method = cfg.install_method or nil

            if install_method == nil then
                vim.list_extend(ensure_installed, { string.format("%s@%s", server, cfg.version) })
            elseif install_method == "manual" then
                -- Installed outside Mason: run the server's install script if its command is missing.
                require("plugins.mason_lspconfig.utils.manual_install").ensure_installed(server, cfg)
            else
                -- Refresh first: on a fresh install the registry is empty and get_package() throws.
                mason_registry.refresh(function()
                    local ok, pkg = pcall(mason_registry.get_package, server)
                    if ok and not pkg:is_installed() then
                        vim.cmd(string.format(":MasonInstall %s@%s", server, cfg.version))
                    end
                end)
            end
        end

        require("mason-lspconfig").setup({
            ensure_installed = ensure_installed,
            -- stylua is a formatter: Mason maps it to an "lspconfig" name, but no server config exists for it.
            -- jdtls is started by nvim-jdtls (local/javaide.nvim): a second client of it would answer everything twice
            automatic_enable = { exclude = { "stylua", "jdtls" } },
        })
        ----------------------------------------------------------------------------------------------------------------

        for server, cfg in pairs(servers) do
            -- install_method = "mason" marks plain tools (e.g. stylua, a formatter) that Mason installs
            -- but that are not language servers; enabling them as LSP fails with "cmd: got nil".
            if cfg.install_method ~= "mason" and cfg.enable ~= false then
                override_capabilities(server, cfg.capabilities, cfg.opts)
            end
        end
    end,
}
