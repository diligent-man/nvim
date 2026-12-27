--[[
Folder and file names are data, never commands.

Telescope, its extensions and plenary paste names into Ex commands, where backticks run in a shell and "|" starts
the next command, or give them to vim.fn.expand(), which runs backticks too. So a folder of a cloned or unpacked
project could run code when it was entered. This replaces the functions which do it (re-check them when moving a
pinned commit). Require it before a picker or an extension is used.
]]
local action_state = require("telescope.actions.state")
local actions = require("telescope.actions")
local Path = require("plenary.path")

--- plenary.job (git pickers, file browser) passes the folder of a job through expand() ---------------------------------
---@type table
local Job = require("plenary.job")
local create_uv_options = Job._create_uv_options

Job._create_uv_options = function(self)
    local cwd = self._raw_cwd
    self._raw_cwd = nil
    local options = create_uv_options(self)
    self._raw_cwd = cwd

    -- Of what expand() did only "~" is wanted
    if cwd and (cwd == "~" or vim.startswith(cwd, "~/")) then
        cwd = vim.uv.os_homedir() .. cwd:sub(2)
    end
    options.cwd = cwd
    return options
end

--- telescope-project changes folder with ":tcd " .. path (<CR>, <C-b>, <C-p>, <C-s>) -----------------------------------
---@type table
local project_utils = require("telescope._extensions.project.utils")

local SCOPES = { cd = "global", tcd = "tabpage", lcd = "window" }

---@param project_path string
---@param cd_scope string|nil  "cd", "tcd" (default) or "lcd"
---@return boolean success
project_utils.change_project_dir = function(project_path, cd_scope)
    if not vim.uv.fs_stat(project_path) then
        print("The path '" .. project_path .. "' does not exist")
        return false
    end

    project_utils.update_last_accessed_project_time(project_path)
    vim.fn.chdir(project_path, SCOPES[cd_scope or "tcd"])
    -- A global which the plugin sets from its "sync_with_nvim_tree" option
    if rawget(_G, "sync_with_nvim_tree") then
        project_utils.open_in_nvim_tree(project_path)
    end
    return true
end

--- The file browser passes the folder it is opened in ("path", "cwd") through expand() ---------------------------------
---@type table
local fb_utils = require("telescope._extensions.file_browser.utils")

---@param str string
---@return string|nil  nil when it is not a folder
fb_utils.to_absolute_path = function(str)
    -- What exists is taken as it is. Else it may be an option typed by hand, such as "%:p:h" or "~/src"
    if not vim.uv.fs_stat(str) then
        str = require("telescope.utils").path_expand(str)
    end

    local path = Path:new(str)
    if not path:is_dir() then
        fb_utils.notify("to_absolute_path", { msg = string.format("'%s' is not a directory", str), level = "WARN" })
        return nil
    end
    return path:absolute()
end

--- The file browser's change_cwd runs ":cd " .. path -------------------------------------------------------------------
---@param prompt_bufnr number
local function change_cwd(prompt_bufnr)
    local picker = action_state.get_current_picker(prompt_bufnr)
    local finder = picker.finder
    local entry_path = action_state.get_selected_entry().Path

    finder.path = entry_path:is_dir() and entry_path:absolute() or entry_path:parent():absolute()
    finder.cwd = finder.path
    vim.fn.chdir(finder.path, "global")

    fb_utils.redraw_border_title(picker)
    picker:refresh(
        finder,
        { new_prefix = fb_utils.relative_path_prefix(finder), reset_prompt = true, multi = picker._multi }
    )
    fb_utils.notify(
        "action.change_cwd",
        { msg = "Set the current working directory!", level = "INFO", quiet = finder.quiet }
    )
end

--- The buffer commits pickers open their diff in a new tab with "tabedit " .. name ---------------------------------------
--- For pickers.git_bcommits(_range).attach_mappings: it runs after the picker's own, so this replacement wins
---@return boolean
local function diff_in_new_tab()
    actions.select_tab:replace(function(prompt_bufnr)
        local picker = action_state.get_current_picker(prompt_bufnr)
        -- A new tab with the buffer being compared, so no command names the file. The vertical diff then opens there
        local buf = vim.api.nvim_win_get_buf(picker.original_win_id)
        local tab = vim.api.nvim_open_tabpage(buf, false, {})
        picker.original_win_id = vim.api.nvim_tabpage_get_win(tab)
        actions.select_vertical(prompt_bufnr)
    end)
    return true
end

--- With "jump_type" the LSP pickers open a single result with "tabedit " .. name (also "new", "vnew", "tab drop") -----
--- It is their only vim.cmd(). Load their module with one which escapes the name
package.preload["telescope.builtin.__lsp"] = function(name)
    ---@param text string  "<command> <file name>"
    local function open_escaped(text)
        local command, file = text:match("^(tab drop) (.*)$")
        if not command then
            command, file = text:match("^(%a+) (.*)$")
        end
        vim.cmd(command .. " " .. vim.fn.fnameescape(file))
    end

    local env = setmetatable(
        { vim = setmetatable({ cmd = open_escaped }, { __index = vim }) },
        { __index = _G, __newindex = _G }
    )
    local path = vim.api.nvim_get_runtime_file("lua/telescope/builtin/__lsp.lua", false)[1]
    return setfenv(assert(loadfile(assert(path))), env)(name)
end

return {
    -- transform_mod keeps the action's name for which_key (<C-M-h>)
    change_cwd = require("telescope.actions.mt").transform_mod({ change_cwd = change_cwd }).change_cwd,
    diff_in_new_tab = diff_in_new_tab,
}
