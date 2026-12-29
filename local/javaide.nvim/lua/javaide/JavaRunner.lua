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
---@field warn fun(message: string) for what the user asked and the file can't do
---@field last? {client: vim.lsp.Client, main: table} the main class which was run last, and its server
local JavaRunner = {
    TESTS = { method = "test_nearest_method", class = "test_class" },
    PREVIEW = "org.eclipse.jdt.core.compiler.problem.enablePreviewFeatures",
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
        warn = deps.warn,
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

---@param client vim.lsp.Client
---@param command string of jdtls or one of its add-ons
---@param arguments any
---@param done fun(result: any) not called after an error, which is shown
---@return void
function JavaRunner:ask(client, command, arguments, done)
    client:request("workspace/executeCommand", { command = command, arguments = arguments }, function(failed, result)
        if failed then
            self.notify("can't run: " .. failed.message, vim.log.levels.ERROR)
        else
            done(result)
        end
    end)
end

---@param mains {mainClass: string, projectName: string, filePath: string}[] those of the whole project
---@param file string
---@return {mainClass: string, projectName: string, filePath: string}[] those which are in the file
function JavaRunner:in_file(mains, file)
    local function real(path)
        return vim.uv.fs_realpath(path) or vim.fs.normalize(path)
    end

    local wanted = real(file)

    return vim.tbl_filter(function(main)
        return main.filePath ~= nil and real(main.filePath) == wanted
    end, mains or {})
end

--- The main class of the current file, asked for if it has several
---@param debug? boolean whether breakpoints stop it
---@return void
function JavaRunner:main(debug)
    local client = self:runnable()

    if not client then
        return
    end

    local file = vim.api.nvim_buf_get_name(0)

    self:ask(client, "vscode.java.resolveMainClass", nil, function(mains)
        local found = self:in_file(mains, file)

        if #found == 0 then
            self.warn("no main class in " .. vim.fs.basename(file))
            return
        end

        self.pick().pick_if_many(found, "Main class: ", function(main)
            return main.mainClass
        end, function(main)
            if main then
                self:launch(client, main, debug)
            end
        end)
    end)
end

--- nvim-dap's adapter adds the Java and the classpath. It asks for this one classpath only: nvim-jdtls' list of all main
--- classes asks for all at once, of which some fail on the first run of a server
---@param client vim.lsp.Client
---@param main {mainClass: string, projectName: string}
---@param debug? boolean
---@return void
function JavaRunner:launch(client, main, debug)
    self.last = { client = client, main = main }

    local settings = vim.json.encode({
        className = main.mainClass,
        projectName = main.projectName,
        inheritedOptions = true,
        expectedOptions = { [self.PREVIEW] = "enabled" },
    })

    self:ask(client, "vscode.java.checkProjectSettings", settings, function(preview)
        self.dap().run({
            type = "java",
            request = "launch",
            name = main.mainClass,
            mainClass = main.mainClass,
            projectName = main.projectName,
            cwd = client.config.root_dir,
            console = "integratedTerminal",
            noDebug = not debug or nil,
            vmArgs = preview == true and "--enable-preview" or nil,
        })
    end)
end

--- The main class which was run last, once more. From any window, so it is the server of that run which is asked
---@param debug boolean whether breakpoints stop it
---@return void
function JavaRunner:again(debug)
    local last = self.last

    if not last or last.client:is_stopped() then
        self.warn("run it from its file: there is no Java server to run it again")
    elseif self:is_saved(last.client) then
        self:launch(last.client, last.main, debug)
    end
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
