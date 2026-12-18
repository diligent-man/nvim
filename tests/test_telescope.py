"""Search: Telescope (review: telescope.md)."""
import os

from drive import DATA, ESC, HOME, Nvim, git, read, workdir, write

PREVIEW_LINES = """
    local text = {}
    for _, win in ipairs(vim.api.nvim_list_wins()) do
        if vim.api.nvim_win_get_config(win).relative ~= "" then
            vim.list_extend(text, vim.api.nvim_buf_get_lines(vim.api.nvim_win_get_buf(win), 0, 50, false))
        end
    end
    return table.concat(text, "\\n")
"""

SCREEN = """
    vim.cmd("redraw!")
    local rows = {}
    for row = 1, vim.o.lines do
        local cells = {}
        for column = 1, vim.o.columns do
            table.insert(cells, vim.fn.screenstring(row, column))
        end
        table.insert(rows, table.concat(cells))
    end
    return table.concat(rows, "\\n")
"""

OPEN_PICKER = """
    for _, buf in ipairs(vim.api.nvim_list_bufs()) do
        if vim.bo[buf].filetype == "TelescopePrompt" then
            local picker = require("telescope.actions.state").get_current_picker(buf)
            if picker and picker.manager then
                local values = {}
                for entry in picker.manager:iter() do
                    table.insert(values, entry.value or entry.text)
                end
                return { title = picker.prompt_title, values = values }
            end
        end
    end
"""


def preview(nvim: Nvim) -> str:
    """Open the file picker in the current folder and show the preview."""
    nvim.send(" fff", 2)
    nvim.send("\x10", 3)  # <C-p>
    return nvim.lua(PREVIEW_LINES)


# TEL-1 ----------------------------------------------------------------------------------------------------------------
def test_preview_runs_no_command():
    folder = workdir("preview")
    write(os.path.join(folder, "$(id>PWNED)"), "harmless content\n")

    with Nvim(cwd=folder, settle=4) as nvim:
        text = preview(nvim)

    assert not os.path.exists(os.path.join(folder, "PWNED")), "the file name ran a command"
    # The preview was built, so the mime check ran on that name
    assert "harmless content" in text, text


# TEL-4 ----------------------------------------------------------------------------------------------------------------
def test_preview_skips_huge_files():
    folder = workdir("preview")
    write(os.path.join(folder, "huge.txt"), "line of a huge file\n" * 1_500_000)  # 28 MB

    with Nvim(cwd=folder, settle=4) as nvim:
        text = preview(nvim)
        screen = nvim.lua(SCREEN)  # the message is virtual text

    assert "line of a huge file" not in text, text[:300]
    assert "File exceeds preview size limit" in screen, screen


# TEL-2 ----------------------------------------------------------------------------------------------------------------
def test_projects_are_searched_on_first_use():
    repository = os.path.join(HOME, "src", "group", "found-later")
    os.makedirs(repository)
    git(repository, "init", "-q")
    projects = os.path.join(DATA, "telescope-projects.txt")

    with Nvim(cwd=workdir("projects"), settle=4) as nvim:
        assert not os.path.exists(projects) or "found-later" not in read(projects), "scanned at startup"

        nvim.send(" fp", 3)
        picker = nvim.lua(OPEN_PICKER)
        assert picker and repository in picker["values"], picker


def test_project_search_depth():
    """The search counts down to ".git": with a max_depth of 20, repositories up to 19 levels below are listed."""
    found = {}
    for levels in (5, 19, 20):
        found[levels] = os.path.join(HOME, "src", *([f"deep{levels}"] * levels))
        os.makedirs(found[levels])
        git(found[levels], "init", "-q")

    with Nvim(cwd=workdir("projects"), settle=4) as nvim:
        nvim.send(" fp", 3)
        picker = nvim.lua(OPEN_PICKER)

    listed = {levels: path in picker["values"] for levels, path in found.items()}
    assert listed == {5: True, 19: True, 20: False}, listed


# TEL-3 ----------------------------------------------------------------------------------------------------------------
def test_setup_without_source_root():
    original = os.environ.pop("SOURCE_ROOT")
    try:
        with Nvim(cwd=workdir("noroot"), settle=4) as nvim:
            assert "SOURCE_ROOT" not in nvim.messages(), nvim.messages()
            values = nvim.lua("""
                require("telescope")
                local config = require("telescope.config").values
                return {
                    mode = config.initial_mode,
                    fzf = rawget(require("telescope._extensions").manager, "fzf") ~= nil,
                }
            """)
            assert values == {"mode": "normal", "fzf": True}, values

            nvim.send(" fp", 3)
            picker = nvim.lua(OPEN_PICKER)
            assert picker and picker["title"].startswith("Select a project"), (picker, nvim.messages())
    finally:
        os.environ["SOURCE_ROOT"] = original


# TEL-5 ----------------------------------------------------------------------------------------------------------------
def test_yaml_nodes_only_for_yaml():
    folder = workdir("yaml")
    write(os.path.join(folder, "plain.txt"), "just text\n")

    with Nvim("plain.txt", cwd=folder, settle=4) as nvim:
        nvim.send(" fy", 2)
        messages = nvim.messages()
        assert "attempt to" not in messages and "traceback" not in messages, messages
        assert "YAML" in messages, messages


def test_yaml_nodes_of_a_yaml_file():
    folder = workdir("yaml")
    write(os.path.join(folder, "a.yaml"), "one:\n  two: 2\nthree: 3\n")

    with Nvim("a.yaml", cwd=folder, settle=5) as nvim:
        nvim.send(" fy", 2)
        picker = nvim.lua(OPEN_PICKER)
        assert picker and picker["values"] == ["one", "one.two", "three"], (picker, nvim.messages())


# TEL-11
def test_yaml_entry_without_a_key():
    folder = workdir("yaml")
    write(os.path.join(folder, "a.yaml"), "a: 1\n: 2\nb:\n  : 3\n  c: 4\n")

    with Nvim("a.yaml", cwd=folder, settle=5) as nvim:
        nvim.send(" fy", 2)
        picker = nvim.lua(OPEN_PICKER)
        messages = nvim.messages()
        assert "traceback" not in messages, messages
        assert picker and picker["values"] == ["a", "b", "b.c"], (picker, messages)


def test_live_multigrep_arguments():
    # rg may not be installed: a stand-in records what the picker asks it for
    folder = workdir("grep")
    shim = workdir("shim")
    log = os.path.join(shim, "rg.log")
    write(os.path.join(shim, "rg"), f'#!/bin/sh\nprintf "%s\\n" "$@" > {log}\necho "a.txt:1:1:needle here"\n')
    os.chmod(os.path.join(shim, "rg"), 0o755)
    original = os.environ["PATH"]
    os.environ["PATH"] = f"{shim}:{original}"

    try:
        with Nvim(cwd=folder, settle=4) as nvim:
            nvim.send(" flg", 1.5)
            nvim.send("i")
            nvim.send("needle  *.txt", 2)
            picker = nvim.lua(OPEN_PICKER)
            nvim.send(ESC)
            assert picker and picker["values"] == ["a.txt:1:1:needle here"], (picker, nvim.messages())
    finally:
        os.environ["PATH"] = original

    assert read(log).splitlines() == [
        "-e", "needle", "-g", "*.txt", "--color=never", "--no-heading", "--with-filename", "--line-number",
        "--column", "--smart-case", "--trim",
    ]


# TEL-8: the file browser takes folders literally, but what is typed as an option still works ---------------------------
def test_file_browser_typed_folder_options():
    folder = workdir("options")
    write(os.path.join(folder, "sub", "a.txt"), "text\n")
    typed = {
        "path=%:p:h": os.path.join(folder, "sub", "a.txt"),
        "path=~/" + os.path.relpath(os.path.join(folder, "sub"), HOME): os.path.join(folder, "sub", "a.txt"),
        "cwd=sub": os.path.join(folder, "sub", "a.txt"),
    }

    for option, listed in typed.items():
        with Nvim("sub/a.txt", cwd=folder, settle=4) as nvim:
            nvim.send(f":Telescope file_browser {option}\r", 3)
            picker = nvim.lua(OPEN_PICKER)
            assert picker and listed in picker["values"], (option, picker, nvim.messages())


# TEL-9 ----------------------------------------------------------------------------------------------------------------
def test_searches_without_ripgrep_say_so():
    folder = workdir("norg")
    write(os.path.join(folder, "a.txt"), "needle\n")

    with Nvim("a.txt", cwd=folder, settle=4) as nvim:
        assert nvim.lua("return vim.fn.executable('rg')") == 0, "this test needs a PATH without rg"
        for keys, title in ((" flg", "Live Multigrep"), (" Ct", "TODO search")):
            nvim.send(":messages clear\r")
            nvim.send(keys, 2)
            picker = nvim.lua(OPEN_PICKER)
            messages = nvim.messages()
            assert not picker, (keys, picker)
            assert title in messages and "ripgrep" in messages, (keys, messages)
            assert "traceback" not in messages, (keys, messages)


def test_recent_files_key_is_described_as_such():
    with Nvim(cwd=workdir("labels"), settle=4) as nvim:
        assert nvim.lua("return vim.fn.maparg(' ffb', 'n', false, true).desc") == "Recent Files"


def test_project_opened_without_tree_focus():
    root = workdir("focus")
    os.makedirs(os.path.join(root, "p"))

    with Nvim(cwd=root, settle=4) as nvim:
        filetypes = nvim.lua(f"""
            require("telescope").load_extension("project")
            local open = require("plugins.telescope.utils.utils").open_proj_in_new_tab
            local filetypes = {{}}
            open("{root}/p", false)
            table.insert(filetypes, vim.bo.filetype)
            open("{root}/p")
            table.insert(filetypes, vim.bo.filetype)
            return filetypes
        """)

    assert filetypes[0] != "NvimTree" and filetypes[1] == "NvimTree", filetypes
