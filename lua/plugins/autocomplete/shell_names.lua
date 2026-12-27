--[[
A name completed into a command which the shell runs (":!", ":terminal", ":r !", ":w !") is escaped for the shell, as
Neovim's own <Tab> does it: a file called "a;rm -r b" is one word there. blink.cmp takes over <Tab> and escapes for
Ex only, so ";", "&", "(", ")" and ">" of a name stayed active.

":make", ":grep" and the prompts of input() are left as they are: Neovim adds no escaping for the shell there either.

It also keeps blink.cmp from escaping the command which is already typed, which made it complete nothing behind
":sil !cat", ":r !cat" or "a | cat". Both use internals of the pinned blink.cmp: re-check them when moving the pin.
]]
local M = {}

-- What Neovim escapes for the shell on top of fnameescape()
---@type table<string, boolean>
local SHELL_ONLY = { [";"] = true, ["&"] = true, ["|"] = true, ["<"] = true, [">"] = true, ["("] = true, [")"] = true }

-- Commands whose argument is a command again
---@type table<string, boolean>
local DO_COMMANDS = {
    windo = true,
    argdo = true,
    bufdo = true,
    tabdo = true,
    cdo = true,
    ldo = true,
    cfdo = true,
    lfdo = true,
    folddoopen = true,
    folddoclosed = true,
}

---@param text string escaped for Ex
---@return string escaped for the shell as well; what has a "\" already stays
local function for_shell(text)
    return (
        text:gsub("\\?.", function(part)
            if SHELL_ONLY[part] then
                return "\\" .. part
            end
        end)
    )
end

---@param line string
---@return number|nil  where a ":!" or ":terminal" may start in it
local function shell_command_in(line)
    return line:find("!", 1, true) or line:find("%f[%a]te%a*%f[%A]")
end

---@param line string a command line without its ":"
---@return boolean  whether the shell gets the argument at its end
local function runs_in_shell(line)
    -- It knows the modifiers, ranges and short forms of Neovim, and runs nothing
    local ok, parsed = pcall(vim.api.nvim_parse_cmd, line, {})

    if not ok then
        -- e.g. a range which is not valid yet: rather escape too much
        return shell_command_in(line) ~= nil
    end

    if parsed.nextcmd ~= "" then
        return runs_in_shell(parsed.nextcmd)
    end

    local command, args = parsed.cmd, table.concat(parsed.args or {}, " ")

    if command == "!" or command == "terminal" then
        return true
    elseif command == "read" then
        -- the parser drops the "!" of ":r!cmd" without setting "bang"
        return args:sub(1, 1) == "!" or line:find("%f[%a]r%a*!") ~= nil
    elseif command == "write" or command == "update" then
        return args:sub(1, 1) == "!"
    elseif DO_COMMANDS[command] then
        return runs_in_shell(args)
    elseif command == "command" or command == "autocmd" then
        local start = shell_command_in(args)
        return start ~= nil and runs_in_shell(args:sub(start))
    end
    return false
end

---The "transform_items" of blink.cmp's "cmdline" source
---@param context table blink.cmp.Context
---@param items table[]
---@return table[]
function M.transform_items(context, items)
    local utils = require("blink.cmp.sources.lib.utils")

    if utils.is_command_line({ "@" }) then
        return items
    end

    local before = context.line:sub(1, context.cursor[2])
    local shell = runs_in_shell(before)
    -- The program of ":!" and ":terminal"
    local program = shell and utils.get_completion_type(context.mode) == "shellcmd"

    for _, item in ipairs(items) do
        local edit = item.textEdit

        -- blink.cmp passes an item through here again when it is accepted
        if shell and edit and not item.escaped_for_shell then
            item.escaped_for_shell = true

            if program then
                -- blink.cmp inserts the bare name behind what was typed (so that "./" is there twice)
                local typed = before:sub(edit.insert.start.character + 1)
                local bang = typed:match("^%s*[%%.$%d,+%-]*!+") or typed:match("^%s*r%a*!") or ""
                -- "$PWD/" which was typed stays a variable
                local variable = typed:sub(#bang + 1):match("^%$[%w_]+/")
                local kept = variable and vim.startswith(item.label, variable) and variable or ""

                edit.newText = bang .. kept .. for_shell(vim.fn.fnameescape(item.label:sub(#kept + 1)))
            else
                edit.newText = for_shell(edit.newText)
            end
        end
    end
    return items
end

---blink.cmp escapes each typed word again before it asks Neovim for names. That is wanted for the word which is being
---completed (the shell would see its quotes and braces), but turns "!cat" and "|" before it into file names
function M.install()
    local path_lib = require("blink.cmp.sources.path.lib")
    local split, escape = path_lib.split_unescaped, path_lib.fnameescape
    local completed -- the last word of the latest line which was split

    path_lib.split_unescaped = function(self, text)
        local words = split(self, text)
        completed = words[#words]
        return words
    end

    path_lib.fnameescape = function(self, word)
        -- the second: ":sil !cat" while "!cat" itself is typed
        if word == completed and not word:match("^[%%.$%d,+%-]*![%w_./-]*$") then
            return escape(self, word)
        end
        return word
    end
end

return M
