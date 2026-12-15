#!/usr/bin/env python3
"""Build nvim_cheatsheet.pdf (A3 landscape) and one PNG per page from the key tables below.

    uv run --with reportlab python misc/cheat_sheet/generate.py

PNGs need `pdftoppm` (poppler-utils). The tables are written by hand: update them when a mapping changes.
Each row is (keys, description) or (keys, description, "d"); "d" marks a Neovim / plugin default.
"""
import re
import subprocess
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

OUT = Path(__file__).resolve().parent
PDF = OUT / "nvim_cheatsheet.pdf"
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")

D = "d"  # default mapping (not set by this config)

# --------------------------------------------------------------------------------------------- content
CARDS = {
    "move": ("Moving & jumping", "#80FFEA", [
        (["<C-h>"], "Left", D),
        (["<C-j>"], "Down", D),
        (["<C-k>"], "Up"),
        (["<C-l>"], "Right (use :noh to clear search)"),
        (["<C-o>", "<C-i>"], "Back / forward in the jump list", D),
        (["%"], "Jump to matching pair", D),
        (["g%"], "Previous match in the pair", D),
        (["[%", "]%"], "Outer unmatched pair, back / next", D),
        (["a%"], "Select a matching block (visual)", D),
        (["gx"], "Open file / URL under cursor", D),
    ]),
    "edit": ("Editing", "#8AFF80", [
        (["<M-j>", "<M-k>"], "Move line / selection down, up"),
        (["gcc"], "Toggle comment on line", D),
        (["gc"], "Comment motion or selection", D),
        (["Y"], "Yank to end of line", D),
        (["&"], "Repeat last :substitute", D),
        (["[<Space>", "]<Space>"], "Blank line above / below", D),
        (["*", "#"], "Search selection fwd / back (visual)", D),
        (["@"], "Run macro on each selected line (V)", D),
        (["<C-u>"], "Delete to line start (insert)", D),
        (["<C-w>"], "Delete word before cursor (insert)", D),
    ]),
    "nodes": ("Syntax-node selection (Neovim)", "#B9F27C", [
        (["an", "in"], "Select parent / child node", D),
        (["]n", "[n"], "Next / previous node (visual)", D),
        (["]N", "[N"], "Next / previous sibling (visual)", D),
    ]),
    "lists": ("Previous / next [ ]", "#FFFF80", [
        (["[b", "]b"], "Buffer", D),
        (["[B", "]B"], "First / last buffer", D),
        (["[q", "]q"], "Quickfix item", D),
        (["[Q", "]Q"], "First / last quickfix item", D),
        (["[<C-q>", "]<C-q>"], "Quickfix: previous / next file", D),
        (["[l", "]l"], "Location-list item", D),
        (["[L", "]L"], "First / last location item", D),
        (["[<C-l>", "]<C-l>"], "Location list: prev / next file", D),
        (["[a", "]a"], "Argument-list file", D),
        (["[A", "]A"], "First / last argument", D),
        (["[t", "]t"], "Tag match", D),
        (["[T", "]T"], "First / last tag", D),
        (["[<C-t>", "]<C-t>"], "Preview-window tag", D),
        (["[d", "]d"], "Diagnostic", D),
        (["[D", "]D"], "First / last diagnostic", D),
    ]),
    "splits": ("Windows: open & focus", "#9580FF", [
        (["<Space>wvs"], "Vertical split"),
        (["<Space>wvS"], "Vertical split, type a file name"),
        (["<Space>wsp"], "Horizontal split"),
        (["<Space>wsP"], "Horizontal split, type a file name"),
        (["<Space>wo"], "Close all other windows"),
        (["<Space>wh", "<Space>w<Left>"], "Focus left"),
        (["<Space>wj", "<Space>w<Down>"], "Focus down"),
        (["<Space>wk", "<Space>w<Up>"], "Focus up"),
        (["<Space>wl", "<Space>w<Right>"], "Focus right"),
        (["<Space>wt"], "Focus top-left"),
        (["<Space>wb"], "Focus bottom-right"),
    ]),
    "winmove": ("Windows: move & resize", "#BD93F9", [
        (["<Space>wx"], "Swap with another window"),
        (["<Space>wH"], "Move window far left"),
        (["<Space>wJ"], "Move window to bottom"),
        (["<Space>wK"], "Move window to top"),
        (["<Space>wL"], "Move window far right"),
        (["<Space>wT"], "Move window to a new tab"),
        (["<Space>w<M-r>"], "Rotate windows"),
        (["<Space>w<M-R>"], "Rotate windows, reverse"),
        (["<Space>wre"], "Equal sizes"),
        (["<Space>wr_"], "Full height"),
        (["<Space>wr|"], "Full width"),
        (["<C-M-h>", "<C-M-l>"], "Narrower / wider"),
        (["<C-M-j>", "<C-M-k>"], "Shorter / taller"),
    ]),
    "session": ("Quit, sessions & toggles", "#FF80BF", [
        (["<Space>qq"], "Quit"),
        (["<Space>qa"], "Quit all"),
        (["<Space>ps"], "Restore session (this folder)"),
        (["<Space>pS"], "Pick a session"),
        (["<Space>pl"], "Restore last session"),
        (["<Space>pd"], "Don't save this session"),
        (["<Space>tL"], "Toggle relative numbers"),
        (["<Space>tS"], "Toggle spell check"),
        (["<Esc>"], "Leave terminal mode"),
        ([":H topic"], "Open help in a new tab"),
    ]),

    "lsp": ("Code intelligence (LSP)", "#FF9580", [
        (["<M-i>"], "Go to definition"),
        (["<C-LeftMouse>"], "Go to definition under mouse"),
        (["<M-o>"], "Jump back from a definition"),
        (["<C-Space>"], "Show / hide hover info"),
        (["<Esc>"], "Close hover info"),
        (["gbr"], "References (Telescope)"),
        (["gbi"], "Implementations (Telescope)"),
        (["gbs"], "Document symbols (Telescope)"),
        (["gbR"], "Rename symbol"),
        (["gbca"], "Code action"),
        (["gra"], "Code action on selection (visual)", D),
        (["grx"], "Run code lens", D),
        (["<M-1>"], "Diagnostics list (Telescope)"),
        (["<C-s>"], "Signature help (insert)", D),
    ]),
    "lspi": ("LSP from insert mode", "#FFB86C", [
        (["<C-l>R"], "Rename symbol"),
        (["<C-l>ca"], "Code action"),
        (["<C-l>r"], "References"),
        (["<C-l>i"], "Implementations"),
        (["<C-l>s"], "Document symbols"),
    ]),
    "cmp": ("Completion menu (blink.cmp)", "#8AFF80", [
        (["<C-Space>"], "Show menu / toggle docs"),
        (["<C-k>", "<Up>"], "Previous item"),
        (["<C-j>", "<Down>"], "Next item"),
        (["<Tab>", "<CR>"], "Accept"),
        (["<C-e>"], "Hide menu"),
        (["<M-k>", "<M-j>"], "Scroll docs up / down"),
        (["<M-0>", "<M-9>"], "Accept the item numbered 0 … 9"),
    ]),
    "snip": ("Snippets", "#FFFF80", [
        (["<C-j>", "<C-k>"], "Next / previous field (menu closed)"),
        (["<Tab>", "<S-Tab>"], "Jump between fields", D),
        (["<C-l>", "<C-h>"], "Next / previous choice (LuaSnip)"),
    ]),
    "cmdline": ("Command-line completion", "#80FFEA", [
        (["<Tab>", "<S-Tab>"], "Show, then next / previous", D),
        (["<C-n>", "<C-p>"], "Next / previous", D),
        (["<Right>", "<Left>"], "Next / previous", D),
        (["<C-y>"], "Accept", D),
        (["<C-e>"], "Cancel", D),
        (["<C-Space>"], "Show menu", D),
    ]),
    "pairs": ("Auto pairs", "#F1FA8C", [
        (["(", "[", "{"], "Insert the matching close", D),
        (["\"", "'", "`"], "Insert the matching quote", D),
        ([")", "]", "}"], "Step over an existing close", D),
        (["<BS>"], "Delete both halves of a pair", D),
        (["<CR>"], "Open a pair onto three lines", D),
    ]),
    "find": ("Find (Telescope)", "#02AEFF", [
        (["<Space>fff"], "Files"),
        (["<Space>ffp", "<Space>ffb"], "Recent files"),
        (["<Space>flg"], "Live multi-grep"),
        (["<Space>fbl"], "Open buffers"),
        (["<Space>fbc"], "Search in current buffer"),
        (["<Space>fp"], "Projects"),
        (["<Space>fvc"], "Neovim config files"),
        (["<Space>fvo"], "Vim options"),
        (["<Space>fy"], "YAML node"),
        (["<Space>fr"], "Registers"),
        (["<Space>fe"], "Emoji"),
        (["<Space>fsh"], "Search history"),
        (["<Space>fhk"], "Keymaps"),
        (["<Space>fht"], "Help tags"),
        (["<Space>fhc"], "Commands"),
        (["<Space>fgs"], "Git status"),
        (["<Space>fgc"], "Git commits"),
        (["<Space>fgb"], "Git commits of this buffer"),
    ]),

    "picker": ("Inside any Telescope picker", "#02AEFF", [
        (["<C-j>", "<Down>"], "Next result"),
        (["<C-k>", "<Up>"], "Previous result"),
        (["<C-h>", "<PageDown>"], "Scroll results down"),
        (["<C-l>", "<PageUp>"], "Scroll results up"),
        (["<M-f>"], "Scroll results left (insert)", D),
        (["<C-Home>", "<C-End>"], "First / last result"),
        (["<CR>"], "Open", D),
        (["<C-t>"], "Open in new tab", D),
        (["<C-o>"], "Open in new tab (insert)"),
        (["<C-v>s"], "Open in vertical split"),
        (["<C-s>p"], "Open in horizontal split"),
        (["<Tab>", "<S-Tab>"], "Select item and move", D),
        (["<C-s>"], "Select / unselect all"),
        (["<C-q>"], "All results to quickfix (insert)", D),
        (["<M-q>"], "Selected to quickfix (insert)", D),
        (["<C-p>"], "Show / hide preview"),
        (["<M-h>", "<M-l>"], "Scroll preview down / up"),
        (["<M-j>", "<M-k>"], "Next / previous previewer"),
        (["<C-/>"], "Key help (insert)", D),
        (["<C-M-h>"], "Key help"),
        (["<C-c>"], "Close"),
        (["<Esc>"], "Insert → normal → close", D),
    ]),
    "pbuf": ("Picker: buffers", "#8BE9FD", [
        (["<C-d>"], "Delete buffer, go to top"),
        (["<M-d>"], "Delete buffer", D),
    ]),
    "pfb": ("Picker: file browser", "#50FA7B", [
        (["<M-]>"], "Set folder as working dir"),
        (["<M-[>"], "Parent folder"),
        (["<M-c>"], "Go to working dir"),
        (["<M-h>"], "Go to home dir"),
        (["<BS>"], "Up a folder when prompt empty"),
        (["<C-h>"], "Show / hide hidden files"),
        (["<C-b>"], "Switch file / folder browser"),
        (["."], "Open with system app (normal)"),
        (["/"], "Enter the typed folder", D),
        (["<C-s>"], "Select all (normal only)", D),
        (["<C-t>"], "New tab (normal only)", D),
    ]),
    "pproj": ("Picker: projects", "#FF79C6", [
        (["<CR>"], "Open project(s) in new tab"),
        (["b", "<C-b>"], "Browse project files"),
        (["s", "<C-s>"], "Search inside project"),
        (["R", "<C-r>"], "Recent project files", D),
        (["<C-p>"], "Recent project files"),
    ]),
    "tree": ("File tree: from anywhere", "#FFB86C", [
        (["<C-b>"], "Open / close the tree"),
        (["<C-M-b>"], "Toggle tree, focus current file"),
        (["<Space>eca"], "Collapse all"),
        (["<Space>ecb"], "Collapse, keep open buffers"),
        (["<Space>e<F5>"], "Refresh"),
    ]),
    "treein": ("File tree: open & navigate", "#FFB86C", [
        (["<CR>", "<2-LeftMouse>"], "Open"),
        (["<Tab>"], "Preview, again to close"),
        (["<Space>evs"], "Open in vertical split"),
        (["<Space>esp"], "Open in horizontal split"),
        (["<Space>et"], "Open in new tab"),
        (["i", "o"], "Change root: into node / up"),
        (["P"], "Parent folder"),
        (["{", "}"], "Previous / next sibling"),
        (["<S-Home>", "<S-End>"], "First / last sibling"),
        (["E"], "Expand all"),
        (["<Space>efc"], "Collapse all"),
        (["f"], "Live filter"),
        (["H"], "Show / hide dotfiles"),
        (["I"], "Show / hide git-ignored"),
        (["S"], "Show / hide unbookmarked"),
        (["<M-CR>"], "File info"),
        (["."], "Open with system app"),
    ]),
    "treeops": ("File tree: file operations", "#FF9580", [
        (["n"], "New file (end with / for folder)"),
        (["<F2>"], "Rename"),
        (["c", "x", "p"], "Copy / cut / paste"),
        (["d"], "Move to trash"),
        (["D"], "Delete permanently"),
        (["<Space>efnc"], "Copy file name"),
        (["<Space>efnC"], "Copy absolute path"),
        (["s"], "Bookmark / unbookmark"),
        (["<Space>efbm"], "Move bookmarked"),
        (["<Space>efbd"], "Trash bookmarked"),
        (["<Space>efbD"], "Delete bookmarked"),
    ]),

    "dash": ("Dashboard (start screen)", "#FF80BF", [
        (["n"], "New file"),
        (["s"], "Restore last session"),
        (["S"], "Pick a session"),
        (["l"], "Lazy plugin manager"),
        (["P"], "PyCharm"),
        (["I"], "IntelliJ IDEA"),
        (["y"], "YouTube"),
        (["g"], "GitHub"),
        (["q"], "Quit"),
    ]),
    "md": ("Markdown (markview) & TODOs", "#F1FA8C", [
        (["<Space>Mt"], "Preview on / off (buffer)"),
        (["<Space>MT"], "Preview on / off (all)"),
        (["<Space>Ms"], "Split preview"),
        (["<Space>Mh"], "Hybrid mode"),
        (["<Space>Ml"], "Line-wise hybrid mode"),
        (["<Space>C]", "<Space>C["], "Next / previous TODO"),
        (["<Space>Ct"], "List TODOs (Telescope)"),
    ]),
    "wk": ("which-key popup", "#BD93F9", [
        (["<Space>?"], "Keys of this buffer"),
        (["<C-j>", "<C-k>"], "Scroll the popup down / up"),
        (["<BS>"], "Back one level", D),
        (["<Esc>"], "Close", D),
    ]),
    "lazy": ("Lazy window (:Lazy)", "#80FFEA", [
        (["I", "i"], "Install: all missing / plugin", D),
        (["U", "u"], "Update: all / plugin", D),
        (["S"], "Sync (install, clean, update)", D),
        (["X", "x"], "Clean unused / delete plugin", D),
        (["C", "c"], "Check for updates: all / plugin", D),
        (["L", "gl"], "Log: all / plugin", D),
        (["R", "r"], "Restore to lockfile: all / plugin", D),
        (["gb"], "Rebuild plugin", D),
        (["<CR>"], "Plugin details", D),
        (["K", "d"], "Hover link / show diff", D),
        (["]]", "[["], "Next / previous plugin", D),
        (["H", "?"], "Home / help", D),
        (["P", "D"], "Profile / debug", D),
        (["<C-s>", "<C-f>"], "Profile: sort / filter", D),
        (["<C-c>"], "Abort running tasks", D),
        (["q"], "Close", D),
    ]),
    "mason": ("Mason window", "#8AFF80", [
        (["<Space>mam"], "Open Mason"),
        (["1", "5"], "Keys 1 … 5: switch category", D),
        (["<CR>"], "Expand package / install log", D),
        (["i"], "Install", D),
        (["u", "U"], "Update one / all", D),
        (["c", "C"], "Check version: one / outdated", D),
        (["X"], "Uninstall", D),
        (["<C-c>"], "Cancel installation", D),
        (["<C-f>"], "Filter by language", D),
        (["g?"], "Help", D),
        (["q", "<Esc>"], "Close", D),
    ]),
    "off": ("Switched off — use this instead", "#FF5555", [
        (["<C-w>"], "All window commands → Space w …"),
        (["grn", "grr"], "→ gbR rename, gbr references"),
        (["gri", "gO"], "→ gbi implementations, gbs symbols"),
        (["gra"], "Normal mode → gbca"),
        (["K"], "Hover → Ctrl+Space"),
        (["gd"], "Definition → Alt+i"),
        (["grt", "gbd"], "Type definition: off"),
        (["gbD", "gbS"], "Declaration, signature: off"),
        (["j", "k", "gg"], "In Telescope (also G H M L ?)"),
        ([":Gitsigns"], "No git-hunk keys: use commands"),
        (["<M-x>"], "Unused Alt keys do nothing"),
    ]),
}

PAGES = [
    ("Editing, windows & files", [["move", "edit", "lists"], ["splits", "winmove", "session"],
                                  ["tree", "treein", "treeops", "wk"], ["off", "md", "dash", "nodes"]]),
    ("Code, search & tools", [["lsp", "lspi", "cmp", "snip"], ["find", "cmdline", "pbuf", "pproj"],
                              ["picker", "pfb"], ["lazy", "mason", "pairs"]]),
]

SOURCES = (
    "Keys read from Neovim 0.13.0 running this config. Default keymap files compared with GitHub at the installed "
    "commits: neovim/neovim v0.13.0 · nvim-telescope/telescope.nvim 5255aa2 · telescope-file-browser 3610dc7 · "
    "telescope-project 8e11df9 · saghen/blink.cmp bae4bae · folke/lazy.nvim 306a055 · mason-org/mason.nvim 197f635"
)

# --------------------------------------------------------------------------------------------- drawing
W, H = 1190.55, 841.89  # A3 landscape
MARGIN, GAP, COLS = 22, 11, 4
COL_W = (W - 2 * MARGIN - (COLS - 1) * GAP) / COLS
KEY_W = 112  # width of the key area inside a card
TOP, BOTTOM = H - 74, 30
SIZE, KSIZE, LINE = 9.4, 8.5, 12.0
PILL = 13.0  # height of one line of key pills
BG, CARD, TEXT, DIM, INK = "#171421", "#232036", "#ECEAF6", "#9C98B8", "#141220"

NAMES = {
    "space": "SPC", "leader": "SPC", "cr": "Enter", "esc": "Esc", "tab": "Tab", "bs": "Bksp", "up": "↑", "down": "↓",
    "left": "←", "right": "→", "pageup": "PgUp", "pagedown": "PgDn", "home": "Home", "end": "End",
    "leftmouse": "Click",
}
MODS = {"c": "Ctrl", "m": "Alt", "a": "Alt", "s": "Shift", "2": "2×"}


def pretty(key):
    """Vim key notation -> readable label, e.g. <C-M-b> -> Ctrl+Alt+b."""
    if key.startswith(":"):
        return key
    parts, plain = [], ""
    for token in re.findall(r"<[^<>]+>|.", key):
        if len(token) == 1:
            plain += token
            continue
        if plain:
            parts.append(plain)
            plain = ""
        prefix, name = re.match(r"<((?:[CMSA2]-)*)(.+)>", token).groups()
        mods = prefix.split("-")[:-1]
        # "SPC" is the leader; inside a combination the key is written out
        label = "Space" if mods and name.lower() == "space" else NAMES.get(name.lower(), name)
        parts.append("+".join([MODS[m.lower()] for m in mods] + [label]))
    if plain:
        parts.append(plain)
    return " ".join(parts)


def wrap(text, font, size, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if pdfmetrics.stringWidth(trial, font, size) <= width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    return lines + [line]


def pill_lines(keys):
    """Lay the key pills of one row out into as many lines as KEY_W needs."""
    lines, used = [[]], 0.0
    for key in keys:
        label = pretty(key)
        width = pdfmetrics.stringWidth(label, "Mono", KSIZE) + 7
        if lines[-1] and used + 3 + width > KEY_W:
            lines.append([])
            used = 0.0
        used += width + (3 if lines[-1] else 0)
        lines[-1].append((label, width))
    return lines


def layout(rows):
    out = []
    for keys, desc, *flag in rows:
        pills = pill_lines(keys)
        text = wrap(desc, "Sans", SIZE, COL_W - KEY_W - 22)
        height = max(len(pills) * PILL, len(text) * LINE) + 2.2
        out.append((pills, text, bool(flag), height))
    return out


def card_height(rows):
    return 19 + sum(r[3] for r in rows) + 7


def draw_card(c, x, y, title, color, rows):
    height = card_height(rows)
    accent = HexColor(color)
    c.setFillColor(HexColor(CARD))
    c.roundRect(x, y - height, COL_W, height, 6, stroke=0, fill=1)
    c.setFillColor(accent)
    c.roundRect(x, y - 17, COL_W, 17, 6, stroke=0, fill=1)
    c.rect(x, y - 17, COL_W, 8, stroke=0, fill=1)
    c.setFillColor(HexColor(INK))
    c.setFont("Bold", 10)
    c.drawString(x + 8, y - 12.4, title)

    cursor = y - 20
    for index, (pills, text, is_default, row_h) in enumerate(rows):
        if index % 2:
            c.setFillColor(HexColor("#2A2740"))
            c.rect(x + 2, cursor - row_h, COL_W - 4, row_h, stroke=0, fill=1)
        for n, line in enumerate(pills):
            px = x + 6
            py = cursor - 12.2 - n * PILL
            for label, width in line:
                if is_default:  # outlined pill
                    c.setStrokeColor(accent)
                    c.setLineWidth(0.7)
                    c.roundRect(px, py, width, 11.4, 2.5, stroke=1, fill=0)
                    c.setFillColor(accent)
                else:  # filled pill
                    c.setFillColor(accent)
                    c.roundRect(px, py, width, 11.4, 2.5, stroke=0, fill=1)
                    c.setFillColor(HexColor(INK))
                c.setFont("Mono", KSIZE)
                c.drawString(px + 3.5, py + 3.0, label)
                px += width + 3
        c.setFillColor(HexColor(TEXT))
        c.setFont("Sans", SIZE)
        for n, line in enumerate(text):
            c.drawString(x + KEY_W + 14, cursor - 9.4 - n * LINE, line)
        cursor -= row_h
    return height


def header(c, number, title):
    c.setFillColor(HexColor(BG))
    c.rect(0, 0, W, H, stroke=0, fill=1)
    x = MARGIN
    for word, color in (("Neovim ", "#80FFEA"), ("Cheatsheet", "#FF80BF")):
        c.setFont("Bold", 24)
        c.setFillColor(HexColor(color))
        c.drawString(x, H - 42, word)
        x += pdfmetrics.stringWidth(word, "Bold", 24)
    c.setFont("Sans", 13)
    c.setFillColor(HexColor(TEXT))
    c.drawString(x + 16, H - 41, title)
    c.setFont("Sans", 9)
    c.setFillColor(HexColor(DIM))
    c.drawString(MARGIN, H - 59, "Leader = Space (SPC). Capital letters mean Shift. Keys work in normal mode unless noted.")

    lx = W - MARGIN - 300
    c.setFillColor(HexColor("#9580FF"))
    c.roundRect(lx, H - 45, 34, 12, 3, stroke=0, fill=1)
    c.setFillColor(HexColor(TEXT))
    c.drawString(lx + 40, H - 42, "set in your config")
    c.setStrokeColor(HexColor("#9580FF"))
    c.setLineWidth(0.9)
    c.roundRect(lx + 140, H - 45, 34, 12, 3, stroke=1, fill=0)
    c.drawString(lx + 180, H - 42, "Neovim / plugin default")

    c.setFont("Sans", 6.6)
    c.setFillColor(HexColor(DIM))
    c.drawString(MARGIN, 14, SOURCES)
    c.drawRightString(W - MARGIN, 14, f"{number} / {len(PAGES)}")


def main():
    pdfmetrics.registerFont(TTFont("Sans", FONT_DIR / "DejaVuSans.ttf"))
    pdfmetrics.registerFont(TTFont("Bold", FONT_DIR / "DejaVuSans-Bold.ttf"))
    pdfmetrics.registerFont(TTFont("Mono", FONT_DIR / "DejaVuSansMono-Bold.ttf"))

    used = [name for _, columns in PAGES for column in columns for name in column]
    assert sorted(used) == sorted(CARDS), f"cards not placed exactly once: {set(CARDS) ^ set(used)}"

    c = canvas.Canvas(str(PDF), pagesize=(W, H))
    c.setTitle("Neovim Cheatsheet")
    for number, (title, columns) in enumerate(PAGES, 1):
        header(c, number, title)
        for index, column in enumerate(columns):
            x, y = MARGIN + index * (COL_W + GAP), TOP
            for name in column:
                card_title, color, rows = CARDS[name]
                y -= draw_card(c, x, y, card_title, color, layout(rows)) + GAP
            print(f"page {number} column {index + 1}: {y + GAP - BOTTOM:6.0f} pt free")
            assert y + GAP >= BOTTOM, f"page {number} column {index + 1} overflows"
        c.showPage()
    c.save()

    for old in OUT.glob("nvim_cheatsheet-*.png"):
        old.unlink()
    subprocess.run(["pdftoppm", "-png", "-r", "170", str(PDF), str(OUT / "nvim_cheatsheet")], check=True)


if __name__ == "__main__":
    main()
