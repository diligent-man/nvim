-- Constants shared across the config: local COLORS = require("utils.constant").COLORS

---@type number
---@usage Maximum number of backup files kept per file; older ones are removed (see core/autocmd.lua).
local MAX_NUM_BAK_FILES = 5

---@type number
---@usage 'scrolloff' as a fraction of the window height (@see utils/scrolling.lua).
local SCROLLOFF_PERCENT = 0.2

---@type number
---@usage 'sidescrolloff' as a fraction of the window width (@see utils/scrolling.lua).
local SIDESCROLLOFF_PERCENT = 0.15

---@type table
---@usage Default options for keymaps: non-recursive and no command echo (applied by utils/keymap.lua).
local DEFAULT_KEYMAP_OPTS = { noremap = true, silent = true }

---@type boolean
---@usage Whether the dashboard shows the week header (days of the week) instead of the plain one (see plugins/dashboard/dashboard.lua).
local WEEK_HEADER = false

---@type table<string, string>
---@usage Hex colors of the highlight overrides in utils/PluginManager.lua, as COLORS.<name>. The first group is the
---Dracula Pro palette; "lavender" is one digit off "purple" (#9580F9 vs #9580FF) and kept as it was.
local COLORS = {
    -- Dracula Pro palette
    red = "#FF9580",
    yellow = "#FFFF80",
    green = "#8AFF80",
    cyan = "#80FFEA",
    purple = "#9580FF",

    -- Pure RGB
    pure_red = "#FF0000",
    pure_green = "#00FF00",
    pure_cyan = "#00FFFF",
    white = "#FFFFFF",

    -- Others
    sky_blue = "#02AEFF", -- folder names, completion item index
    azure = "#0B94FC", -- opened file in the file tree
    dark_green = "#2C763B", -- diagnostic info
    slate = "#708CA9", -- comment color of the PyCharm scheme (quickfix line numbers)
    dark_slate = "#414D58", -- line numbers, background of LSP references
    khaki = "#AFAF85", -- telescope prompt counter
    charcoal = "#2B2D30", -- file tree background
    lavender = "#9580F9", -- symlinked folder names in the file tree

    -- Bracket pairs by depth: the defaults of IntelliJ's Rainbow Brackets, after which the colours start again
    bracket_1 = "#E8BA36",
    bracket_2 = "#54A857",
    bracket_3 = "#359FF4",
    bracket_4 = "#6E7ED9",
    bracket_5 = "#179387",
}

---@type string
---@usage Folder of the tools installed for this config (utils/path.lua, AcpInstaller): ~/.local/bin, on Windows
---%USERPROFILE%\.local\bin, with backslashes as in the entries of its PATH.
local LOCAL_BIN = vim.fn.expand("~/.local/bin")

if vim.fn.has("win32") == 1 then
    LOCAL_BIN = (LOCAL_BIN:gsub("/", "\\"))
end

---@type string
---@usage Folder for the cached data of programs, which is not Neovim's own (stdpath("cache") is its folder in this
---one): $XDG_CACHE_HOME, else ~/.cache. jdtls keeps its data of each project below it (plugins/java.lua)
local CACHE_HOME = vim.env.XDG_CACHE_HOME or vim.fs.joinpath(vim.uv.os_homedir(), ".cache")

return {
    CACHE_HOME = CACHE_HOME,
    LOCAL_BIN = LOCAL_BIN,
    MAX_NUM_BAK_FILES = MAX_NUM_BAK_FILES,
    SCROLLOFF_PERCENT = SCROLLOFF_PERCENT,
    SIDESCROLLOFF_PERCENT = SIDESCROLLOFF_PERCENT,
    DEFAULT_KEYMAP_OPTS = DEFAULT_KEYMAP_OPTS,
    WEEK_HEADER = WEEK_HEADER,
    COLORS = COLORS,
}
