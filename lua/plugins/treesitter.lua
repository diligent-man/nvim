--[[
  nvim-treesitter, "main" branch: a rewrite of the archived "master" branch.

  It only installs parsers and queries; the features are Neovim's own and are turned on here
  per buffer (FileType autocmd), replacing master's `highlight` / `indent` modules:
    highlight: vim.treesitter.start(), plus regex syntax (master's additional_vim_regex_highlighting)
    indent:    nvim-treesitter's indentexpr (experimental upstream), except INDENT_DISABLED

  Requirements: Neovim >= 0.12, tar, curl, a C compiler and tree-sitter-cli >= 0.26.1
  (prebuilt binary from https://github.com/tree-sitter/tree-sitter/releases, not npm).
  Parsers live in stdpath("data")/site/parser. After updating the plugin, run :TSUpdate (`build` does it).
]]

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
local INDENT_DISABLED = {"python", "css", "ruby", "java", "yaml", "bash"}


---@type string
local TS_INDENTEXPR = "v:lua.require'nvim-treesitter'.indentexpr()"


-- Undo attach() when a buffer's filetype changes to one without a parser (e.g. :set ft=json on a
-- Python buffer); otherwise the old language's highlighter and regex syntax would keep running.
---@param buf integer
---@return void
local function detach(buf)
    if vim.treesitter.highlighter.active[buf] then
        vim.treesitter.stop(buf)  -- also re-applies the regex syntax of the new filetype
    end
    if vim.bo[buf].indentexpr == TS_INDENTEXPR then
        vim.bo[buf].indentexpr = ""
    end
end


---@param buf integer
---@return void
local function attach(buf)
    local lang = vim.treesitter.language.get_lang(vim.bo[buf].filetype)
    if not lang or not pcall(vim.treesitter.start, buf, lang) then
        detach(buf)  -- no parser for this filetype
        return
    end

    -- start() turns regex syntax off; keep it underneath, as master's
    -- additional_vim_regex_highlighting did (the colorscheme's after/syntax files use it).
    -- Exception: markdown. Neovim's own ftplugin/markdown.lua and markview start treesitter again
    -- after this autocmd, which turns regex syntax back off; treesitter colors are unaffected.
    vim.bo[buf].syntax = "ON"

    if vim.tbl_contains(INDENT_DISABLED, lang) or not vim.treesitter.query.get(lang, "indents") then
        if vim.bo[buf].indentexpr == TS_INDENTEXPR then
            vim.bo[buf].indentexpr = ""  -- left over from a previous filetype
        end
    else
        vim.bo[buf].indentexpr = TS_INDENTEXPR
    end
end


return {
    "nvim-treesitter/nvim-treesitter",
    branch = "main",

    lazy = false,  -- the main branch does not support lazy-loading
    build = ":TSUpdate",

    config = function()
        -- Parsers are installed into stdpath("data")/site. On a fresh machine that folder does not
        -- exist yet when lazy.nvim builds 'runtimepath', so it is left out and newly installed
        -- parsers stay invisible until the next start. Create it and make sure it is on the rtp.
        local site = vim.fs.joinpath(vim.fn.stdpath("data"), "site")
        vim.fn.mkdir(site, "p")
        if not vim.tbl_contains(vim.opt.runtimepath:get(), site) then
            vim.opt.runtimepath:prepend(site)
        end

        local treesitter = require("nvim-treesitter")
        treesitter.setup()

        -- The CLI lives in ~/.local/bin, which may not be on the login PATH on a fresh machine
        require("utils.path").ensure_local_bin_on_path()

        if vim.fn.executable("tree-sitter") == 1 then
            -- Async; a no-op for parsers already installed. When it finishes (on a fresh machine:
            -- after building the parsers), attach buffers that were opened without one.
            treesitter.install(PARSERS):await(function()
                vim.schedule(function()
                    for _, buf in ipairs(vim.api.nvim_list_bufs()) do
                        if vim.api.nvim_buf_is_loaded(buf) and vim.bo[buf].filetype ~= ""
                            and not vim.treesitter.highlighter.active[buf] then
                            attach(buf)
                        end
                    end
                end)
            end)
        else
            vim.notify(
                "[nvim-treesitter] tree-sitter CLI not found, so parsers cannot be installed.\n"
                .. "Install tree-sitter-cli >= 0.26.1 (GitHub release binary, not npm) into ~/.local/bin.",
                vim.log.levels.WARN)
        end

        vim.api.nvim_create_autocmd("FileType", {
            group = vim.api.nvim_create_augroup("TreesitterAttach", {clear = true}),
            callback = function(args)
                attach(args.buf)
            end,
        })

        -- Buffers opened before this plugin loaded (e.g. `nvim file.py`) already had their FileType event
        for _, buf in ipairs(vim.api.nvim_list_bufs()) do
            if vim.api.nvim_buf_is_loaded(buf) and vim.bo[buf].filetype ~= "" then
                attach(buf)
            end
        end
    end
}
