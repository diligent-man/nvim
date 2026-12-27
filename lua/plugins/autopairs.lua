return {
    "windwp/nvim-autopairs",
    branch = "master",
    commit = "23320e75953ac82e559c610bec5a90d9c6dfa743",
    pin = true,

    event = "InsertEnter",

    -- No "disable_filetype" here: an empty one would turn pairs on in Telescope prompts
    opts = {
        fast_wrap = {},
    },

    config = function(_, opts)
        require("nvim-autopairs").setup(opts)
    end,
}
