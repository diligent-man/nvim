"""Backups of long names, and saves which change nothing (review: core.md, CORE-17, CORE-18)."""
import os

from drive import Nvim, read, workdir, write
from test_core import BACKUPS, STAMPED, all_files, backups_of, save_versions


def copies(name: str) -> list:
    """Every backup below the backup folder which starts like the name, oldest first."""
    # (the flat backups of other files are named after their whole path, so they start with "%")
    found = [f for f in all_files(BACKUPS) if os.path.basename(f).startswith(name[:40])]
    return sorted(found, key=os.path.basename)


def contents(files: list) -> list:
    return [read(f).strip() for f in files]


def write_and_quit_checks(nvim: Nvim):
    assert "E510" not in nvim.messages(), nvim.messages()
    # the options changed for a long name are back after the write
    assert nvim.lua("return { vim.o.backup, vim.o.writebackup }") == [True, True]


def long_names() -> list:
    return [
        "a" * 228,  # the longest name Neovim's own backup can take
        "b" * 229,
        "c" * 240,
        "漢" * 80 + ".txt",  # 244 bytes
        "é" * 115 + ".md",  # 233 bytes, with the cut in the middle of a character
        "d" * 251 + ".txt",  # 255, the longest name there is
    ]


def test_long_names_are_saved_with_a_backup():
    folder = workdir("longname")
    paths = [write(os.path.join(folder, name), "v0") for name in long_names()]

    with Nvim(cwd=folder, settle=2) as nvim:
        for path in paths:
            save_versions(nvim, path, range(1, 2))
            write_and_quit_checks(nvim)

    for path in paths:
        name = os.path.basename(path)
        assert read(path).strip() == "v1", (name, read(path))
        kept = copies(name)
        assert contents(kept) == ["v0"], (name, kept)
        backup = os.path.basename(kept[0])
        assert len(backup.encode()) <= 255 and STAMPED.search(backup), backup
        os.fsencode(backup).decode()  # no half character


def test_long_names_are_pruned():
    folder = workdir("longname")
    path = write(os.path.join(folder, "p" * 236 + ".txt"), "v0")

    with Nvim(cwd=folder, settle=2) as nvim:
        save_versions(nvim, path, range(1, 9))

    assert read(path).strip() == "v8"
    assert contents(copies(os.path.basename(path))) == ["v3", "v4", "v5", "v6", "v7"]


def test_long_secret_names_are_saved_without_a_copy():
    folder = workdir("longname")
    names = ["s" * 236 + ".pem", ".env." + "e" * 235, "k" * 236 + ".key"]
    paths = [write(os.path.join(folder, name), "v0") for name in names]

    with Nvim(cwd=folder, settle=2) as nvim:
        for path in paths:
            save_versions(nvim, path, range(1, 2))
            write_and_quit_checks(nvim)

    for path in paths:
        assert read(path).strip() == "v1", path
        assert not copies(os.path.basename(path)), copies(os.path.basename(path))


def test_link_to_a_long_name():
    folder = workdir("longname")
    target = write(os.path.join(folder, "t" * 240), "v0")
    link = os.path.join(folder, "short.txt")
    os.symlink(target, link)

    with Nvim(cwd=folder, settle=2) as nvim:
        save_versions(nvim, link, range(1, 2))
        write_and_quit_checks(nvim)

    assert os.path.islink(link) and read(target).strip() == "v1"
    assert "v0" in [read(f).strip() for f in all_files(BACKUPS) if "short.txt" in f or "t" * 40 in f]


def test_a_failed_write_leaves_the_backup_options_on():
    folder = workdir("longname")
    path = write(os.path.join(folder, "w" * 240), "v0")

    with Nvim(cwd=folder, settle=2) as nvim:
        options = nvim.lua(f"""
            vim.cmd.edit(vim.fn.fnameescape({path!r}))
            -- runs after the config's own BufWritePre, and stops the write
            vim.api.nvim_create_autocmd("BufWritePre", {{ buffer = 0, command = "throw 'stop'" }})
            vim.api.nvim_buf_set_lines(0, 0, -1, false, {{ "v1" }})
            assert(not pcall(vim.cmd, "write"))
            vim.wait(100)
            return true
        """) and nvim.lua("return { vim.o.backup, vim.o.writebackup }")

    assert read(path).strip() == "v0" and options == [True, True], options


# CORE-18 --------------------------------------------------------------------------------------------------------------
def test_unchanged_saves_keep_the_version_from_before_the_edit():
    folder = workdir("unchanged")
    for name in ("f.txt", "g" * 236):  # Neovim's backup, and the copy made for a long name
        path = write(os.path.join(folder, name), "ORIGINAL")

        with Nvim(cwd=folder, settle=2) as nvim:
            save_versions(nvim, path, range(1, 2))
            nvim.lua("for _ = 1, 6 do vim.cmd('silent write') end")

        kept = copies(name) if len(name) > 200 else [os.path.join(BACKUPS, n) for n in backups_of(path)]
        assert contents(kept) == ["ORIGINAL", "v1"], (name, contents(kept))


def test_only_copies_of_a_kept_backup_are_removed():
    folder = workdir("unchanged")
    path = write(os.path.join(folder, "h.txt"), "now")
    encoded = path.replace("/", "%")
    # oldest first; the other file's backups are the same bytes, and are none of this file's business
    for second, text in enumerate(["A", "A", "B", "A", "A\n", "C", "C"]):
        write(os.path.join(BACKUPS, f"{encoded}.20200101-00000{second}.bak"), text)
    others = [f"{encoded}.orig.20200101-000000.bak", f"{encoded}.orig.20200101-000001.bak", "h.txt.20200101-000000.bak"]
    for name in others:
        write(os.path.join(BACKUPS, name), "C")

    with Nvim(cwd=folder, settle=2) as nvim:
        nvim.lua(f"vim.cmd.edit(vim.fn.fnameescape({path!r}))")
        nvim.lua("vim.cmd('silent write')")

    left = [read(os.path.join(BACKUPS, n)) for n in backups_of(path)]
    # "A" and "A\n" are not the same bytes; a version which came back later counts again
    assert left == ["B", "A", "A\n", "C", "now"], left
    assert all(read(os.path.join(BACKUPS, n)) == "C" for n in others), os.listdir(BACKUPS)


def test_large_backups_are_compared_to_the_last_byte():
    folder = workdir("unchanged")
    path = write(os.path.join(folder, "big.txt"), "")
    nvim_lines = 20000

    with Nvim(cwd=folder, settle=2) as nvim:
        nvim.lua(f"vim.cmd.edit(vim.fn.fnameescape({path!r}))")
        for last in ("one", "two", "two", "two"):  # same size, the difference behind 64 KiB and more
            nvim.lua(f"""
                local lines = {{}}
                for i = 1, {nvim_lines} do lines[i] = "0123456789" end
                table.insert(lines, "{last}")
                vim.api.nvim_buf_set_lines(0, 0, -1, false, lines)
                vim.cmd('silent write')
            """)

    ends = [read(os.path.join(BACKUPS, n))[-4:] for n in backups_of(path)]
    assert ends == ["", "one\n", "two\n"], ends


# CORE-20 --------------------------------------------------------------------------------------------------------------
def save_in_zone(zone: str, path: str, versions: range):
    """Start an editor whose local time is in the zone, and write the versions."""
    before = os.environ.get("TZ")
    os.environ["TZ"] = zone
    try:
        with Nvim(cwd=os.path.dirname(path), settle=2) as nvim:
            save_versions(nvim, path, versions)
    finally:
        if before is None:
            del os.environ["TZ"]
        else:
            os.environ["TZ"] = before


def test_backups_made_after_the_clock_went_back_are_kept():
    folder = workdir("zones")
    path = write(os.path.join(folder, "z.txt"), "v0")

    save_in_zone("UTC-9", path, range(1, 6))  # nine hours ahead of UTC
    save_in_zone("UTC0", path, range(6, 10))  # the local time is now nine hours earlier

    contents = [read(os.path.join(BACKUPS, n)).strip() for n in backups_of(path)]
    assert contents == ["v4", "v5", "v6", "v7", "v8"], contents


def test_the_backup_just_made_is_never_pruned():
    folder = workdir("zones")
    path = write(os.path.join(folder, "n.txt"), "v0")
    encoded = path.replace("/", "%")
    # Backups of an older version of the config, named with the local time of a zone far ahead of this one
    for number in range(1, 6):
        write(os.path.join(BACKUPS, f"{encoded}.2099010{number}-000000.bak"), f"future{number}")

    save_in_zone("UTC0", path, range(1, 2))

    contents = [read(os.path.join(BACKUPS, n)).strip() for n in backups_of(path)]
    # the names which are not UTC are still read and pruned: the oldest of them goes
    assert contents == ["v0", "future2", "future3", "future4", "future5"], contents


def test_backups_named_ahead_of_the_clock_go_first():
    # several saves: each of the new backups is kept, those with a stamp later than now make room (CORE-20)
    folder = workdir("zones")
    path = write(os.path.join(folder, "m.txt"), "v0")
    encoded = path.replace("/", "%")
    for number in range(1, 6):
        write(os.path.join(BACKUPS, f"{encoded}.2099010{number}-000000.bak"), f"future{number}")

    save_in_zone("UTC0", path, range(1, 4))

    contents = [read(os.path.join(BACKUPS, n)).strip() for n in backups_of(path)]
    assert contents == ["v0", "v1", "v2", "future4", "future5"], contents
