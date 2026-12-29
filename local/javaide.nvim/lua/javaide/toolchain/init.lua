--[[
What jdtls runs with and on: the JDKs, the Lombok jar and the jars of its add-ons, and the check that they are there. A
new add-on from Mason is one more entry in the list here.
]]

---@param deps {options: table, notify: fun(message: string, level?: integer), providers: table[]} "providers": add-ons
--- which are not from here, each like a MasonBundle
---@return {jdks: JdkCatalog, lombok: Lombok, providers: table[], preflight: Preflight}
local function build(deps)
    local options = deps.options
    local jdks = require("javaide.toolchain.JdkCatalog").JdkCatalog.new({ jvm_dir = options.jdtls.jvm_dir })
    local lombok = require("javaide.toolchain.Lombok").Lombok.new({
        repo = vim.fs.joinpath(vim.uv.os_homedir(), ".m2", "repository"),
        fallback_dir = vim.fs.joinpath(options.data_dir, "java"),
        headless = #vim.api.nvim_list_uis() == 0,
    })

    local MasonBundle = require("javaide.toolchain.MasonBundle").MasonBundle
    local share = vim.fs.joinpath(options.data_dir, "mason", "share")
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
    vim.list_extend(providers, deps.providers)

    local preflight = require("javaide.toolchain.Preflight").Preflight.new({
        has_command = function(name)
            return vim.fn.executable(name) == 1
        end,
        jdks = jdks,
        lombok = lombok,
        providers = providers,
        notify = deps.notify,
        install_hint = options.jdtls.install_hint,
    })

    return { jdks = jdks, lombok = lombok, providers = providers, preflight = preflight }
end

return {
    build = build,
}
