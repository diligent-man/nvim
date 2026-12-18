local vicmd = vim.cmd


---@type table
local find_files = require("telescope.builtin").find_files


---@type table
local os_ops = require("ext_lua.os_ops")


---@type StdPath
local StdPath = require("utils.StdPath").StdPath


---@type StdPath
local std_path = StdPath.new()

---@type string
local os_sep = os_ops.os_sep()

---@type string
local os_name = os_ops.os_name()


---@return void
local function find_nvim_cfg()
    find_files{ cwd = std_path.config }
end


---@param lang string
---@return string | nil  nil when SOURCE_ROOT (or, on unix, HOME) is not set
local function get_src_root(lang)
    lang = lang or ""

    ---@type string | nil
    local SOURCE_ROOT = os.getenv("SOURCE_ROOT")

    if SOURCE_ROOT == nil or SOURCE_ROOT == "" then
        return nil
    end

    if os_name == "unix" then
    ---@type string | nil
        local HOME = os.getenv("HOME")

        return HOME and string.format("%s%s%s%s%s", HOME, os_sep, SOURCE_ROOT, os_sep, lang)
    end
    return string.format("%s%s%s", SOURCE_ROOT, os_sep, lang)
end


---@param proj_path string
---@param  focus_tree boolean | nil  true unless given as false
---@return void
local function open_proj_in_new_tab(proj_path, focus_tree)
    focus_tree = focus_tree ~= false

    local has_nvim_tree, _ = pcall(require, "nvim-tree")
    local project_utils = require("telescope._extensions.project.utils")

    vicmd("tabnew ")
    project_utils.change_project_dir(proj_path)

    if has_nvim_tree and focus_tree then
        vicmd("NvimTreeFocus")
    end
end


return {
    find_nvim_cfg = find_nvim_cfg,
    get_src_root = get_src_root,
    open_proj_in_new_tab = open_proj_in_new_tab
}
