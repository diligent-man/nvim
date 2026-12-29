--[[
The options of javaide.nvim: what each is without a setting, and which of the names given are none of them.
]]

---@class Options
local Options = {
    DEFAULTS = {
        -- a key of each action, false for none
        keys = {
            -- in a Java file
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
            max_heap = "4G", -- enough for a build with hundreds of modules, well below what Java would take by itself
            jvm_dir = "/usr/lib/jvm", -- where the JDKs are
            format_profile = false, -- an Eclipse formatter profile named "nvim"; false for the plugin's own
            install_hint = "install it", -- what to do when there is no "jdtls" command
        },
        data_dir = vim.fn.stdpath("data"), -- holds Mason's folder, and a Lombok jar if one is downloaded
        -- jdtls keeps its data of each project below it, in "jdtls"
        cache_dir = vim.env.XDG_CACHE_HOME or vim.fs.joinpath(vim.uv.os_homedir(), ".cache"),
        debug = { attach_port = 5005 },
        run_window = { height = 0.3 }, -- of the screen
        spring = { enabled = true },
        warn = function(message)
            vim.notify(message, vim.log.levels.WARN)
        end,
    },
}

Options.__index = Options

---@return Options
function Options.new()
    return setmetatable({}, Options)
end

---@param given table
---@param defaults table
---@param prefix string
---@return string[] the names in "given" which have no default, also in its tables
function Options:unknown(given, defaults, prefix)
    local found = {}

    for name, value in pairs(given) do
        if defaults[name] == nil then
            table.insert(found, prefix .. name)
        elseif type(defaults[name]) == "table" and type(value) == "table" then
            vim.list_extend(found, self:unknown(value, defaults[name], prefix .. name .. "."))
        end
    end

    table.sort(found)

    return found
end

---@param given? table
---@return table options
---@return string[] unknown names which are no option
function Options:merge(given)
    given = given or {}
    local options = vim.tbl_deep_extend("force", vim.deepcopy(self.DEFAULTS), given)

    return options, self:unknown(given, self.DEFAULTS, "")
end

return {
    Options = Options,
}
