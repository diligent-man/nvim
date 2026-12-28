--[[
Wires the Java classes together. This is the only file which names them and the plugins they use: a new build tool or a
new add-on of jdtls is a new entry in a list here.
]]

local built

---@class JavaSupport
---@field server JdtServer
---@field config ServerConfig
---@field readiness Readiness
---@field messages ServerMessages
---@field classes LibraryClass
---@field spring SpringBoot
---@field goals GoalRunner
---@field run_window RunWindow
---@field command RunCommand

---@return JavaSupport
local function build()
    local data = vim.fn.stdpath("data")
    local cache = vim.env.XDG_CACHE_HOME or vim.fs.joinpath(vim.uv.os_homedir(), ".cache")

    local function notify(message, level)
        vim.notify("[java] " .. message, level or vim.log.levels.INFO)
    end

    local BuildTool = require("plugins.java.BuildTool").BuildTool
    local tools = {
        BuildTool.new({ name = "Maven", build_files = { "pom.xml" }, wrapper = "mvnw", executable = "mvn" }),
        BuildTool.new({
            name = "Gradle",
            build_files = { "settings.gradle", "settings.gradle.kts", "build.gradle", "build.gradle.kts" },
            wrapper = "gradlew",
            executable = "gradle",
        }),
    }
    local build_files = vim.iter(tools)
        :map(function(tool)
            return tool.build_files
        end)
        :flatten()
        :totable()

    local project_root = require("plugins.java.ProjectRoot").ProjectRoot.new({
        build_files = build_files,
        modules = require("plugins.java.MavenModules").MavenModules.new(),
    })

    local jdks = require("plugins.java.JdkCatalog").JdkCatalog.new({ jvm_dir = "/usr/lib/jvm" })
    local lombok = require("plugins.java.Lombok").Lombok.new({
        repo = vim.fs.joinpath(vim.uv.os_homedir(), ".m2", "repository"),
        fallback_dir = vim.fs.joinpath(data, "java"),
        headless = #vim.api.nvim_list_uis() == 0,
    })

    local MasonBundle = require("plugins.java.MasonBundle").MasonBundle
    local share = vim.fs.joinpath(data, "mason", "share")
    local providers = {
        MasonBundle.new({
            share = share,
            package = "java-debug-adapter",
            version = "0.59.0",
            pattern = "^com%.microsoft%.java%.debug%.plugin%.jar$",
            commands = {
                "vscode.java.startDebugSession",
                "vscode.java.resolveClasspath",
                "vscode.java.resolveMainClass",
                "vscode.java.buildWorkspace",
                "vscode.java.fetchUsageData",
                "vscode.java.updateDebugSettings",
                "vscode.java.validateLaunchConfig",
                "vscode.java.resolveMainMethod",
                "vscode.java.inferLaunchCommandLength",
                "vscode.java.checkProjectSettings",
                "vscode.java.resolveElementAtSelection",
                "vscode.java.resolveBuildFiles",
                "vscode.java.isOnClasspath",
                "vscode.java.resolveJavaExecutable",
                "vscode.java.fetchPlatformSettings",
                "vscode.java.resolveClassFilters",
                "vscode.java.resolveSourceUri",
                "vscode.java.resolveInlineVariables",
            },
        }),
        MasonBundle.new({
            share = share,
            package = "java-test",
            version = "0.47.0",
            pattern = "%.jar$",
            exclude = { "com.microsoft.java.test.runner-jar-with-dependencies.jar", "jacocoagent.jar" },
            commands = {
                "vscode.java.test.get.testpath",
                "vscode.java.test.junit.argument",
                "vscode.java.test.generateTests",
                "vscode.java.test.findJavaProjects",
                "vscode.java.test.findTestPackagesAndTypes",
                "vscode.java.test.findDirectTestChildrenForClass",
                "vscode.java.test.findTestTypesAndMethods",
                "vscode.java.test.resolvePath",
                "vscode.java.test.findTestLocation",
                "vscode.java.test.navigateToTestOrTarget",
                "vscode.java.test.jacoco.getCoverageDetail",
            },
        }),
    }

    local bundle = require("plugins.java.SpringBundle").SpringBundle.new({
        extensions = function()
            return require("spring_boot").java_extensions()
        end,
    })
    table.insert(providers, bundle)

    local ffi = require("ffi")
    pcall(ffi.cdef, "int flock(int fd, int operation);")

    local readiness = require("plugins.java.Readiness").Readiness.new()
    local messages = require("plugins.java.ServerMessages").ServerMessages.new({ notify = notify })

    local function dap()
        return require("dap")
    end

    local function warn(message)
        require("utils.Notifier").Notifier.new():notify("[java] " .. message, "WARN")
    end

    local runner = require("plugins.java.JavaRunner").JavaRunner.new({
        jdtls_dap = function()
            return require("jdtls.dap")
        end,
        dap = dap,
        pick = function()
            return require("dap.ui")
        end,
        readiness = readiness,
        client = function()
            return vim.lsp.get_clients({ bufnr = 0, name = "jdtls" })[1]
        end,
        notify = notify,
        warn = warn,
    })

    local run_window = require("plugins.java.RunWindow").RunWindow.new({
        runner = runner,
        dap = dap,
        handler = "v:lua.require'plugins.java.Container'.click_run_window",
        warn = warn,
    })

    local goals = require("plugins.java.GoalRunner").GoalRunner.new({
        tools = tools,
        project_root = project_root,
        has_command = function(name)
            return vim.fn.executable(name) == 1
        end,
        input = vim.fn.input,
        terminal = function(argv, cwd)
            -- started in a hidden buffer and shown without going there: the user stays in the file, and nothing sets
            -- insert mode, in which what is typed ahead would become text
            local buf = vim.api.nvim_create_buf(true, false)
            vim.api.nvim_buf_call(buf, function()
                vim.fn.jobstart(argv, { term = true, cwd = cwd })
            end)
            local win = vim.api.nvim_open_win(buf, false, { split = "below", win = -1 })
            -- a terminal follows its output while the cursor is at its end
            vim.api.nvim_win_set_cursor(win, { vim.api.nvim_buf_line_count(buf), 0 })
        end,
        notify = notify,
    })

    local keymaps = require("plugins.java.JavaKeymaps").JavaKeymaps.new({
        goals = goals,
        project_root = project_root,
        editor = require("plugins.java.Editor").Editor.new({
            jdtls = function()
                return require("jdtls")
            end,
            clients = function(bufnr)
                return vim.lsp.get_clients({ bufnr = bufnr, name = "jdtls" })
            end,
            notify = notify,
        }),
        runner = runner,
        run_window = run_window,
        session = require("plugins.java.DebugSession").DebugSession.new({
            dap = dap,
            panel = function()
                return require("dap-view")
            end,
            runner = runner,
            run_window = run_window,
            input = vim.fn.input,
            notify = notify,
        }),
    })
    keymaps:global_keys()

    local config = require("plugins.java.ServerConfig").ServerConfig.new({
        workspace = require("plugins.java.Workspace").Workspace.new({
            base = vim.fs.joinpath(cache, "jdtls"),
            lock = require("plugins.java.WorkspaceLock").WorkspaceLock.new({
                -- 6 is LOCK_EX + LOCK_NB. Windows has no flock: there two editors still share the folder
                flock = function(fd)
                    return ffi.os == "Windows" or ffi.C.flock(fd, 6) == 0
                end,
            }),
        }),
        jdks = jdks,
        lombok = lombok,
        providers = providers,
        readiness = readiness,
        messages = messages,
        capabilities = function()
            -- vim.lsp.start() does not add the capabilities which the completion plugin registers for all servers
            local found, blink = pcall(require, "blink.cmp")
            return found and blink.get_lsp_capabilities() or {}
        end,
        on_attach = function(client, bufnr)
            keymaps:attach(client, bufnr)
        end,
        format_profile = vim.fs.joinpath(vim.fn.stdpath("config"), "misc", "java", "eclipse-format.xml"),
    })

    local preflight = require("plugins.java.Preflight").Preflight.new({
        has_command = function(name)
            return vim.fn.executable(name) == 1
        end,
        jdks = jdks,
        lombok = lombok,
        providers = providers,
        notify = notify,
    })

    local server = require("plugins.java.JdtServer").JdtServer.new({
        project_root = project_root,
        config = config,
        preflight = preflight,
        jdtls = function()
            return require("jdtls")
        end,
    })

    local classes = require("plugins.java.LibraryClass").LibraryClass.new({
        notify = notify,
        jdtls = function()
            return require("jdtls")
        end,
        clients = function()
            return vim.lsp.get_clients({ name = "jdtls" })
        end,
    })

    local spring = require("plugins.java.SpringBoot").SpringBoot.new({
        project_root = project_root,
        jdks = jdks,
        server = server,
        bundle = bundle,
        notify = notify,
        bridge = require("plugins.java.SpringBridge").SpringBridge.new({
            clients = function(name)
                return vim.lsp.get_clients({ name = name })
            end,
            client = vim.lsp.get_client_by_id,
            push_settings = function(client)
                require("spring_boot.settings").push(client)
            end,
        }),
        boot = {
            gate = function(bufnr, on_dir)
                require("spring_boot.launch").root_dir(bufnr, on_dir)
            end,
            has_dependency = function(root)
                return require("spring_boot.util").has_spring_boot_dependency(root)
            end,
            setup = function(opts)
                require("spring_boot").setup(opts)
            end,
            ready = function(client)
                require("spring_boot.util").boot_ls_init(client)
            end,
        },
    })

    return {
        server = server,
        config = config,
        readiness = readiness,
        messages = messages,
        classes = classes,
        spring = spring,
        goals = goals,
        run_window = run_window,
        command = require("plugins.java.RunCommand").RunCommand.new(),
    }
end

--- The wired objects, built on first use
---@return JavaSupport
local function get()
    built = built or build()
    return built
end

--- A click on a button of the Run window's bar, which can only name a function
---@param button integer
---@return void
local function click_run_window(button)
    get().run_window:click(button)
end

return {
    get = get,
    click_run_window = click_run_window,
}
