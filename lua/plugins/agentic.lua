-- Claude Code chat sidebar, talks to the CLI agent through ACP
-- Needs: npm i -g @agentclientprotocol/claude-agent-acp (and `asdf reshim nodejs`)
return {
    "carlos-algms/agentic.nvim",

    opts = { provider = "claude-agent-acp" },

    keys = {
        { "<leader>aa", function() require("agentic").toggle() end, desc = "Toggle chat" },
        {
            "<leader>as",
            function() require("agentic").add_selection_or_file_to_context() end,
            mode = { "n", "v" },
            desc = "Add file/selection",
        },
        { "<leader>an", function() require("agentic").new_session() end, desc = "New session" },
        { "<leader>ar", function() require("agentic").restore_session() end, desc = "Resume session" },
        { "<leader>ad", function() require("agentic").add_current_line_diagnostics() end, desc = "Add line diagnostic" },
    }
}
