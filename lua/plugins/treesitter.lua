return {
    "nvim-treesitter/nvim-treesitter",
    branch = "master",
    tag = "v0.10.0",

    lazy = false,
    build = ":TSUpdate",

    -- Compatibility fix, runs before nvim-treesitter loads.
    -- The "master" branch is archived (May 2025) and older than Neovim 0.13. Its query handlers
    -- (set-lang-from-info-string!, downcase!, nth?, ...) register with `all = false`, which older
    -- Neovim honored by passing one node per capture; newer Neovim always passes a list of nodes,
    -- so they crash (e.g. on every fenced code block in Markdown). This hands such handlers a
    -- single node again. Remove it after moving to nvim-treesitter's "main" branch.
    init = function()
        local query = vim.treesitter.query

        ---@param match table<integer, TSNode|TSNode[]>
        ---@return table<integer, TSNode>
        local function last_node_per_capture(match)
            local single = {}
            for capture_id, nodes in pairs(match) do
                single[capture_id] = type(nodes) == "table" and nodes[#nodes] or nodes
            end
            return single
        end

        for _, register in ipairs({"add_directive", "add_predicate"}) do
            local original = query[register]
            query[register] = function(name, handler, opts)
                if type(opts) == "table" and opts.all == false then
                    local wrapped = handler
                    handler = function(match, ...)
                        return wrapped(last_node_per_capture(match), ...)
                    end
                end
                return original(name, handler, opts)
            end
        end
    end,

    config = function()
        local treesitter = require("nvim-treesitter.configs")

        treesitter.setup({
            highlight = {
                enable = true,
                additional_vim_regex_highlighting = true
            },

            indent = {
                enable = true,
                disable = {"python", "css", "ruby"}
            },

            ensure_installed = {
                -- Main lang
                "python",

                "cpp",
                "cmake",

                "lua",
                "ruby",
                "java",

                -- ops
                "bash",
                "powershell",

                -- config
                "yaml",
                "dockerfile",
                "gitignore",

                -- docs (markview.nvim; "latex" would also need the tree-sitter CLI)
                "markdown",
                "markdown_inline",
                "html"
            }
        })
    end
}
