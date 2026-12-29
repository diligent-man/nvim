--[[
Reads which folders each pom.xml builds as its modules, and follows those lists from a module up to the build which
takes it in. A parent pom is not such a build: only one which lists the module is.
]]

---@class MavenModules
---@field cache table<string, {stamp: string, listed: table<string, boolean>}> per pom.xml, as long as it is unchanged
local MavenModules = {
    -- A pom.xml is a file of the project: no more of it than this is ever read (real ones are under 100 KB)
    MAX_POM_BYTES = 1024 * 1024,
}

MavenModules.__index = MavenModules

---@return MavenModules
function MavenModules.new()
    return setmetatable({ cache = {} }, MavenModules)
end

---@param folder string
---@return boolean
function MavenModules:has_pom(folder)
    return vim.uv.fs_stat(vim.fs.joinpath(folder, "pom.xml")) ~= nil
end

--- The text without its XML comments. Found piece by piece: a pattern would look to the end again from every "<!--"
---@param text string
---@return string
function MavenModules:uncommented(text)
    local parts, from = {}, 1

    while from <= #text do
        local opening = text:find("<!--", from, true)

        if not opening then
            table.insert(parts, text:sub(from))
            break
        end

        table.insert(parts, text:sub(from, opening - 1))
        local _, closing = text:find("-->", opening + 4, true)
        from = closing and closing + 1 or #text + 1
    end

    return table.concat(parts)
end

---@param folder string
---@return table<string, boolean> the folders which the pom.xml of this folder lists, also those of its profiles
function MavenModules:listed(folder)
    local pom = vim.fs.joinpath(folder, "pom.xml")
    local stat = vim.uv.fs_stat(pom)

    if not stat or stat.type ~= "file" or stat.size > self.MAX_POM_BYTES then
        return {}
    end

    -- A build with hundreds of modules is looked through for every file which is opened
    local stamp = string.format("%d.%d.%d", stat.mtime.sec, stat.mtime.nsec, stat.size)
    local known = self.cache[pom]

    if known and known.stamp == stamp then
        return known.listed
    end

    local listed = {}
    local file = io.open(pom, "rb")

    if not file then
        return listed
    end

    local text = self:uncommented(file:read(self.MAX_POM_BYTES) or "")
    file:close()

    for content in text:gmatch("<module>([^<]*)</module>") do
        local name = vim.trim(content)
        local path = name:match("%.xml$") and vim.fs.dirname(name) or name -- a module may be named by its pom file
        listed[vim.fs.normalize(vim.fs.joinpath(folder, path), { expand_env = false })] = true
    end

    self.cache[pom] = { stamp = stamp, listed = listed }

    return listed
end

--- A folder which may hold an aggregator, and the folders right below it: a build is often kept in a subfolder of its
--- own, which lists its neighbours as "../name"
---@param folder string
---@return string[]
function MavenModules:candidates(folder)
    local below = {}

    for name, kind in vim.fs.dir(folder, { plain = true }) do
        if kind == "directory" then
            table.insert(below, vim.fs.joinpath(folder, name))
        end
    end

    table.sort(below)
    table.insert(below, 1, folder)

    return below
end

--- Looks in and right below each folder of the file which has a pom.xml, and in the folder the module is in. Of several
--- builds which list the module, the one found nearest to the top wins: a list deeper down often covers a part only, and
--- would split one project into several
---@param module string
---@param folders string[] nearest first
---@return string|nil the build which lists the module
function MavenModules:owner(module, folders)
    local beside = vim.fs.dirname(module)

    for index = #folders, 1, -1 do
        local folder = folders[index]

        if folder == beside or self:has_pom(folder) then
            for _, candidate in ipairs(self:candidates(folder)) do
                if candidate ~= module and self:listed(candidate)[module] then
                    return candidate
                end
            end
        end
    end
end

---@param module string a folder with a pom.xml
---@param folders string[] where to look: the folders of a file, nearest first, up to its repository's
---@return string the outermost build which takes the module in, the module itself when no pom lists it
function MavenModules:aggregator(module, folders)
    local seen = { [module] = true }

    while true do
        local owner = self:owner(module, folders)

        if not owner or seen[owner] then -- lists which name each other
            return module
        end

        seen[owner] = true
        module = owner
    end
end

return {
    MavenModules = MavenModules,
}
