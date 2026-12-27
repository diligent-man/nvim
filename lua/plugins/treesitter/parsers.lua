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
-- bash: a new `case` branch typed is not indented;
-- lua, cmake, markdown, c, cpp, powershell, html, xml: lines of a block which is not closed yet, the normal state
-- while typing, lose their indentation (tested Dec 2026, nvim-treesitter main). C and C++ are typed with closing
-- brackets (nvim-autopairs), where switch cases, continued lines and constructor initializers were still worse.
-- A language left out here should pass the same test: type an unfinished block, compare with "nvim --clean".
---@type string[]
local INDENT_DISABLED = {
    "python",
    "css",
    "ruby",
    "java",
    "yaml",
    "bash",
    "lua",
    "cmake",
    "markdown",
    "c",
    "cpp",
    "powershell",
    "html",
    "xml",
}

return {
    PARSERS = PARSERS,
    INDENT_DISABLED = INDENT_DISABLED,
}
