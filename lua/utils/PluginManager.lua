local api = vim.api
local set_hl = api.nvim_set_hl
local fn = vim.fn
local vicmd = vim.cmd
local g = vim.g
local o = vim.opt
local COLORS = require("utils.constant").COLORS

---@type table
local utils = require("utils")

---@type StdPath
local StdPath = require("utils.StdPath").StdPath

---@type function
local set_leader = utils.set_leader

---@class PluginManager
---@field __lazy_path string
---@field __lazy_repo string
local PluginManager = {
    __lazy_path = StdPath.new().data .. "/lazy/lazy.nvim",
    __lazy_repo = "https://github.com/folke/lazy.nvim.git",
}

PluginManager.__index = PluginManager

---@return PluginManager
function PluginManager.new()
    local obj = setmetatable({}, PluginManager)
    return obj
end

---@return void
function PluginManager:pre_init()
    g.loaded_netrw = 1
    g.loaded_netrwPlugin = 1
end

---@return void
function PluginManager:bootstrap()
    set_leader("<Space>", " ", "\\")

    if not (vim.uv or vim.loop).fs_stat(self.__lazy_path) then
        local out = fn.system({
            "git",
            "clone",
            "--filter=blob:none",
            "--branch=stable",
            self.__lazy_repo,
            self.__lazy_path,
        })

        -- An error, not an exit: init.lua catches it and loads the core config, so files can be edited without plugins
        if vim.v.shell_error ~= 0 then
            error("Failed to clone lazy.nvim:\n" .. out, 0)
        end
    end

    o.rtp:prepend(self.__lazy_path)
end

---@return void
function PluginManager:run_setup()
    require("lazy").setup({
        spec = {
            { import = "plugins" },
        },
    })
end

---@return void
function PluginManager:post_init()
    --- Colorscheme ---
    vicmd("syntax on")
    vicmd("syntax enable")
    -- A theme which is not installed (yet) only costs the colours
    local found, reason = pcall(vicmd, "colorscheme dracula_pro_van_helsing_custom")

    if not found then
        vim.notify("No colorscheme: " .. (tostring(reason):match("E%d+:.*") or tostring(reason)), vim.log.levels.WARN)
    end

    --------------------------------------------------------------------------------------------------------------------
    --- Bracket pairs, coloured by rainbow-delimiters (plugins/rainbow_delimiters.lua names these groups) ---
    for depth = 1, 5 do
        set_hl(0, "RainbowBracket" .. depth, { fg = COLORS["bracket_" .. depth] })
    end

    --------------------------------------------------------------------------------------------------------------------
    --- Tab line ---
    set_hl(0, "TabLineSel", { fg = COLORS.azure, underline = true, sp = COLORS.azure, update = true })
    set_hl(0, "TabLine", { underline = true, sp = COLORS.charcoal, update = true })

    --------------------------------------------------------------------------------------------------------------------
    --- NVim Tree ---
    local has_nvim_tree, _ = pcall(require, "nvim-tree")
    if has_nvim_tree then
        set_hl(0, "NvimTreeNormal", { bg = COLORS.charcoal })
        set_hl(0, "NvimTreeRootFolder", { italic = true, bold = true, fg = COLORS.pure_cyan })

        set_hl(0, "NvimTreeOpenedHL", { fg = COLORS.white, bg = COLORS.azure, bold = true })

        set_hl(0, "NvimTreeSymlink", { italic = true })
        set_hl(0, "NvimTreeSymlinkFolderName", { fg = COLORS.lavender, italic = true })

        set_hl(0, "NvimTreeFolderName", { fg = COLORS.sky_blue })
        set_hl(0, "NvimTreeEmptyFolderName", { fg = COLORS.sky_blue })

        set_hl(0, "NvimTreeGitFolderStagedHL", { fg = COLORS.pure_green })
        set_hl(0, "NvimTreeGitFileStagedHL", { fg = COLORS.pure_green })
    end

    --------------------------------------------------------------------------------------------------------------------
    --- Gitsigns ---
    local has_gitsigns, _ = pcall(require, "gitsigns")
    if has_gitsigns then
        set_hl(0, "GitSignsAdd", { fg = COLORS.green, link = "GitSignsAdd", bold = true })
        set_hl(0, "GitSignsChange", { fg = COLORS.yellow, link = "GitSignsChange", bold = true })
        set_hl(0, "GitSignsDelete", { fg = COLORS.red, link = "GitSignsDelete", bold = true })
        set_hl(0, "GitSignsTopDelete", { fg = COLORS.red, link = "GitSignsTopDelete", bold = true })
        set_hl(0, "GitSignsChangeDelete", { fg = COLORS.pure_red, link = "GitSignsChangeDelete", bold = true })
    end

    --------------------------------------------------------------------------------------------------------------------
    --- Lsp Diagnostics ---
    --- Border of floating windows (hover info, signature help, diagnostics float): the purple of the
    --- blink.cmp documentation window. The theme's default is a dark gray that is almost invisible.
    set_hl(0, "FloatBorder", { fg = COLORS.purple })

    --- Line/column numbers in the quickfix list (e.g. the results of gbi, gbr):
    --  Uses the comment color of the PyCharm scheme "Dracula Pro (Van Helsing)".
    set_hl(0, "qfLineNr", { fg = COLORS.slate })

    --- Parts of LSP results (gbr, gbi) in Telescope and in the quickfix list: file, line, column (the code keeps
    --- the normal text color). See mason_lspconfig/utils/result_format.lua.
    set_hl(0, "LspResultFile", { fg = COLORS.sky_blue })
    set_hl(0, "LspResultLine", { fg = COLORS.slate })
    set_hl(0, "LspResultCol", { fg = COLORS.yellow })
    set_hl(0, "qfFileName", { link = "LspResultFile" })

    --- Signs text
    set_hl(0, "DiagnosticSignWarn", { fg = COLORS.yellow })
    set_hl(0, "DiagnosticSignHint", { fg = COLORS.cyan })
    set_hl(0, "DiagnosticSignError", { fg = COLORS.red })
    set_hl(0, "DiagnosticSignInfo", { fg = COLORS.dark_green })

    set_hl(0, "LspInlayHint", { fg = "yellow" }) -- effect ? check when know :)
    set_hl(0, "LspReferenceText", { bg = COLORS.dark_slate })
    set_hl(0, "LspReferenceRead", { bg = COLORS.dark_slate })
    set_hl(0, "LspReferenceWrite", { bg = COLORS.dark_slate })
    set_hl(0, "LspReferenceTarget", { reverse = true, italic = true }) -- effect on show Doc/ Def

    --------------------------------------------------------------------------------------------------------------------
    --- Telescope ---
    --- Ref: https://github.com/nvim-telescope/telescope.nvim/blob/b4da76be54691e854d3e0e02c36b0245f945c2c7/plugin/telescope.lua#L11
    local has_telescope, _ = pcall(require, "telescope")
    if has_telescope then
        set_hl(0, "TelescopePromptBorder", { link = "DraculaRed" })
        set_hl(0, "TelescopeResultsBorder", { link = "DraculaLightGreen" })
        set_hl(0, "TelescopePreviewBorder", { link = "DraculaPink" })

        set_hl(0, "TelescopeMatching", { link = "DraculaPink" })

        set_hl(0, "TelescopePromptCounter", { fg = COLORS.khaki })
        set_hl(0, "TelescopePromptPrefix", { link = "DraculaLightGreen" })

        set_hl(0, "TelescopeSelectionCaret", { fg = COLORS.pure_red })

        --set_hl(0, "TelescopeSelection", {fg = COLORS.pure_red})
        set_hl(0, "TelescopeMultiIcon", { link = "DraculaPink" })
    end

    --------------------------------------------------------------------------------------------------------------------
    --- Blink-cmp ---
    local has_blink_cmp, _ = pcall(require, "blink.cmp")
    if has_blink_cmp then
        set_hl(0, "BlinkCmpMenuBorder", { fg = COLORS.green })
        set_hl(0, "BlinkCmpDocBorder", { fg = COLORS.purple })
        set_hl(0, "BlinkCmpItemIdx", { fg = COLORS.sky_blue })
    end

    --------------------------------------------------------------------------------------------------------------------
    --- Which-keys ---
    local has_which_key = pcall(require, "which-key")
    if has_which_key then
        ---@type table
        local wk = require("which-key")

        -- Border of the popup (win.border in plugins/which_key.lua): the same purple as the other popups
        set_hl(0, "WhichKeyBorder", { fg = COLORS.purple })

        wk.add({
            { "<leader>a", group = "Claude" },
            { "<leader>q", group = "Quit" },
            { "<leader>p", group = "Session" },
            { "<leader>t", group = "Toggle settings" },
            { "<leader>f", group = "Telescope" },
            { "<leader>j", group = "Java" },
            { "<leader>d", group = "Debug" },

            -- Windows --
            { "<leader>w", group = "Windows" },
            { "<leader>wr", group = "Resize" },
            { "<leader>ws", group = "HSplit" },
            { "<leader>wv", group = "VSplit" },

            -- Markview
            { "<leader>M", group = "Markdown" },

            -- NvimTree
            { "<leader>e", group = "Explorer" },
            { "<leader>es", group = "HSplit Open" },
            { "<leader>ev", group = "VSplit Open" },
            { "<leader>efb", group = "Bulky Ops" },
            { "<leader>efn", group = "Filename ops" },

            -- Mason
            { "<leader>ma", group = "Mason" },

            -- Buffer with Lsp capabilities
            { "gb", group = "Buffer" },

            -- Telescope
            { "<leader>fb", group = "Buffer" },
            { "<leader>ff", group = "File" },
            { "<leader>fr", group = "Register" },
            { "<leader>fs", group = "Search" },
            { "<leader>fv", group = "Nvim" },
            { "<leader>fh", group = "Help" },
            { "<leader>fg", group = "Git" },
        })
    end
    --------------------------------------------------------------------------------------------------------------------
end

-- Call PluginManager immediately when import due to bootstraping other plugins
---@type PluginManager
local plugin_manager = PluginManager.new()

plugin_manager:bootstrap()
plugin_manager:pre_init()
plugin_manager:run_setup()
plugin_manager:post_init()
