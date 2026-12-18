"""Command-line flags and --cmd settings are not undone by the option files (review: core.md, CORE-16)."""
import os

from drive import ESC, STATE, Nvim, read, workdir, write

# What the config sets after the option files: there when startup got to its end
CORE_LOADED = "return vim.o.autowriteall and vim.fn.exists(':H') == 2 and vim.o.clipboard ~= ''"


def project(text: str = "one\n") -> tuple:
    folder = workdir("flags")
    return folder, write(os.path.join(folder, "a.txt"), text)


def options(nvim: Nvim, *names: str) -> list:
    return nvim.lua("return { %s }" % ", ".join(f"vim.o.{name}" for name in names))


def quit_without_saving(nvim: Nvim):
    nvim.send(":q\r", 1.5)
    if not nvim.exited(1):
        nvim.send("n", 1)  # 'confirm' asks whether to save
    assert nvim.exited(), "did not quit"


def assert_started(nvim: Nvim):
    assert nvim.lua(CORE_LOADED), nvim.messages()
    assert "E21:" not in nvim.messages() and "E185" not in nvim.messages(), nvim.messages()


def test_read_only_then_quit_leaves_the_file():
    folder, path = project()
    with Nvim("-R", "a.txt", cwd=folder, settle=3) as nvim:
        assert options(nvim, "readonly", "updatecount") == [True, 10000], options(nvim, "readonly", "updatecount")
        nvim.send("ggdd")
        quit_without_saving(nvim)

    assert read(path) == "one\n"


def test_binary_keeps_the_bytes():
    folder, path = project("one")  # no newline at the end
    with Nvim("-b", "a.txt", cwd=folder, settle=3) as nvim:
        assert options(nvim, "binary", "modeline", "expandtab") == [True, False, False], options(
            nvim, "binary", "modeline", "expandtab")
        nvim.send("A\tx")
        nvim.send(ESC)
        nvim.send(":w\r", 1.5)

    assert read(path) == "one\tx"


def test_no_modifications():
    folder, path = project()
    for files in (["a.txt"], []):
        with Nvim("-M", *files, cwd=folder, settle=3) as nvim:
            assert_started(nvim)
            if files:
                assert options(nvim, "modifiable", "write") == [False, False]
                nvim.send("ggdd", 1)
                assert nvim.lua("return vim.api.nvim_buf_get_lines(0, 0, -1, false)") == ["one"]
    assert read(path) == "one\n"


def test_no_writing():
    folder, path = project()
    with Nvim("-m", "a.txt", cwd=folder, settle=3) as nvim:
        assert options(nvim, "write") == [False]
        nvim.send("ggdd")
        nvim.send(":w\r", 1.5)
        assert "E142" in nvim.messages(), nvim.messages()

    assert read(path) == "one\n"


def test_no_swap_file():
    folder, _ = project()
    with Nvim("-n", "a.txt", cwd=folder, settle=3) as nvim:
        nvim.send("ggA more")
        nvim.send(ESC)
        swaps = [n for n in os.listdir(os.path.join(STATE, "swap")) if folder.replace("/", "%") in n]
        assert options(nvim, "updatecount") == [0] and not swaps, swaps


def test_own_shada_file():
    folder, _ = project()
    with Nvim("-i", "my.shada", "a.txt", cwd=folder, settle=3) as nvim:
        assert options(nvim, "shadafile") == ["my.shada"], options(nvim, "shadafile")
        nvim.send(":wshada!\r", 1.5)

    assert os.path.exists(os.path.join(folder, "my.shada"))


def test_no_shada_file():
    folder, _ = project()
    with Nvim("-i", "NONE", "a.txt", cwd=folder, settle=3) as nvim:
        assert options(nvim, "shadafile") == ["NONE"], options(nvim, "shadafile")


def test_verbose_log():
    folder, _ = project()
    with Nvim("-V1log.txt", "a.txt", cwd=folder, settle=3) as nvim:
        assert options(nvim, "verbose", "verbosefile") == [1, "log.txt"], options(nvim, "verbose", "verbosefile")


def test_arabic_and_hebrew():
    folder, _ = project()
    with Nvim("-A", "a.txt", cwd=folder, settle=3) as nvim:
        assert options(nvim, "arabic", "rightleft") == [True, True], options(nvim, "arabic", "rightleft")
    with Nvim("-H", "a.txt", cwd=folder, settle=3) as nvim:
        assert options(nvim, "keymap", "rightleft", "iminsert") == ["hebrew", True, 1]


def test_no_plugins():
    folder, _ = project()
    with Nvim("--noplugin", "a.txt", cwd=folder, settle=3) as nvim:
        # the theme is a plugin: its absence is reported, and nothing else is lost
        assert nvim.lua(CORE_LOADED) and "No colorscheme" in nvim.messages(), nvim.messages()
        assert options(nvim, "loadplugins") == [False]


def test_settings_given_before_the_config():
    folder, path = project("one\n# vim: set textwidth=7:\n")
    # (not "readonly": it is local to a buffer, so --cmd does not reach the file which is opened, with or without us)
    setting = ("set noswapfile updatecount=0 shadafile=NONE nomodeline nowrite nomodifiable "
               "verbose=1 verbosefile=log.txt")
    with Nvim("--cmd", setting, "a.txt", cwd=folder, settle=3) as nvim:
        assert_started(nvim)
        got = options(nvim, "swapfile", "updatecount", "shadafile", "modeline", "write", "modifiable",
                      "verbose", "textwidth")
        assert got == [False, 0, "NONE", False, False, False, 1, 0], got
