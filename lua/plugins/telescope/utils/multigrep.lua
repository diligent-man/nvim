local pickers = require("telescope.pickers")
local finders = require("telescope.finders")
local make_entry = require("telescope.make_entry")
local conf = require("telescope.config").values

local live_multigrep = function(opts)
    if vim.fn.executable("rg") == 0 then
        vim.notify('Live Multigrep needs ripgrep: no "rg" program on the PATH', vim.log.levels.WARN)
        return
    end

    opts = opts or {}
    opts.cwd = opts.cwd or vim.uv.cwd()

    local finder = finders.new_async_job({
        command_generator = function(prompt)
            if not prompt or prompt == "" then
                return nil
            end

            local pieces = vim.split(prompt, "  ")
            local args = { "rg" }

            if pieces[1] then
                table.insert(args, "-e")
                table.insert(args, pieces[1])
            end

            if pieces[2] then
                table.insert(args, "-g")
                table.insert(args, pieces[2])
            end

            return vim.list_extend(args, {
                "--color=never", -- according to vimgrep_arguments in doc
                "--no-heading", -- according to vimgrep_arguments in doc
                "--with-filename", -- according to vimgrep_arguments in doc
                "--line-number", -- according to vimgrep_arguments in doc
                "--column", -- according to vimgrep_arguments in doc
                "--smart-case",
                "--trim",
            })
        end,
        entry_maker = make_entry.gen_from_vimgrep(opts),
        cwd = opts.cwd,
    })

    pickers
        .new(opts, {
            debounce = 100,
            prompt_title = "Multi Grep",
            finder = finder,
            previewer = conf.grep_previewer(opts),
            sorter = require("telescope.sorters").empty(),
        })
        :find()
end

return {
    live_multigrep = live_multigrep,
}
