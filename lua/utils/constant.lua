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
