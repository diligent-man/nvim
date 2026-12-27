---@type string
local LOCAL_BIN = require("utils.constant").LOCAL_BIN

-- Tools installed for this config live in ~/.local/bin (tree-sitter CLI, the jdtls wrapper).
-- A login shell only adds that folder to PATH if it existed at login, which on a fresh machine
-- it may not, so make sure Neovim (and the programs it starts) can see it.
-- Call it before checking for one of those tools; it is cheap and idempotent.
---@return void
local function ensure_local_bin_on_path()
    local path = vim.env.PATH or ""
    local separator = vim.fn.has("win32") == 1 and ";" or ":"

    if not (separator .. path .. separator):find(separator .. LOCAL_BIN .. separator, 1, true) then
        vim.env.PATH = LOCAL_BIN .. separator .. path
    end
end

--- A full path as one file name, the way Neovim names a backup for a 'backupdir' ending in "//": the separators
--- written as "%", on Windows also the ":" of the drive
---@param path string
---@return string
local function encode_path(path)
    local separators = vim.fn.has("win32") == 1 and "[/\\:]" or "/"
    return (path:gsub(separators, "%%"))
end

return {
    encode_path = encode_path,
    ensure_local_bin_on_path = ensure_local_bin_on_path,
}
