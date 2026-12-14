---@type string[]
local PARSERS = {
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

    -- docs (markview.nvim)
    "markdown",
    "markdown_inline",
    "html",
}

-- Languages whose treesitter indentation is worse than Vim's own.
-- java: switch-case bodies, method chains and unclosed calls mis-indented;
-- yaml: a nested key typed under `key:` gets no indent;
-- bash: a new `case` branch typed is not indented (tested Dec 2026, nvim-treesitter main).
---@type string[]
local INDENT_DISABLED = { "python", "css", "ruby", "java", "yaml", "bash" }


return {
    PARSERS = PARSERS,
    INDENT_DISABLED = INDENT_DISABLED,
}
