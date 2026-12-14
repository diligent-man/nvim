return {
    "neovim/nvim-lspconfig",
    branch = "master",
    version = "v2.4.0",
    pin = true,

    event = { "BufReadPre", "BufNewFile" },
}
