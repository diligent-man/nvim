--[[
Runs the main class and the tests of a Java buffer. Nothing goes through Maven or Gradle: jdtls has compiled the classes
and knows their classpath.
]]

---@class JavaRunner
---@field jdtls_dap fun(): table nvim-jdtls' debugging module
---@field dap fun(): table
---@field pick fun(): table nvim-dap's dialogs
---@field readiness Readiness
---@field notify fun(message: string, level?: integer)
local JavaRunner = {
    TESTS = { method = "test_nearest_method", class = "test_class" },
}

JavaRunner.__index = JavaRunner

---@param deps table the fields above
---@return JavaRunner
function JavaRunner.new(deps)
    return setmetatable({
        jdtls_dap = deps.jdtls_dap,
        dap = deps.dap,
        pick = deps.pick,
        readiness = deps.readiness,
        notify = deps.notify,
    }, JavaRunner)
end

--- The main class of the project, asked for if there are several
---@param debug? boolean whether breakpoints stop it
---@return void
function JavaRunner:main(debug)
    if not self.readiness:check(self.notify) then
        return
    end

    self.jdtls_dap()
        .fetch_main_configs({ config_overrides = not debug and { noDebug = true } or nil }, function(configs)
            if #configs == 0 then
                self.notify("No main class found", vim.log.levels.WARN)
                return
            end

            self.pick().pick_if_many(configs, "Main class: ", function(config)
                return config.name
            end, function(config)
                if config then
                    self.dap().run(config)
                end
            end)
        end)
end

---@param scope "method"|"class" the test at or above the cursor, or all of the class
---@param debug boolean whether breakpoints stop it
---@return void
function JavaRunner:test(scope, debug)
    if not self.readiness:check(self.notify) then
        return
    end

    self.jdtls_dap()[self.TESTS[scope]]({ config_overrides = not debug and { noDebug = true } or nil })
end

return {
    JavaRunner = JavaRunner,
}
