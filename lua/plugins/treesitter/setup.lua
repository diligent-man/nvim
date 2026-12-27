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

---@type StdPath
local std_path = require("utils.StdPath").StdPath.new()

---@type string[]
local PARSERS = require("plugins.treesitter.parsers").PARSERS

---@type function
local attach = require("plugins.treesitter.attach").attach

return {
    "nvim-treesitter/nvim-treesitter",
    branch = "main",
    pin = true,

    lazy = false, -- the main branch does not support lazy-loading
    build = ":TSUpdate",

    config = function()
        -- Parsers are installed into stdpath("data")/site. On a fresh machine that folder does not
        -- exist yet when lazy.nvim builds 'runtimepath', so it is left out and newly installed
        -- parsers stay invisible until the next start. Create it and make sure it is on the rtp.
        local site = vim.fs.joinpath(std_path.data, "site")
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
                        if
                            vim.api.nvim_buf_is_loaded(buf)
                            and vim.bo[buf].filetype ~= ""
                            and not vim.treesitter.highlighter.active[buf]
                        then
                            attach(buf)
                        end
                    end
                end)
            end)
        else
            vim.notify(
                "[nvim-treesitter] tree-sitter CLI not found, so parsers cannot be installed.\n"
                    .. "Install tree-sitter-cli >= 0.26.1 (GitHub release binary, not npm) into ~/.local/bin.",
                vim.log.levels.WARN
            )
        end

        vim.api.nvim_create_autocmd("FileType", {
            group = vim.api.nvim_create_augroup("TreesitterAttach", { clear = true }),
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
    end,
}
