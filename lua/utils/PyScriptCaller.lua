require("utils.alias")


---@type StdPath
local StdPath = require("utils.StdPath").StdPath

---@return Notifier
local Notifier = require("utils.Notifier").Notifier


---@return table
local os_ops = require("ext_lua.os_ops")


---@type string
local os_sep = os_ops.os_sep()


---@type StdPath
local std_path = StdPath.new()


---@class PyScriptCaller
---@field __fn string
---@field __args nil | table
---@field __module string
---@field __async_callback function
---@field __run_mode string "sync" | "async"
---@field __run_result nil | table
---@field __notifier Notifier
---@field __default_module_path string
local PyScriptCaller = {
    __fn = nil,
    __args = nil,
    __module = nil,
    __async_callback = nil,

    __run_mode = "sync",
    __run_result = nil,
    __notifier = Notifier.new(),
    __default_module_path = table.concat({ std_path.config, "py" }, os_sep),
}

PyScriptCaller.__index = PyScriptCaller


---@param module string
---@param fn string
---@param args nil | table
---@param run_mode string "sync" | "async"
---@param async_callback nil | function
---@return PyScriptCaller
function PyScriptCaller.new(module, fn, args, run_mode, async_callback)
    module = module or nil
    fn = fn or nil
    args = args or nil
    async_callback = async_callback or nil

    assert(module ~= nil, "Module name must be specified.")
    assert(fn ~= nil, "Fn name must be specified.")
    assert(run_mode == "sync" or run_mode == "async", "Run mode should be \"sync\" or \"async\".")

    if args ~= nil then
        assert(type(args) == "table", "Function args should be a string separated by spaces.")
    end

    if run_mode == "async" then
        assert(async_callback ~= nil and type(async_callback) == "function", "Async callback must be provided in case of run mode is async.")
    end

    local obj = setmetatable({}, PyScriptCaller)

    obj.__fn = fn
    obj.__args = args
    obj.__module = table.concat({ obj.__default_module_path, module }, os_sep)

    obj.__run_mode = run_mode
    obj.__async_callback = async_callback
    return obj
end


---@return void
function PyScriptCaller:exec(opts)
    opts = opts or { text = true }
    local cmd = { "python3", self.__module, self.__fn }

    if self.__args ~= nil then
        cmd = list_extend(cmd, self.__args)
    end

    if self.__run_mode == "sync" then
        local output = system(cmd, opts):wait()

        ---@type table
        self.__run_result = output
    else
        system(cmd, opts, self.__async_callback)
    end
end


---@return table has "code", "signal", "stdout", and "stderr" fields
function PyScriptCaller:get_result()
    return self.__run_result
end

return {
    PyScriptCaller = PyScriptCaller
}

