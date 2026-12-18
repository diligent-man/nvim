--[[
    Although this script contains all local-to-buffer options, but all of them should be set
globally via vim.o in lieu of vim.bo

Finding regex: \s\s\slocal to buffer\s\s.
Use with Regular Expression Search in Chrome
]]
local o = vim.opt


---------------------------------------------------------------------------------------------------------------------------
--- Scrolling ---
o.scrollback = 10000 -- max lines kept beyond the visible screen & deleted if new lines exceed this limit. Only terminal buffer
------------------------------------------------------------------------------------------------------------------------

------------------------------------------------------------------------------------------------------------------------
--- Indentation ---
o.tabstop = 4
o.shiftwidth = 4 -- Indent have width of 4
o.softtabstop = -1 -- # cols for a <Tab>. O for off feature
o.expandtab = not vim.go.binary -- convert <Tab> to <Space>, except in binary mode (-b): the bytes stay as typed
-- 'smartindent' is off, as in Neovim: it is a C-like rule (indent after "{" and after a line starting with a word of
-- 'cinwords', "#" to column 0) which makes a staircase of prose, commit messages and settings files. Languages have
-- an indent script, or 'cindent'; PowerShell has none that suffices, so it gets the option (below)
vim.api.nvim_create_autocmd("FileType", {
    group = vim.api.nvim_create_augroup("SmartindentFor", { clear = true }),
    pattern = "ps1",
    desc = "smartindent where no indent script does the job",
    callback = function(args)
        vim.bo[args.buf].smartindent = true
    end,
})

o.indentexpr = ""
o.indentkeys = "0{,0},0),0],:,0#,!^F,o,O,e"

o.cindent = false
o.cinkeys = "0{,0},0),0],:,0#,!^F,o,O,e"
---------------------------------------------------------------------------------------------------------------------------


---------------------------------------------------------------------------------------------------------------------------
--- Indentation ---
o.spellcapcheck = "[.?!]\\_[\\])'\"\\t ]\\+"
o.spellfile = ""
o.spelllang = "en"
o.spelloptions = ""
---------------------------------------------------------------------------------------------------------------------------


--bo.binary -- left as default (-b)
o.bomb = false
o.bufhidden = ""
o.buflisted = true
o.buftype = ""
--bo.busy = 0
--bo.channel = 0

o.cinoptions = ""
o.cinscopedecls = "public,protected,private"
o.cinwords = "if,else,while,do,for,switch"
o.comments = "s1:/*,mb:*,ex:*/,://,b:#,:%,:XCOMM,n:>,fb:-,fb:•"
o.commentstring = ""
o.complete = ".,w,b,u,t"
o.completefunc = ""
o.completeslash = ""
o.copyindent = false
o.endoffile = false
o.endofline = true

--bo.fileencoding -- left as default (-b; setting it fails with -M)
--bo.fileformat  -- left as default
o.filetype = ""
o.fixendofline = true
o.formatexpr = ""
o.formatlistpat = "^\\s*\\d\\+[\\]:.)}\\t ]\\s*"
o.formatoptions = "tcqj"
--bo.iminsert -- left as default (-H)
o.imsearch = -1
o.includeexpr = ""

o.infercase = false
o.iskeyword = "@,48-57,_,192-255"
--bo.keymap -- left as default (-H)
-- 'lisp' left at its default (off): when set, Vim ignores 'indentexpr', so `=` and auto-indent
-- would use Lisp rules in every filetype.
o.matchpairs = "(:),{:},[:]"
--bo.modeline -- left as default
--bo.modifiable -- left as default (-M)
--bo.modified -- left as default
o.nrformats = "bin,hex"
o.omnifunc = ""
o.preserveindent = false
o.quoteescape = "\\"
--bo.readonly -- left as default (-R)

o.suffixesadd = ""
--bo.swapfile -- left as default (--cmd "set noswapfile")
o.synmaxcol = 3000
o.syntax = ""

o.tagfunc = ""
o.textwidth = 0
o.undofile = false
o.varsofttabstop = ""
o.vartabstop = ""
o.wrapmargin = 0
