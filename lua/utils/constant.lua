-- Global constants shared across the config (loaded with require("utils.constant"))

---@type number
---@usage Maximum number of backup files kept per file; older ones are removed (see core/autocmd.lua).
MAX_NUM_BAK_FILES = 5

---@type number
---@usage 'scrolloff' as a fraction of the window height (@see utils/scrolling.lua).
SCROLLOFF_PERCENT = 0.2

---@type number
---@usage 'sidescrolloff' as a fraction of the window width (@see utils/scrolling.lua).
SIDESCROLLOFF_PERCENT = 0.15

---@type table
---@usage Keymap options for terminal-mode mappings. Currently unused.
TERM_OPTS = { silent = true }

---@type table
---@usage Default options for keymaps: non-recursive and no command echo.
DEFAULT_KEYMAP_OPTS = { noremap = true, silent = true }

---@type boolean
---@usage Whether the dashboard shows the week header (days of the week) instead of the plain one (see plugins/dashboard/dashboard.lua).
WEEK_HEADER = false

---@type number
---@usage Layout of the completion menu columns. Currently unused.
CMP_COLUMN_TYPE = 0


---@type table<string, string>
---@usage Hex colors of the highlight overrides in utils/PluginManager.lua, as COLORS.<name>. The first group is the
---Dracula Pro palette; "lavender" is one digit off "purple" (#9580F9 vs #9580FF) and kept as it was.
COLORS = {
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
    sky_blue = "#02AEFF",   -- folder names, completion item index
    azure = "#0B94FC",      -- opened file in the file tree
    dark_green = "#2C763B", -- diagnostic info
    slate = "#708CA9",      -- comment color of the PyCharm scheme (quickfix line numbers)
    dark_slate = "#414D58", -- line numbers, background of LSP references
    khaki = "#AFAF85",      -- telescope prompt counter
    charcoal = "#2B2D30",   -- file tree background
    lavender = "#9580F9",   -- symlinked folder names in the file tree
}
