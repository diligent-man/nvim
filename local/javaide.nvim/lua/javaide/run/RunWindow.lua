--[[
The Run tool window, as in IntelliJ: the output of the program which was run or debugged last, under a bar of buttons to
run it again, debug it and stop it. nvim-dap makes the program's terminal; this only shows and hides it, so the output is
there until the next run.
]]

---@class RunWindow
---@field runner JavaRunner
---@field dap fun(): table
---@field handler string the Vim function which a click on a button calls, with the button's number
---@field warn fun(message: string)
---@field session? table the run which is shown
---@field buf? integer its terminal
---@field win? integer
---@field height number of the screen
local RunWindow = {
    HEIGHT = 0.3, -- of the screen
    WAIT_MS = 3000, -- for a program to end
    BUTTONS = {
        { label = "Rerun", method = "rerun" },
        { label = "Debug", method = "debug" },
        { label = "Stop", method = "stop" },
    },
}

RunWindow.__index = RunWindow

---@param deps table the fields above
---@return RunWindow
function RunWindow.new(deps)
    return setmetatable({
        runner = deps.runner,
        dap = deps.dap,
        handler = deps.handler,
        warn = deps.warn,
        height = deps.height or RunWindow.HEIGHT,
    }, RunWindow)
end

---@param session table of nvim-dap, with the terminal of its program
---@return void
function RunWindow:show(session)
    self.session = session
    self.buf = session.term_buf
    self:close() -- a terminal fits the window when it is shown in a new one
    self:open()

    vim.api.nvim_create_autocmd("TermClose", {
        group = vim.api.nvim_create_augroup("java_run_window", {}),
        buffer = self.buf,
        callback = vim.schedule_wrap(function()
            self:scroll()
        end),
    })
end

--- Show the end of the output. A running program writes at the last line of its terminal, which the window follows
--- while the cursor is there. One which has ended may have left empty lines below its output, which is then higher up
--- than the window reaches
---@return void
function RunWindow:scroll()
    if not self:is_open() or vim.api.nvim_win_get_buf(self.win) ~= self.buf then
        return
    end

    vim.api.nvim_win_call(self.win, function()
        local running = vim.fn.jobwait({ vim.bo.channel }, 0)[1] == -1
        local last = running and vim.api.nvim_buf_line_count(0) or vim.fn.prevnonblank(vim.fn.line("$"))

        vim.api.nvim_win_set_cursor(0, { math.max(last, 1), 0 })
        vim.cmd("normal! zb")
    end)
end

---@return boolean whether the window is in this tab
function RunWindow:is_open()
    return self.win ~= nil
        and vim.api.nvim_win_is_valid(self.win)
        and vim.api.nvim_win_get_tabpage(self.win) == vim.api.nvim_get_current_tabpage()
end

---@return void
function RunWindow:toggle()
    if self:is_open() then
        self:close()
    elseif self.buf and vim.api.nvim_buf_is_valid(self.buf) then
        self:close() -- it may be in another tab
        self:open()
    else
        self.warn("nothing has been run yet")
    end
end

---@return void
function RunWindow:open()
    if self:is_open() then -- it is the only window, which could not be closed
        vim.api.nvim_win_set_buf(self.win, self.buf)
    else
        self.win = vim.api.nvim_open_win(self.buf, false, {
            split = "below",
            win = -1,
            height = math.floor(vim.o.lines * self.height),
        })
    end

    local options = vim.wo[self.win][0]
    options.number = false
    options.relativenumber = false
    options.signcolumn = "no"
    options.winfixheight = true
    options.winbar = self:winbar()
    self:scroll()
end

--- The output stays in its terminal
---@return void
function RunWindow:close()
    -- the last window can't be closed: it stays the Run window
    if not self.win or not vim.api.nvim_win_is_valid(self.win) or pcall(vim.api.nvim_win_close, self.win, true) then
        self.win = nil
    end
end

---@return string a 'statusline' string
function RunWindow:winbar()
    local config = self.session.config
    local name = config.name == config.mainClass and config.name:match("[^.]*$") or config.name
    local kind = config.noDebug and "Run" or "Debug"
    -- the name of a configuration from a project's launch.json is text: "%{...}" in it is not run
    local parts = { (" %s: %s   "):format(kind, (name:gsub("%%", "%%%%"))) }

    for number, button in ipairs(self.BUTTONS) do
        table.insert(parts, ("%%%d@%s@[%s]%%X "):format(number, self.handler, button.label))
    end

    return table.concat(parts)
end

---@param number integer of the button in the bar
---@return void
function RunWindow:click(number)
    self[self.BUTTONS[number].method](self)
end

--- The program of a launched session. The debugger alone does not end it: java-debug only lets go of one which it has
--- not started itself, and this one nvim-dap started in its terminal
---@param session? table of nvim-dap; one which was attached to has no terminal
---@return void
function RunWindow:kill(session)
    local buf = session and session.term_buf

    if buf and vim.api.nvim_buf_is_valid(buf) then
        local job = vim.bo[buf].channel

        vim.fn.jobstop(job)
        vim.fn.jobwait({ job }, self.WAIT_MS) -- the next run may need its port
    end
end

--- End the program and its session, if they still run
---@param done? fun() called once it has ended
---@return void
function RunWindow:stop(done)
    done = done or function() end
    -- first: a program which is let go of at a breakpoint runs on
    self:kill(self.session)

    if not self.session or self.session.closed then
        done()
        return
    end

    local dap = self.dap()
    dap.set_session(self.session)
    dap.terminate({ on_done = vim.schedule_wrap(done) })
end

---@return void
function RunWindow:rerun()
    self:stop(function()
        self.runner:again(false)
    end)
end

---@return void
function RunWindow:debug()
    self:stop(function()
        self.runner:again(true)
    end)
end

return {
    RunWindow = RunWindow,
}
