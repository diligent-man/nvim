---@type StdPath
local StdPath = require("utils.StdPath").StdPath

---@type string
local sep = require("ext_lua.os_ops").os_sep()

---@type StdPath
local std_path = StdPath.new()

--- With the trailing separator: persistence appends the file name to it
---@type string
local SESSION_DIR = std_path.state .. sep .. "sessions" .. sep

-- Sessions used to be saved next to the folder, as "sessions%....vim" ("sessionsC%....vim" on Windows, where the name
-- of a folder starts with its drive): move them into it, without the "sessions". A session which is already in the folder is never replaced; the old one then stays where it is.
local function move_old_sessions()
    local state = std_path.state

    for name, kind in vim.fs.dir(state) do
        local new_name = name:match("^sessions(%a?%%.*%.vim)$")

        if new_name and kind == "file" and not vim.uv.fs_lstat(SESSION_DIR .. new_name) then
            vim.fn.mkdir(SESSION_DIR, "p")

            local moved, err = vim.uv.fs_rename(state .. sep .. name, SESSION_DIR .. new_name)

            if not moved then
                vim.notify("Session not moved into " .. SESSION_DIR .. ": " .. err, vim.log.levels.WARN)
            end
        end
    end
end

-- mksession writes a line break in a name as one: the line ends in the backslash which escapes it, and what follows
-- in the name is run as a command when the session is restored. Every name is escaped there, so a backslash of a name is
-- doubled: only a broken one leaves an odd number of them at the end of a line. (No name has a line break on Windows,
-- where a line can end in "\\".)
---@param file string
---@return boolean
local function holds_broken_line(file)
    if sep ~= "/" then
        return false
    end

    for line in io.lines(file) do
        if #line:match("\\*$") % 2 == 1 then
            return true
        end
    end
    return false
end

-- A session sources "<its name>x.vim" at its end, which may be the session of another folder ("p" and "px")
---@param file string
---@return string|nil  the first file which restoring this one would read and which holds a broken line
local function broken_file(file)
    while vim.fn.filereadable(file) == 1 do
        if holds_broken_line(file) then
            return file
        end
        file = file:gsub("%.vim$", "x.vim")
    end
end

---@type number longest file name the file system accepts, in bytes
local MAX_FNAME_BYTES = 255

---@param persistence table the plugin's module
---@return string|nil  why no session can be saved now
local function unsavable(persistence)
    local file = persistence.current()

    if #vim.fs.basename(file) > MAX_FNAME_BYTES then
        return "the name of the folder is too long for a session file"
    end

    if file:find("[\r\n]") then
        return "the folder's name holds a line break"
    end

    -- Buffers, arguments and the folders of windows and tabs: write what mksession would, and look at that
    local trial, this_session = vim.fn.tempname(), vim.v.this_session
    local written = pcall(vim.cmd.mksession, { trial, bang = true })
    local broken = written and holds_broken_line(trial)

    os.remove(trial)
    vim.v.this_session = this_session
    return broken and "a file or folder name in it holds a line break" or nil
end

-- Replace the plugin's save and load, which its autocmd, keys and the start screen call through the module
---@param persistence table
local function harden(persistence)
    local save, load = persistence.save, persistence.load

    persistence.save = function()
        local reason = unsavable(persistence)

        if reason then
            vim.notify("Session not saved: " .. reason, vim.log.levels.WARN)
        else
            save()
        end
    end

    -- Also for sessions saved before this check, or by hand with :mksession. They are never removed here
    persistence.load = function(opts)
        -- The file which the plugin's load() picks
        local file

        if opts and opts.last then
            file = persistence.last()
        else
            file = persistence.current()

            if vim.fn.filereadable(file) == 0 then
                file = persistence.current({ branch = false })
            end
        end

        local broken = file and broken_file(file)

        if broken then
            vim.notify(
                "Session not restored: a name with a line break made a command line in "
                    .. broken
                    .. ', which would be run. See "Sessions" in the README',
                vim.log.levels.WARN
            )
            return
        end
        load(opts)
    end
end

-- The warning of save() at quit can't be read: it is printed on the screen which Neovim leaves right after. So tell it
-- once while Neovim is running, when a name appears which makes the session unsavable
---@param persistence table
local function warn_early(persistence)
    local warned = false

    -- Scheduled: unsavable() writes a trial session, and the buffer or folder is not in place when the event fires
    local check = vim.schedule_wrap(function()
        -- Not when no session is to be saved at all (<leader>pd)
        local reason = not warned and persistence.active() and unsavable(persistence)

        if reason then
            warned = true
            vim.notify("This session will not be saved: " .. reason, vim.log.levels.WARN)
        end
    end)

    -- A trial session is only written for a name which can be the cause
    local group = vim.api.nvim_create_augroup("unsavable_session", { clear = true })

    vim.api.nvim_create_autocmd({ "BufAdd", "BufFilePost" }, {
        group = group,
        callback = function(e)
            if vim.api.nvim_buf_get_name(e.buf):find("[\r\n]") then
                check()
            end
        end,
    })

    vim.api.nvim_create_autocmd("DirChanged", {
        group = group,
        callback = function()
            if vim.fn.getcwd():find("[\r\n]") or #vim.fs.basename(persistence.current()) > MAX_FNAME_BYTES then
                check()
            end
        end,
    })

    -- For the folder and the files which Neovim was started with
    check()
end

return {
    {
        "folke/persistence.nvim",
        commit = "166a79a55bfa7a4db3e26fc031b4d92af71d0b51",
        pin = true,

        -- Not "BufReadPre": sessions are also to be saved when nvim is started on a new file
        event = "VimEnter",

        -- At startup, before the plugin is loaded and looks for sessions
        init = move_old_sessions,

        opts = {
            dir = SESSION_DIR,
            need = 0,
        },

        config = function(_, opts)
            local persistence = require("persistence")

            harden(persistence)
            persistence.setup(opts)
            warn_early(persistence)
        end,

        keys = {
            -- Required in the callbacks: while lazy reads the specs the plugin may not be installed yet
            {
                "<leader>ps",
                function()
                    require("persistence").load()
                end,
                desc = "Restore Session",
            },
            {
                "<leader>pS",
                function()
                    require("persistence").select()
                end,
                desc = "Select Session",
            },
            {
                "<leader>pl",
                function()
                    require("persistence").load({ last = true })
                end,
                desc = "Restore Last Session",
            },
            {
                "<leader>pd",
                function()
                    require("persistence").stop()
                end,
                desc = "Don't Save Current Session",
            },
        },
    },
}
