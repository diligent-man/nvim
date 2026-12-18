-- Claude Code chat sidebar, talks to the CLI agent through ACP
-- Needs: npm i -g @agentclientprotocol/claude-agent-acp (and `asdf reshim nodejs`)
return {
    "carlos-algms/agentic.nvim",

    -- no release tags upstream, so pin the commit
    commit = "4750d6ce4298b3018dd67f975a1457afbeeaa09f",
    pin = true,

    config = function()
        require("plugins.agentic.keymap")
        require("plugins.agentic.plain_paths").install()

        ---@type UsageQuotaChecker
        local quota_checker = require("plugins.agentic.UsageQuotaChecker").UsageQuotaChecker.new()
        quota_checker:install()

        ---@type PromptHeader
        local prompt_header = require("plugins.agentic.PromptHeader").PromptHeader.new()

        require("agentic").setup({
            provider = "claude-agent-acp",

            headers = {
                chat = function(parts, session_state)
                    return quota_checker:header(parts, session_state)
                end,
                input = function(parts, session_state)
                    return prompt_header:header(parts, session_state)
                end,
            },
            hooks = {
                on_create_session_response = function()
                    quota_checker:fetch()
                end,
            },

            -- Alt keys in both modes, replacing the plugin's <localLeader>m and <localLeader>t
            keymaps = {
                widget = {
                    switch_model = { { "<A-m>", mode = { "n", "i" } } },
                    change_thought_level = { { "<A-t>", mode = { "n", "i" } } },
                },
            },

            acp_providers = {
                ["claude-agent-acp"] = {
                    default_mode = "default", -- "Manual"
                    initial_model = "sonnet", -- the adapter's ID for Sonnet, currently 5.5
                    default_thought_level = "high", -- effort

                    -- The plugin has no auto-compact option, so pass it to the agent
                    env = { CLAUDE_CODE_AUTO_COMPACT_WINDOW = "400000" },
                },
            },
        })
    end
}
