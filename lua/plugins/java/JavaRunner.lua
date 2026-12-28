--[[
Runs the main class and the tests of a Java buffer. Nothing goes through Maven or Gradle: jdtls has compiled the classes
and knows their classpath.
]]

---@class JavaRunner
---@field jdtls_dap fun(): table nvim-jdtls' debugging module
---@field dap fun(): table
---@field pick fun(): table nvim-dap's dialogs
---@field readiness Readiness
---@field client fun(): vim.lsp.Client|nil the Java server of the current buffer
---@field notify fun(message: string, level?: integer)
---@field pending {client: integer, number: integer}|nil the lookup of main classes which has not answered yet
---@field lookups integer how many were started
local JavaRunner = {
    TESTS = { method = "test_nearest_method", class = "test_class" },
    -- when to say that it takes long, and when to stop waiting: nvim-jdtls never answers after an error
    SLOW_MS = 1000,
    GIVE_UP_MS = 60000,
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
        client = deps.client,
        notify = deps.notify,
        lookups = 0,
    }, JavaRunner)
end

--- jdtls compiles what is on disk: a run of a changed buffer would be one of the old code
---@param client vim.lsp.Client
---@return boolean whether the files of the server are saved; says which is not
function JavaRunner:is_saved(client)
    local names = {}

    for bufnr in pairs(client.attached_buffers) do
        if vim.api.nvim_buf_is_loaded(bufnr) and vim.bo[bufnr].modified then
            table.insert(names, vim.fs.basename(vim.api.nvim_buf_get_name(bufnr)))
        end
    end

    if #names == 0 then
        return true
    end

    table.sort(names)
    local others = #names > 1 and " +" .. #names - 1 or ""
    self.notify("not saved: " .. names[1] .. others .. ". Save first", vim.log.levels.WARN)

    return false
end

---@return vim.lsp.Client|nil the server to run with, if it can run what is on screen
function JavaRunner:runnable()
    if not self.readiness:check(self.notify) then
        return
    end

    local client = self.client()

    if client and self:is_saved(client) then
        return client
    end
end

--- The main class of the project, asked for if there are several
---@param debug? boolean whether breakpoints stop it
---@return void
function JavaRunner:main(debug)
    local client = self:runnable()

    if not client then
        return
    end

    if self.pending and self.pending.client == client.id then
        self.notify("still looking for main classes")
        return
    end

    self.lookups = self.lookups + 1
    local number = self.lookups
    self.pending = { client = client.id, number = number }

    --- After a while, if this lookup is still the one which is waited for
    local function later(delay, action)
        vim.defer_fn(function()
            if self.pending and self.pending.number == number then
                action()
            end
        end, delay)
    end

    later(self.SLOW_MS, function()
        self.notify("looking for main classes")
    end)
    later(self.GIVE_UP_MS, function()
        self.pending = nil
    end)

    local overrides = { config_overrides = not debug and { noDebug = true } or nil }

    self.jdtls_dap().fetch_main_configs(overrides, function(configs)
        if self.pending and self.pending.number == number then
            self.pending = nil -- not that of a lookup which was started after this one was given up
        end

        if #configs == 0 then
            self.notify("No main class found", vim.log.levels.WARN)
            return
        end

        -- they come in the order the server answers: the same number has to mean the same class
        table.sort(configs, function(a, b)
            return a.name < b.name
        end)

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
    if not self:runnable() then
        return
    end

    self.jdtls_dap()[self.TESTS[scope]]({ config_overrides = not debug and { noDebug = true } or nil })
end

return {
    JavaRunner = JavaRunner,
}
