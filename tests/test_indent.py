"""Indentation while code is being typed (review: SYN-3)."""
import os

from drive import ESC, Nvim, workdir, write

ALT_J, ALT_K = "\x1bj", "\x1bk"


def lines_of(nvim: Nvim) -> list:
    return nvim.lua("return vim.api.nvim_buf_get_lines(0, 0, -1, false)")


def typed(name: str, lines: list) -> list:
    """Type the lines into a new file, without their indentation, and then "Z" on the next one. Nothing closes the
    block which is open: the brackets of nvim-autopairs are off, and the completion menu, which would take <CR>."""
    folder = workdir("indent")
    write(os.path.join(folder, name), "")

    with Nvim(name, cwd=folder, settle=3) as nvim:
        nvim.lua("require('nvim-autopairs').disable() vim.b.completion = false")
        nvim.send("i", 0.2)
        for line in lines:
            nvim.send(line, 0.1)
            nvim.send("\r", 0.3)
        nvim.send("Z", 0.3)
        nvim.send(ESC, 0.3)
        return lines_of(nvim)


def check(name: str, expected: list):
    """Typing the expected lines gives them back indented as here, which is what "nvim --clean" does (at width 4)."""
    result = typed(name, [line.strip() for line in expected])
    assert result == expected + [expected[-1][: len(expected[-1]) - len(expected[-1].lstrip())] + "Z"], result


def test_unfinished_lua():
    check("f.lua", ["local function f()", "    if x then", "        g()", "        h()"])


def test_unfinished_cmake():
    result = typed("CMakeLists.txt", ["foreach(x a b)", "if(x)", "message(${x})", "else()", "message(no)"])
    assert result == ["foreach(x a b)", "    if(x)", "        message(${x})", "    else()", "        message(no)",
                      "        Z"], result


def test_unfinished_c():
    check("f.c", ["int f(int a) {", "    if (a) {", "        g(a);", "        return 1;"])


def test_unfinished_cpp():
    check("f.cpp", ["namespace n {", "    void f() {", "        g();"])


def test_unfinished_powershell():
    check("f.ps1", ["function F {", "    param($a)", "    if ($a) {", "        Write-Host $a", "        Write-Host $a"])


def test_unfinished_html():
    check("f.html", ["<div>", "    <p>", "    text", "    more"])


def test_unfinished_xml():
    check("f.xml", ["<a>", "    <b>", "        <c>1</c>", "        <d/>"])


def test_markdown_keeps_indentation():
    folder = workdir("indent")
    lines = ["1. numbered paragraph", "    continuation", "", "- item", "    - nested", "",
             "```python", "def f():", "    return 1", "```"]
    write(os.path.join(folder, "f.md"), "\n".join(lines) + "\n")

    with Nvim("f.md", cwd=folder, settle=3) as nvim:
        nvim.lua("vim.b.completion = false")

        # a new line under an indented one
        for row, indent in ((2, "    "), (5, "    "), (9, "    ")):
            nvim.send(f"{row}G", 0.3)
            nvim.send("ox", 0.5)
            nvim.send(ESC, 0.5)
            line = nvim.lua("return vim.api.nvim_get_current_line()")
            assert line.startswith(indent) and line.rstrip().endswith("x"), (row, line)
            nvim.send("u", 0.5)
        assert lines_of(nvim) == lines

        # "==" and "=" over the file leave it as it is, inside the fence and in the lists
        nvim.send("9G==", 0.5)
        assert lines_of(nvim) == lines
        nvim.send("gg=G", 0.8)
        assert lines_of(nvim) == lines

        # and so does moving lines, in all three modes
        moved = lines[:7] + ["    return 1", "def f():"] + lines[9:]
        for enter in ("", "I", "V"):
            nvim.send("9G", 0.3)
            nvim.send(enter, 0.3)
            nvim.send(ALT_K, 1)
            assert lines_of(nvim) == moved, (enter, lines_of(nvim), nvim.messages())
            nvim.send(ALT_J, 1)
            assert lines_of(nvim) == lines, (enter, lines_of(nvim), nvim.messages())
            if enter:
                nvim.send(ESC, 0.5)

        # the rule goes with the filetype
        nvim.send(":set filetype=text\r", 1)
        assert nvim.lua("return vim.bo.indentexpr") == "", nvim.lua("return vim.bo.indentexpr")


# Without an indent rule, "=" indents as for C: moving a line must not reindent it there
def test_moving_lines_without_an_indent_rule_keeps_their_indentation():
    lines = ["one:", "    two", "        three", "four"]

    for name in ("f.txt", "f.ps1", "f.toml", "f.conf"):
        folder = workdir("indent")
        write(os.path.join(folder, name), "\n".join(lines) + "\n")

        with Nvim(name, cwd=folder, settle=3) as nvim:
            moved = ["one:", "        three", "    two", "four"]
            for enter in ("", "I", "V"):
                nvim.send("3G", 0.3)
                nvim.send(enter, 0.3)
                nvim.send(ALT_K, 1)
                assert lines_of(nvim) == moved, (name, enter, lines_of(nvim), nvim.messages())
                nvim.send(ALT_J, 1)
                assert lines_of(nvim) == lines, (name, enter, lines_of(nvim), nvim.messages())
                if enter:
                    nvim.send(ESC, 0.5)


# CORE-30: 'smartindent' is for C-like text; plain files indent as stock Neovim does ------------------------------------
def test_plain_text_and_settings_files_get_no_staircase():
    prose = ["if you want this", "then do it", "for example", "do not forget"]
    assert typed("notes.txt", prose) == prose + ["Z"]
    assert typed("COMMIT_EDITMSG", prose) == prose + ["Z"]  # gitcommit
    assert typed("f.conf", ["server {", "listen 80;", "location / {", "root x;"]) == \
        ["server {", "listen 80;", "location / {", "root x;", "Z"]

    for name in ("f.toml", "f.conf", "notes.txt"):
        # a comment keeps the indentation of the line before it
        # (the line after it may continue the comment, as the filetype wants)
        assert typed(name, ["    key = 1", "# note"])[:2] == ["    key = 1", "    # note"], name


def test_powershell_keeps_smartindent():
    # it has no indent script of its own which does the job: the option is on there, and only there
    folder = workdir("indent")
    write(os.path.join(folder, "f.ps1"), "")
    write(os.path.join(folder, "f.txt"), "")

    with Nvim("f.ps1", cwd=folder, settle=3) as nvim:
        assert nvim.lua("return vim.bo.smartindent") is True
        nvim.send(":edit f.txt\r", 1.5)
        assert nvim.lua("return vim.bo.smartindent") is False
        nvim.send(":set filetype=ps1\r", 1)
        assert nvim.lua("return vim.bo.smartindent") is True

    check("f.ps1", ["function F {", "    param($a)", "    if ($a) {", "        Write-Host $a"])
