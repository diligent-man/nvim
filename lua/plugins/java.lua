-- Java: the settings of javaide.nvim (local/javaide.nvim, see its README) and the plugins it uses, which are loaded when
-- it asks for them

-- A .java file, application.yml and application.properties load it. Any other yaml or properties file loads nothing of
-- Java
local configuration_files = "{application,bootstrap}*.{yml,yaml,properties}"

local std_path = require("utils.StdPath").StdPath.new()
local CACHE_HOME = require("utils.constant").CACHE_HOME

local javaide = {
    dir = std_path.config .. "/local/javaide.nvim",

    ft = "java",
    event = { "BufReadPre " .. configuration_files, "BufNewFile " .. configuration_files },
    dependencies = { "mason-org/mason.nvim" },

    -- Neovim's ":LspRestart" and ":LspStart" enable a server by its name. Without this, that is the jdtls of
    -- nvim-lspconfig: beside or instead of ours, with files written into the project, and showing its status with
    -- 'echo "<message>"'
    init = function()
        vim.lsp.config("jdtls", {
            -- "on_dir" is never called, so Neovim starts no client itself: ours is started here
            root_dir = function(bufnr)
                require("javaide").start(bufnr)
            end,
            handlers = {
                ["language/status"] = function(_, result)
                    require("javaide").status(result)
                end,
            },
        })
    end,

    -- Every option with its default; the folders, "install_hint" and "warn" are this config's own
    opts = {
        data_dir = std_path.data,
        cache_dir = CACHE_HOME,
        keys = {
            -- false for no key in a Java file
            run = "<leader>jr",
            test_method = "<leader>jt",
            test_class = "<leader>jT",
            debug_test_method = "<leader>jd",
            debug_test_class = "<leader>jD",
            organize_imports = "<leader>jo",
            extract_variable = "<leader>jv",
            extract_constant = "<leader>jc",
            extract_method = "<leader>jm",
            format = "gbf",
            reload = "<leader>ju",
            -- everywhere, once the plugin is loaded
            goals = "<leader>jg",
            run_window = "<M-2>",
            breakpoint = "<leader>db",
            conditional_breakpoint = "<leader>dB",
            continue = "<leader>dc",
            step_over = "<leader>dn",
            step_into = "<leader>di",
            step_out = "<leader>do",
            terminate = "<leader>dt",
            panel = "<leader>du",
            attach = "<leader>da",
        },
        jdtls = {
            max_heap = "4G",
            jvm_dir = "/usr/lib/jvm",
            format_profile = false, -- or the path of an Eclipse formatter profile named "nvim"
            install_hint = "run scripts/install_jdtls.sh",
        },
        debug = { attach_port = 5005 },
        run_window = { height = 0.3 },
        spring = { enabled = true },
        warn = function(message)
            require("utils.Notifier").Notifier.new():notify(message, "WARN")
        end,
    },
}

return {
    javaide,
    {
        "JavaHello/spring-boot.nvim",
        commit = "9880be48170a21d97444b1eba75853fd3bad33c3",
        pin = true,
        lazy = true,
        dependencies = { "mason-org/mason.nvim" },
    },
    {
        "mfussenegger/nvim-jdtls",
        -- the newest release tag is far behind, so pin the commit
        branch = "master",
        commit = "6e9d953f0b82bccdb834cfde0e893f3119c22592",
        pin = true,
        lazy = true,
        dependencies = { "mason-org/mason.nvim", "saghen/blink.cmp" },
    },
    {
        "mfussenegger/nvim-dap",
        branch = "master",
        commit = "844fb68fb8716fb85e68e133668f4f195ac7aa5f",
        pin = true,
        lazy = true,
        dependencies = {
            {
                "igorlfs/nvim-dap-view",
                version = "v1.4.0",
                commit = "9006e21a7a7fe6e9d9f2543e714f49a829a729d1",
                pin = true,
                lazy = true,
            },
        },
    },
}
