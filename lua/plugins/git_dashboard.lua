-- The plugin pastes repository data (branch, user.name, remote URL, folder name) into shell and Ex commands, so
-- that opening Neovim in a repository could run code. Replace the functions which do it, before setup() uses them.
local function harden()
    ---@type table
    local git = require("git-dashboard-nvim.git")

    ---@param revision string
    ---@return boolean
    git._revision_exists_origin = function(revision)
        local ref = "refs/remotes/origin/" .. revision
        return vim.system({ "git", "show-ref", "--verify", "--quiet", ref }):wait().code == 0
    end

    ---@param username string
    ---@param branch string
    ---@return table dates of the author's commits of this year, without those of the base branch
    git.get_commit_dates = function(username, branch)
        local basepoints = require("git-dashboard-nvim.config").get().basepoints

        -- An argument list, not a shell command. --end-of-options: a branch is never read as an option
        local cmd = {
            "git",
            "--no-pager",
            "log",
            "--author=" .. username,
            "--since=" .. os.date("%Y") .. "-01-01",
            "--date=format:%Y-%m-%dT%H:%M:%SZ",
            "--pretty=format:%ad",
            "--end-of-options",
        }

        if branch ~= "" then
            table.insert(cmd, branch)
        end

        if not vim.tbl_contains(basepoints, branch) then
            for _, basepoint in ipairs(basepoints) do
                if git._revision_exists_origin(basepoint) then
                    table.insert(cmd, "^origin/" .. basepoint)
                    break
                end
            end
        end
        table.insert(cmd, "--")

        local parse_date = require("git-dashboard-nvim.utils").parse_date
        local output = vim.system(cmd, { text = true }):wait().stdout or ""

        return vim.tbl_map(parse_date, vim.split(output, "\n", { trimempty = true }))
    end

    ---@type table
    local highlights = require("git-dashboard-nvim.highlights")
    local add_highlights = highlights.add_highlights

    -- The title and the branch become patterns of :syntax commands: a line break, or a "\" before a "/", would end
    -- the pattern and run what follows. Keep them as literal text
    ---@param text string
    ---@return string
    local function literal(text)
        return vim.fn.escape((text:gsub("%c", "")), "\\^$.*~[")
    end

    highlights.add_highlights = function(config, current_date_info, branch_label, title)
        add_highlights(config, current_date_info, literal(branch_label), literal(title))
    end
end

return {
    "juansalvatore/git-dashboard-nvim",
    branch = "main",
    version = "v0.0.8-alpha",
    pin = true,
    lazy = true, -- setup() runs git: load it only with the dashboard which requires it

    config = function()
        harden()

        ---@type table
        local git_dashboard = require("git-dashboard-nvim")
        local heatmap = git_dashboard.heatmap

        -- setup() ends by building a heatmap, only to return it. The logo asks for its own (collected_logos.lua),
        -- and building one runs git over the history of the year: leave setup()'s empty
        git_dashboard.heatmap = function()
            return {}
        end

        git_dashboard.setup({
            fallback_header = "No repo to display",
            top_padding = 0,
            bottom_padding = 0,
            use_git_username_as_author = true,
            author = "",
            branch = "main", -- use_current_branch has higher precedence
            gap = " ",
            centered = true,
            day_label_gap = ": ",

            hide_cursor = false,
            is_horizontal = true,
            show_contributions_count = true,
            show_only_weeks_with_commits = false,
            title = "owner_with_repo_name",
            show_current_branch = false,
            use_current_branch = true,

            empty = "x",
            empty_square = "□",
            filled_squares = { "", "", "", "", "", "" },

            days = { "Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat" },
            months = { "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec" },
            basepoints = { "master", "main" },

            colors = {
                dashboard_title = "#88C0D0", -- "#a3cc96"
                branch_highlight = "#88C0D0", -- "#8DC07C"

                days_and_months_labels = "#FF80BF",
                empty_square_highlight = "#7EAC6F",

                filled_square_highlights = { "#2A3925", "#54734A", "#7EAC6F", "#98C689", "#AFD2A3", "#BAD9B0" },
            },
        })

        git_dashboard.heatmap = heatmap
    end,
}
