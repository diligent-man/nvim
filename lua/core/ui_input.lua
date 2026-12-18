--[[
Neovim's file completion runs the backticks in the text which it completes, and expands a shorthand ("%", "#", "<...>")
first: what follows from one at the start of the completed argument is run as well, modifiers included. Plugins
pre-fill prompts with names (rename, create and move in the tree), and blink.cmp completes a command line or prompt on
every key: one key could run the name of a file. Typing "%:p:h/" would run the backticks in the name of the current
folder, "<cWORD>/" those of the word under the cursor, and "%:s+^+\=...+" evaluates an expression.

So there is no completion for such a text: getcompletion() gives nothing, and a prompt which starts out with one has no
completion at all. Neovim's own <Tab> does not come through getcompletion() and works as ever.

Nothing in the text is ever handed to expand() or anything else which evaluates: the text is only read for patterns,
and the names which a shorthand stands for are asked for with fixed strings.
]]

-- The shorthands which stand for one name, asked for with a fixed string each (no modifiers: those are in the text)
local NAMED = { "%", "#", "<cfile>", "<cword>", "<cWORD>", "<cexpr>", "<afile>", "<amatch>", "<sfile>" }

-- What the shorthands in the text stand for: names of files and words, as plain strings
---@param text string
---@return string[]
local function names_of(text)
    local names = {}

    for _, shorthand in ipairs(NAMED) do
        if text:find(shorthand, 1, true) then
            local ok, name = pcall(vim.fn.expand, shorthand)
            table.insert(names, ok and tostring(name) or "")
        end
    end

    -- "#3": the buffer with that number; "##": the argument list
    for number in text:gmatch("#(%d+)") do
        table.insert(names, vim.fn.bufname(tonumber(number)))
    end

    -- "#<3" is the third of the old files, "#<-1" counts them from the end: look at all of them
    if text:find("#<", 1, true) then
        table.insert(names, table.concat(vim.v.oldfiles, "\n"))
    end

    if text:find("##", 1, true) then
        table.insert(names, table.concat(vim.fn.argv(-1), "\n"))
    end

    return names
end

-- Whether completing the text could run something: a backtick, an expression in a modifier, or a backtick in the full
-- path of a name which a shorthand stands for (a modifier such as ":h" gives a part of it)
---@param text string
---@return boolean
local function would_run_something(text)
    if type(text) ~= "string" then
        return false
    end

    if text:find("`", 1, true) then
        return true
    end

    if not text:find("[%%#<]") then
        return false
    end

    -- ":s?x?\=...?" holds an expression: never complete such a text
    if text:find("\\=", 1, true) then
        return true
    end

    -- An empty name (an unnamed buffer) is the current folder, also for Neovim: "%:p:h" is made of it there
    for _, name in ipairs(names_of(text)) do
        if vim.fn.fnamemodify(name, ":p"):find("`", 1, true) then
            return true
        end
    end
    return false
end


local input = vim.ui.input

---@param opts table|nil
---@param on_confirm fun(text: string|nil)
---@diagnostic disable-next-line: duplicate-set-field
vim.ui.input = function(opts, on_confirm)
    local default = opts and opts.default or ""

    if opts and opts.completion and would_run_something(default) then
        opts = vim.tbl_extend("force", opts, {})
        opts.completion = nil
    end
    return input(opts, on_confirm)
end


local getcompletion = vim.fn.getcompletion

-- A name with a line break is left out: no command line can hold it, and fnameescape() refuses it
-- (core/line_breaks.lua), which would end the completion of the whole folder
---@diagnostic disable-next-line: duplicate-set-field
vim.fn.getcompletion = function(pattern, ...)
    if would_run_something(pattern) then
        return {}
    end
    return vim.tbl_filter(function(name)
        return not name:find("[\r\n]")
    end, getcompletion(pattern, ...))
end
