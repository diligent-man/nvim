---@type string
local LOCAL_BIN = vim.fn.expand("~/.local/bin")


-- Tools installed for this config live in ~/.local/bin (tree-sitter CLI, the jdtls wrapper).
-- A login shell only adds that folder to PATH if it existed at login, which on a fresh machine
-- it may not, so make sure Neovim (and the programs it starts) can see it.
-- Call it before checking for one of those tools; it is cheap and idempotent.
---@return void
local function ensure_local_bin_on_path()
    local path = vim.env.PATH or ""
    if not (":" .. path .. ":"):find(":" .. LOCAL_BIN .. ":", 1, true) then
        vim.env.PATH = LOCAL_BIN .. ":" .. path
    end
end


return {
    LOCAL_BIN = LOCAL_BIN,
    ensure_local_bin_on_path = ensure_local_bin_on_path,
}
