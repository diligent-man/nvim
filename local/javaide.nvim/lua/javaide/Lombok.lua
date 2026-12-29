--[[
The Lombok jar jdtls runs with, so that it knows the members Lombok generates. Maven has usually downloaded one for
the projects already; where it has not, a pinned version is downloaded from Maven Central and checked.
]]

---@class Lombok
---@field repo string Maven's local repository
---@field fallback_dir string where a downloaded jar goes
---@field headless boolean whether the editor runs without a screen: then nothing is downloaded
---@field downloading boolean?
local Lombok = {
    VERSION = "1.18.46",
    SHA256 = "01f7b1a015e33e2b62d5f5f37053306357ab1415fd181fcba7794f5d198c1126",
    URL = "https://repo1.maven.org/maven2/org/projectlombok/lombok",
}

Lombok.__index = Lombok

---@param deps {repo: string, fallback_dir: string, headless: boolean}
---@return Lombok
function Lombok.new(deps)
    return setmetatable({ repo = deps.repo, fallback_dir = deps.fallback_dir, headless = deps.headless }, Lombok)
end

---@param path string
---@return boolean
function Lombok:is_file(path)
    local stat = vim.uv.fs_stat(path)

    return stat ~= nil and stat.type == "file"
end

---@return string the file name of the pinned version
function Lombok:file_name()
    return "lombok-" .. self.VERSION .. ".jar"
end

--- The jar of the newest version Maven has
---@return string|nil
function Lombok:from_maven()
    local folder = vim.fs.joinpath(self.repo, "org", "projectlombok", "lombok")
    local newest, jar

    for name, kind in vim.fs.dir(folder, { plain = true }) do
        local version = kind == "directory" and vim.version.parse(name)
        local path = vim.fs.joinpath(folder, name, "lombok-" .. name .. ".jar")

        if version and self:is_file(path) and (not newest or vim.version.gt(version, newest)) then
            newest, jar = version, path
        end
    end

    return jar
end

---@return string|nil
function Lombok:jar()
    local downloaded = vim.fs.joinpath(self.fallback_dir, self:file_name())

    return self:from_maven() or (self:is_file(downloaded) and downloaded or nil)
end

--- Run a program and give its result on the main loop, also when it can't be started
---@param command string[]
---@param done fun(result: vim.SystemCompleted)
function Lombok:spawn(command, done)
    local started, reason = pcall(vim.system, command, { text = true }, vim.schedule_wrap(done))

    if not started then
        done({ code = -1, signal = 0, stderr = tostring(reason) })
    end
end

--- Download the pinned version. It is written under another name and kept only when its checksum is right. While one
--- download runs, another call does nothing
---@param done fun(ok: boolean, message: string)
function Lombok:download(done)
    if self.headless or self.downloading then
        return
    end

    local made, reason = pcall(vim.fn.mkdir, self.fallback_dir, "p")

    if not made then
        done(false, string.format("can't make %s: %s", self.fallback_dir, reason))
        return
    end

    self.downloading = true
    local target = vim.fs.joinpath(self.fallback_dir, self:file_name())
    local part = string.format("%s.%d.part", target, vim.uv.os_getpid())

    local function finish(ok, message)
        self.downloading = false
        done(ok, message)
    end

    local function fail(message)
        os.remove(part)
        finish(false, message)
    end

    -- The limits of scripts/install_jdtls.sh: give up on a server which does not answer or stalls
    local curl = {
        "curl",
        "-fsSL",
        "--connect-timeout",
        "20",
        "--speed-limit",
        "1000",
        "--speed-time",
        "60",
        "-o",
        part,
        string.format("%s/%s/%s", self.URL, self.VERSION, self:file_name()),
    }

    self:spawn(curl, function(got)
        if got.code ~= 0 then
            fail(string.format("curl failed (exit %d): %s", got.code, vim.trim(got.stderr or "")))
            return
        end

        self:spawn({ "sha256sum", part }, function(sum)
            if sum.code ~= 0 then
                fail(string.format("sha256sum failed (exit %d): %s", sum.code, vim.trim(sum.stderr or "")))
                return
            end

            if not vim.startswith(sum.stdout, self.SHA256) then
                fail("the checksum of the download is not the expected one")
                return
            end

            local renamed, why = os.rename(part, target)

            if not renamed then
                fail(tostring(why))
                return
            end

            finish(true, target)
        end)
    end)
end

return {
    Lombok = Lombok,
}
