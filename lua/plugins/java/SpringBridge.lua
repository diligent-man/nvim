--[[
Passes what the Spring Boot server and jdtls ask of each other, between the two of the same project. There is one of
each per project; spring-boot.nvim takes the first it finds, so that a second project got no classpath, or the one of
another project.

How the classpath gets to the Spring server: jdtls, having imported the project, asks the editor to run
"vscode-spring-boot.ls.start"; the Spring server is told to listen; it asks for a classpath listener in jdtls; jdtls
then sends the classpath through the editor, as a command of the name the server chose.
]]

---@class SpringBridge
---@field clients fun(name: string): vim.lsp.Client[]
---@field client fun(id: integer): vim.lsp.Client|nil
---@field push_settings fun(client: vim.lsp.Client) makes the server index from source
---@field asked table<string, integer> by root, the jdtls which wants the classpath to be listened to
---@field pushes table<integer, {generation: integer, count: integer}>
local SpringBridge = {
    START = "vscode-spring-boot.ls.start",
    LISTEN = "sts.vscode-spring-boot.enableClasspathListening",
    -- the Spring server gives up on a classpath listener after 10 s
    TIMEOUT_MS = 8000,
    -- the settings go once the classpath events have been quiet this long, at most twice
    SETTLE_MS = 1500,
    MAX_PUSHES = 2,
    -- what the Spring server asks about Java, and the jdtls command which answers it
    JAVA = {
        ["sts/javaType"] = "sts.java.type",
        ["sts/javadocHoverLink"] = "sts.java.javadocHoverLink",
        ["sts/javaLocation"] = "sts.java.location",
        ["sts/javadoc"] = "sts.java.javadoc",
        ["sts/javaSearchTypes"] = "sts.java.search.types",
        ["sts/javaSearchPackages"] = "sts.java.search.packages",
        ["sts/javaSubTypes"] = "sts.java.hierarchy.subtypes",
        ["sts/javaSuperTypes"] = "sts.java.hierarchy.supertypes",
        ["sts/javaCodeComplete"] = "sts.java.code.completions",
        ["sts/project/gav"] = "sts.project.gav",
    },
}

SpringBridge.__index = SpringBridge

---@param deps table the fields above but "asked" and "pushes"
---@return SpringBridge
function SpringBridge.new(deps)
    return setmetatable({
        clients = deps.clients,
        client = deps.client,
        push_settings = deps.push_settings,
        asked = {},
        pushes = {},
    }, SpringBridge)
end

---@param id integer a client
---@param name string
---@return vim.lsp.Client|nil the client of this name with the same project
function SpringBridge:partner(id, name)
    local own = self.client(id)

    if not own then
        return
    end

    for _, client in ipairs(self.clients(name)) do
        if client.config.root_dir == own.config.root_dir then
            return client
        end
    end
end

---@param client vim.lsp.Client|nil
---@param command string
---@param argument any
---@return any result vim.NIL without one: a request of a server needs an answer
function SpringBridge:ask(client, command, argument)
    if not client then
        return vim.NIL
    end

    -- Neovim runs the handler of a server's request in a coroutine: waiting there leaves the keys being read, while
    -- jdtls, importing a project, can take seconds to answer
    local waiting = coroutine.running()
    local answered = false

    local function answer(result)
        if not answered then
            answered = true
            -- later, so that it is never resumed before it waits
            vim.schedule(function()
                coroutine.resume(waiting, result == nil and vim.NIL or result)
            end)
        end
    end

    local params = { command = command, arguments = argument }
    local sent = client:request("workspace/executeCommand", params, function(_, result)
        answer(result)
    end, 0)

    if not sent then
        return vim.NIL
    end

    vim.defer_fn(answer, self.TIMEOUT_MS)
    return coroutine.yield()
end

---@param spring vim.lsp.Client
---@param again boolean|nil off first: a server which listens already asks no other jdtls for a listener
---@return void
function SpringBridge:listen(spring, again)
    local function switch(on, after)
        spring:request("workspace/executeCommand", { command = self.LISTEN, arguments = { on } }, after)
    end

    if again then
        switch(false, function()
            switch(true)
        end)
    else
        switch(true)
    end
end

--- When a Spring server is up: its project's jdtls may have asked already
---@param spring vim.lsp.Client
---@return void
function SpringBridge:connect(spring)
    if self.asked[spring.config.root_dir] then
        self:listen(spring)
    end
end

--- Once the projects which arrive one by one have all arrived
---@param spring vim.lsp.Client
---@return void
function SpringBridge:settle(spring)
    local push = self.pushes[spring.id] or { generation = 0, count = 0 }
    self.pushes[spring.id] = push

    if push.count >= self.MAX_PUSHES then
        return
    end

    push.generation = push.generation + 1
    local generation = push.generation

    vim.defer_fn(function()
        if push.generation == generation and not spring:is_stopped() then
            push.count = push.count + 1
            self.push_settings(spring)
        end
    end, self.SETTLE_MS)
end

--- For the config of the Spring client, in place of the plugin's
---@return table<string, lsp.Handler>
function SpringBridge:handlers()
    local handlers = {
        ["sts/addClasspathListener"] = function(_, result, ctx)
            local id = result.callbackCommandId

            vim.lsp.commands[id] = function(argument)
                local spring = self.client(ctx.client_id)

                if spring then
                    spring:request("workspace/executeCommand", { command = id, arguments = argument })
                    self:settle(spring)
                end

                return vim.NIL
            end

            return self:ask(self:partner(ctx.client_id, "jdtls"), "sts.java.addClasspathListener", { id })
        end,
        ["sts/removeClasspathListener"] = function(_, result, ctx)
            local id = result.callbackCommandId
            vim.lsp.commands[id] = nil

            return self:ask(self:partner(ctx.client_id, "jdtls"), "sts.java.removeClasspathListener", { id })
        end,
    }

    for method, command in pairs(self.JAVA) do
        handlers[method] = function(_, result, ctx)
            return self:ask(self:partner(ctx.client_id, "jdtls"), command, result)
        end
    end

    return handlers
end

--- After the plugin's setup, whose command this replaces
---@return void
function SpringBridge:setup()
    vim.lsp.commands[self.START] = function(_, ctx)
        local jdtls = self.client(ctx.client_id)

        if jdtls then
            local before = self.asked[jdtls.config.root_dir]
            self.asked[jdtls.config.root_dir] = jdtls.id
            local spring = self:partner(ctx.client_id, "spring-boot")

            if spring then
                self:listen(spring, before ~= nil and before ~= jdtls.id)
            end
        end

        return vim.NIL
    end
end

return {
    SpringBridge = SpringBridge,
}
