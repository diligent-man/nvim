--[[
A line break in the name of a file or folder is data, and vim.cmd() takes it as the end of the command: what follows it
in the name is run as the next one, also behind the backslash which fnameescape() puts there. Git stores and clones
such names.

Telescope, nvim-tree, persistence and Neovim's own Lua build commands as "edit " .. vim.fn.fnameescape(name), so
fnameescape() refuses such a name: the action fails with an error which shows it. A carriage return ends a :help
command the same way, and is refused too.

Require it first, before anything keeps a reference to the function. Vimscript's own fnameescape() is not replaced:
":execute" with its result takes the line break as a part of the name.
]]
local fnameescape = vim.fn.fnameescape

---@param name string
---@return string
---@diagnostic disable-next-line: duplicate-set-field
vim.fn.fnameescape = function(name)
    if type(name) == "string" and name:find("[\r\n]") then
        error("a line break in a name: " .. vim.inspect(name), 2)
    end
    return fnameescape(name)
end
