require("utils.alias")


---@type table
local os_ops = require("ext_lua.os_ops")


---@type PyScriptCaller
local PyScriptCaller = require("utils.PyScriptCaller").PyScriptCaller


---@type string
local os_sep = os_ops.os_sep()

---@type string
local HOME = os.getenv("HOME") or os.getenv("USERPROFILE")

---@type string
local SPELL_PATH = VIMRUNTIME .. os_sep .. "spell"


---@type PyScriptCaller
local py_script_caller = PyScriptCaller.new(
    "lfs.py",
    "list_dir",
    {SPELL_PATH},
    "async",
    function(output)
        for k, v in pairs(output) do
            if k == "stdout" then
                for _, fname in ipairs(split(v, "\n")) do
                    if fname:match(".spl$") ~= nil then
                        ---@type string
                        local src = table.concat({SPELL_PATH, fname}, os_sep)

                        ---@type string
                        local dst = table.concat({HOME, ".vim", "spell"}, os_sep)

                        PyScriptCaller.new("lfs.py", "make_dirs", {dst}, "async", function(_) end):exec()

                        PyScriptCaller.new(
                            "lfs.py",
                            "make_symlink",
                            {src, table.concat({dst, fname}, os_sep)},
                            "async",
                            function(_) end
                        ):exec()
                    end
                end
            end
        end
    end
)

py_script_caller:exec()
