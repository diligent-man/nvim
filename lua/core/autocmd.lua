local cr_aucmd = vim.api.nvim_create_autocmd
local cr_augroup = vim.api.nvim_create_augroup
local fn = vim.fn
---@type StdPath
local std_path = require("utils.StdPath").StdPath.new()
local uv = vim.uv
local o = vim.opt
local wo = vim.wo
local MAX_NUM_BAK_FILES = require("utils.constant").MAX_NUM_BAK_FILES

---@type table
local utils = require("utils")

---@type function
local encode_path = require("utils.path").encode_path

---@type function
local open_help_next_tab = utils.open_help_next_tab

--[[
Vim apis for autocmd
    vim.api.nvim_create_augroup, nvim_create_autocmd
    nvim_get_autocmds, nvim_exec_autocmds
    nvim_del_augroup_by_name, nvim_del_autocmd, nvim_clear_autocmds
]]

-- Sample autocmd. Add 1 space before bracket to reactivate code block
--[[
cr_aucmd(
        {'BufEnter'},
        {
            pattern = {"*"},
            callback = function(e)
                print(string.format('event fired: %s', vim.inspect(e)))
            end
        }
)
--]]

------------------------------------------------------------------------------------------------------------------------
-- Text highlighting ---
------------------------------------------------------------------------------------------------------------------------
cr_aucmd({ "TextYankPost" }, {
    desc = "Highlight yanked text",
    group = cr_augroup("YankHighlight", { clear = true }),
    callback = function()
        -- hl_op is the new name of on_yank, which Neovim 0.12 only has
        local highlight = vim.hl.hl_op or vim.hl.on_yank
        highlight({
            higroup = "IncSearch",
            timeout = 200,
        })
    end,
})

------------------------------------------------------------------------------------------------------------------------
--- Terminal ---
------------------------------------------------------------------------------------------------------------------------

-- Neovim's own handler of "term://" buffers (":edit term://...", a restored session) passes the folder in the name to
-- expand(), which runs the backticks in a folder's name. The same handler, taking the folder literally
local terminal_group = cr_augroup("nvim.terminal", { clear = false }) -- Neovim's group
vim.api.nvim_clear_autocmds({ group = terminal_group, event = "BufReadCmd" })

cr_aucmd("BufReadCmd", {
    group = terminal_group,
    pattern = "term://*",
    nested = true,
    desc = "Treat term:// buffers as terminal buffers",
    callback = function(args)
        if vim.b[args.buf].term_title then
            return
        end

        -- "term://{folder}//{pid}:{command}": the patterns are Neovim's
        local folder = fn.matchlist(args.match, [[\c\mterm://\(.\{-}\)//]])[2] or ""
        local command = fn.matchstr(args.match, [[\c\mterm://\%(.\{-}//\%(\d\+:\)\?\)\?\zs.*]])

        fn.jobstart(command, {
            term = true,
            cwd = folder ~= "" and vim.fs.normalize(folder, { expand_env = false }) or nil, -- "~" only
        })
    end,
})

cr_aucmd("TermOpen", {
    command = "setlocal listchars= nonumber norelativenumber nocursorline",
})

-- Enter insert mode in a new terminal. Not while a session is loaded: its terminal opens beside a file window, which
-- would get the mode, and the keys meant as commands would be typed into the file. At once, so that keys which already
-- wait, as of a paste or a macro, go to the terminal. A terminal started in a hidden buffer, as a debugger does with
-- nvim_buf_call, is current in a window of Neovim's own for that moment only: the cursor is not in it. Where such a call
-- goes to a window which shows the buffer, the mode is taken back afterwards
cr_aucmd("TermOpen", {
    callback = function(args)
        if
            vim.g.SessionLoad == 1
            or args.buf ~= vim.api.nvim_get_current_buf()
            or vim.fn.win_gettype() == "autocmd"
        then
            return
        end

        local was_typing = vim.fn.mode():find("^[it]") ~= nil
        vim.cmd.startinsert()

        vim.schedule(function()
            if not was_typing and args.buf ~= vim.api.nvim_get_current_buf() then
                vim.cmd.stopinsert()
            end
        end)
    end,
})

------------------------------------------------------------------------------------------------------------------------
--- Backup file ---
---------------------------------------------------------------------------------------------------------------------------
-- Every save keeps the previous content as "<full path, "/" written as "%">.<YYYYmmdd-HHMMSS-microseconds>.bak" in
-- BACKUP_ROOT (Neovim builds that name for a 'backupdir' ending in "//"). The timestamp sorts by age and is fine
-- enough that a second save does not overwrite the backup of the first. Only the newest MAX_NUM_BAK_FILES backups of
-- a file are kept, and none twice in a row: saves which change nothing do not push an older version out.
-- 'backupskip' (core/options/global.lua) excludes secrets.
-- Neovim appends the extension to the whole file name. Where that is too long for the file system, the copy is made
-- here, under a shortened name, and Neovim writes this file without a backup of its own.

---@type string
local BACKUP_ROOT = std_path.data .. "/backup"

---@type number longest file name the file system accepts, in bytes
local MAX_FNAME_BYTES = 255

---The start of the name, as long as fits, without cutting a character in two
---@param name string
---@param max number bytes
---@return string
local function shorten(name, max)
    if #name <= max then
        return name
    end
    return name:sub(1, max + vim.str_utf_start(name, max + 1))
end

---@param path string full path of the saved file
---@param ext string backup extension
---@return string dir folder holding the backups of the file
---@return string backupdir value of 'backupdir' which makes Neovim write there
---@return string prefix start of the names of the file's backups
---@return string flat_prefix start of their names directly in BACKUP_ROOT: the whole path
local function backup_location(path, ext)
    -- Neovim names the backup after the real folder, also when the file was reached through a symlinked one
    local parent = uv.fs_realpath(vim.fs.dirname(path))

    if parent ~= nil then
        path = vim.fs.joinpath(parent, vim.fs.basename(path))
    end

    local encoded = encode_path(path)

    if #encoded + #ext <= MAX_FNAME_BYTES then
        return BACKUP_ROOT, BACKUP_ROOT .. "//", encoded .. ".", encoded .. "."
    end

    -- Too long for one file name, and Neovim would refuse to save: a folder named after the path instead
    local dir = BACKUP_ROOT .. "/" .. fn.sha256(path)
    return dir, dir, shorten(vim.fs.basename(path), MAX_FNAME_BYTES - #ext) .. ".", encoded .. "."
end

---@param a string path of a file
---@param b string path of a file
---@return boolean whether the two hold the same bytes; false when one can't be read
local function same_content(a, b)
    local stat_a, stat_b = uv.fs_stat(a), uv.fs_stat(b)

    if not (stat_a and stat_b) or stat_a.size ~= stat_b.size then
        return false
    end

    local file_a, file_b = io.open(a, "rb"), io.open(b, "rb")
    local same = file_a ~= nil and file_b ~= nil

    while same do
        local part_a, part_b = file_a:read(65536), file_b:read(65536)
        same = part_a == part_b

        if part_a == nil then
            break
        end
    end

    if file_a then
        file_a:close()
    end

    if file_b then
        file_b:close()
    end

    return same
end

---Remove a backup of one file which the next newer one repeats, then the oldest until MAX_NUM_BAK_FILES are left. The
---names are sorted by their time as text. A time later than that of this write was made by a clock which was ahead (the
---local time of an older version of this file, before the clock was set back): such a backup counts as older than all
---others, so that it goes first and never pushes out one made since.
---@param folders string[][] each { folder, start of the names of the file's backups in it }
---@param now string the end of the name of the backup of this write: "<its time>.bak"
local function prune_backups(folders, now)
    ---@type { stamp: string, path: string }[]
    local backups = {}

    for _, folder in ipairs(folders) do
        local dir, prefix = folder[1], folder[2]

        for name in vim.fs.dir(dir) do
            -- An exact match: the folder also holds the backups of every other file
            local stamp = name:sub(1, #prefix) == prefix and name:sub(#prefix + 1) or ""

            -- The second form is that of older backups, without microseconds
            if
                stamp:match("^%d%d%d%d%d%d%d%d%-%d%d%d%d%d%d%-%d%d%d%d%d%d%.bak$")
                or stamp:match("^%d%d%d%d%d%d%d%d%-%d%d%d%d%d%d%.bak$")
            then
                table.insert(backups, { stamp = stamp, path = dir .. "/" .. name })
            end
        end
    end

    table.sort(backups, function(a, b)
        local a_ahead, b_ahead = a.stamp > now, b.stamp > now

        if a_ahead ~= b_ahead then
            return a_ahead
        end
        return a.stamp < b.stamp
    end)

    -- From the newest: a backup goes only when its bytes are kept in the one after it
    local kept = {}

    for i = #backups, 1, -1 do
        if kept[1] and same_content(backups[i].path, kept[1].path) then
            os.remove(backups[i].path)
        else
            table.insert(kept, 1, backups[i])
        end
    end

    for i = 1, #kept - MAX_NUM_BAK_FILES do
        os.remove(kept[i].path)
    end
end

---@param names string[] the names under which 'backupskip' may know the file
---@return boolean whether it excludes the file: there must be no copy of it
local function is_skipped(names)
    for _, pattern in ipairs(vim.opt.backupskip:get()) do
        local regex = fn.glob2regpat(pattern)

        for _, name in ipairs(names) do
            if fn.match(name, regex) >= 0 then
                return true
            end
        end
    end
    return false
end

---@type boolean[]|nil 'backup' and 'writebackup' as they were, while they are off for a file with a long name
local own_backup

local function restore_backup_options()
    if own_backup then
        vim.go.backup, vim.go.writebackup = own_backup[1], own_backup[2]
        own_backup = nil
    end
end

---Back up a file whose name leaves Neovim no room for the extension. Should this fail, the options stay: Neovim then
---refuses to write (E510) rather than write without any backup.
---@param args table of the event before the write
---@param target string path of the backup
local function back_up_by_copy(args, target)
    local names = { args.match, args.file, vim.fs.basename(args.match) }

    if not (vim.go.backup or vim.go.writebackup) or is_skipped(names) then
        return -- no backup wanted: Neovim makes none either
    end

    -- Fails for a file which is not there yet: nothing to back up
    if uv.fs_copyfile(args.match, target, { excl = true }) then
        own_backup = { vim.go.backup, vim.go.writebackup }
        vim.go.backup, vim.go.writebackup = false, false
        vim.schedule(restore_backup_options) -- also when the write fails, and there is no BufWritePost
    end
end

local backup_group = cr_augroup("Backup", { clear = true })

cr_aucmd({ "BufWritePre", "FileWritePre", "FileAppendPre" }, {
    group = backup_group,
    desc = "Name the backup of the file about to be written",
    callback = function(args)
        local seconds, microseconds = uv.gettimeofday()
        -- UTC: with local time, a clock set back (end of summer time, a trip west) sorts the new backups first
        local ext = string.format("%s-%06d.bak", os.date("!.%Y%m%d-%H%M%S", seconds), microseconds)
        local dir, backupdir, prefix = backup_location(args.match, ext)

        restore_backup_options() -- for a write right after a failed one, before the scheduled call ran
        fn.mkdir(dir, "p")
        o.backupdir = backupdir
        o.bex = ext

        if #vim.fs.basename(args.match) + #ext > MAX_FNAME_BYTES then
            back_up_by_copy(args, dir .. "/" .. prefix .. ext:sub(2))
        end
    end,
})

cr_aucmd({ "BufWritePost", "FileWritePost", "FileAppendPost" }, {
    group = backup_group,
    desc = "Keep at most MAX_NUM_BAK_FILES backups of the written file",
    callback = function(args)
        restore_backup_options()

        -- Same name length as in BufWritePre: the extension has a fixed width
        local dir, _, prefix, flat_prefix = backup_location(args.match, vim.go.backupext)
        local folders = { { dir, prefix } }

        -- A path just short enough for the older, shorter backup names has such backups next to all the others
        if dir ~= BACKUP_ROOT then
            table.insert(folders, { BACKUP_ROOT, flat_prefix })
        end

        prune_backups(folders, vim.go.backupext:sub(2))
        o.backupdir = BACKUP_ROOT .. "//"
    end,
})

------------------------------------------------------------------------------------------------------------------------
--- Misc commands ---
---------------------------------------------------------------------------------------------------------------------------

---@type table<string, boolean> the abbreviations of :help which open in a new tab
local HELP_COMMANDS = { h = true, he = true, hel = true, help = true }

cr_aucmd({ "CmdlineLeave" }, {
    desc = "Open the topic of a typed :h / :help in a new tab",

    callback = function()
        -- Only a command line which is about to run: not a search, not one left with <Esc>
        if fn.getcmdtype() ~= ":" or vim.v.event.abort then
            return
        end

        local command, rest = fn.getcmdline():match("^[%s:]*(%a+)(.*)$")

        if not HELP_COMMANDS[command] then
            return
        end

        -- ":help!" is help for the word under the cursor, not for a topic "!": there is nothing to open before it
        if rest:sub(1, 1) == "!" then
            return
        end

        -- What :help itself gets: the text up to a "|", which starts the next command (it runs after this one)
        local topic = vim.trim(rest:match("^[^|]*"))

        -- The typed command runs next and finds this help window. An unknown topic fails here silently and
        -- then raises the usual error there
        pcall(open_help_next_tab, topic)
    end,
})

------------------------------------------------------------------------------------------------------------------------
--- Cursor line ---
---------------------------------------------------------------------------------------------------------------------------
cr_augroup("cursorline", { clear = true })

cr_aucmd({ "WinEnter", "BufEnter" }, {
    group = "cursorline",
    desc = "Turn on cursorline when entering window/ buffer",
    callback = function()
        wo.cursorline = true
        wo.cursorcolumn = true
    end,
})

cr_aucmd({ "WinLeave", "BufLeave" }, {
    group = "cursorline",
    desc = "Turn off cursor line when leaving window/ buffer",
    callback = function()
        wo.cursorline = false
        wo.cursorcolumn = false
    end,
})
------------------------------------------------------------------------------------------------------------------------
