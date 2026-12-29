--[[
Wires the classes of javaide.nvim together. Only this file and init.lua name them and the plugins they use: a new build
tool or a new add-on of jdtls is a new entry in a list here.
]]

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
---@field keymaps JavaKeymaps
---@field session DebugSession
---@field activation Activation

-- beside the plugin's "lua" folder
local own_format_profile = vim.fs.joinpath(
    vim.fs.dirname(vim.fs.dirname(vim.fs.dirname(debug.getinfo(1, "S").source:sub(2)))),
    "misc",
    "eclipse-format.xml"
)

---@param options table see Options.lua
---@return JavaSupport
local function build(options)
    local data = options.data_dir

    local function notify(message, level)
        vim.notify("[java] " .. message, level or vim.log.levels.INFO)
    end

    local BuildTool = require("javaide.BuildTool").BuildTool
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

    local project_root = require("javaide.ProjectRoot").ProjectRoot.new({
        build_files = build_files,
        modules = require("javaide.MavenModules").MavenModules.new(),
    })

    local jdks = require("javaide.JdkCatalog").JdkCatalog.new({ jvm_dir = options.jdtls.jvm_dir })
    local lombok = require("javaide.Lombok").Lombok.new({
        repo = vim.fs.joinpath(vim.uv.os_homedir(), ".m2", "repository"),
        fallback_dir = vim.fs.joinpath(data, "java"),
        headless = #vim.api.nvim_list_uis() == 0,
    })

    local MasonBundle = require("javaide.MasonBundle").MasonBundle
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

    local bundle = require("javaide.SpringBundle").SpringBundle.new({
        extensions = function()
            return require("spring_boot").java_extensions()
        end,
    })

    if options.spring.enabled then
        table.insert(providers, bundle)
    end

    local ffi = require("ffi")
    pcall(ffi.cdef, "int flock(int fd, int operation);")

    local readiness = require("javaide.Readiness").Readiness.new()
    local messages = require("javaide.ServerMessages").ServerMessages.new({ notify = notify })

    local debugger

    local function dap()
        debugger:setup()
        return require("dap")
    end

    local function panel()
        debugger:setup()
        return require("dap-view")
    end

    local function warn(message)
        options.warn("[java] " .. message)
    end

    local runner = require("javaide.JavaRunner").JavaRunner.new({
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

    local run_window = require("javaide.RunWindow").RunWindow.new({
        runner = runner,
        dap = dap,
        handler = "v:lua.require'javaide'.click_run_window",
        warn = warn,
        height = options.run_window.height,
    })

    local command = require("javaide.RunCommand").RunCommand.new()
    debugger = require("javaide.DebuggerSetup").DebuggerSetup.new({
        dap = function()
            return require("dap")
        end,
        panel = function()
            return require("dap-view")
        end,
        command = command,
        run_window = run_window,
    })

    local goals = require("javaide.GoalRunner").GoalRunner.new({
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

    local session = require("javaide.DebugSession").DebugSession.new({
        dap = dap,
        panel = panel,
        runner = runner,
        run_window = run_window,
        input = vim.fn.input,
        notify = notify,
        port = options.debug.attach_port,
    })

    local keymaps = require("javaide.JavaKeymaps").JavaKeymaps.new({
        keys = options.keys,
        goals = goals,
        project_root = project_root,
        editor = require("javaide.Editor").Editor.new({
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
        session = session,
    })
    keymaps:global_keys()

    local config = require("javaide.ServerConfig").ServerConfig.new({
        workspace = require("javaide.Workspace").Workspace.new({
            base = vim.fs.joinpath(options.cache_dir, "jdtls"),
            lock = require("javaide.WorkspaceLock").WorkspaceLock.new({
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
        format_profile = options.jdtls.format_profile or own_format_profile,
        max_heap = options.jdtls.max_heap,
    })

    local preflight = require("javaide.Preflight").Preflight.new({
        has_command = function(name)
            return vim.fn.executable(name) == 1
        end,
        jdks = jdks,
        lombok = lombok,
        providers = providers,
        notify = notify,
        install_hint = options.jdtls.install_hint,
    })

    local activation

    local server = require("javaide.JdtServer").JdtServer.new({
        project_root = project_root,
        config = config,
        preflight = preflight,
        jdtls = function()
            activation:activate() -- also when it is the Spring server which starts it, from a configuration file
            return require("jdtls")
        end,
    })

    local classes = require("javaide.LibraryClass").LibraryClass.new({
        notify = notify,
        jdtls = function()
            return require("jdtls")
        end,
        clients = function()
            return vim.lsp.get_clients({ name = "jdtls" })
        end,
    })

    local spring = require("javaide.SpringBoot").SpringBoot.new({
        project_root = project_root,
        jdks = jdks,
        server = server,
        bundle = bundle,
        notify = notify,
        bridge = require("javaide.SpringBridge").SpringBridge.new({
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

    activation = require("javaide.Activation").Activation.new({
        debugger = debugger,
        load_jdtls = function()
            require("jdtls")
        end,
        classes = classes,
        server = server,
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
        command = command,
        keymaps = keymaps,
        session = session,
        activation = activation,
    }
end

return {
    build = build,
}
