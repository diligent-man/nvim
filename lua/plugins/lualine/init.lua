-- For a terminal buffer the "branch" component passes the folder in its name to expand(), which runs the backticks
-- in a folder's name. Give its function an expand() which takes a path literally. Re-check when moving the pinned
-- commit
local function harden()
    local function expand(text, ...)
        -- Only the one text which lualine itself gives: a name from a buffer ("term://%:s+^+\=...+//1:sh") is data, and
        -- expand() evaluates the modifiers of a shorthand
        if text == "%:p:h" then
            return vim.fn.expand(text, ...) -- runs nothing
        end
        return vim.fs.normalize(text, { expand_env = false }) -- only "~" is wanted
    end

    local fn = setmetatable({ expand = expand }, { __index = vim.fn })
    local env = setmetatable({ vim = setmetatable({ fn = fn }, { __index = vim }) }, { __index = _G, __newindex = _G })
    setfenv(require("lualine.components.branch.git_branch").find_git_dir, env)
end


return {
    "nvim-lualine/lualine.nvim",
    branch = "master",
    commit = "a94fc68960665e54408fe37dcf573193c4ce82c9",
    pin = true,

    lazy = false,
    dependencies = {
        { "archibate/lualine-time", pin = true },
        "lewis6991/gitsigns.nvim",
        "nvim-tree/nvim-web-devicons"
    },

    config = function()
        harden()
        require("lualine").setup(
        require("plugins.lualine.cosmic").config
        )
    end
}
