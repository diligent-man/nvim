# Graph Report - nvim  (2026-12-15)

## Corpus Check
- Corpus is ~28,460 words - fits in a single context window. You may not need a graph.

## Summary
- 298 nodes · 427 edges · 28 communities (14 shown, 14 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 15 edges (avg confidence: 0.79)
- Token cost: 59,528 input · 0 output

## Community Hubs (Navigation)
- Core Settings and Shared Aliases
- Startup and Plugin Manager
- Lualine Status Bar
- Telescope Pickers
- String Ops and Snippets
- LSP Navigation and Pickers
- LSP and Lua Notes
- JDTLS Install Script
- Vim Options and Lua API Notes
- LSP Servers and Treesitter
- Array, Dict and Notifier Utils
- Windows Font Setup
- LSP Hover and Highlight
- Vim Lua Dict Ops
- Repo Readme and LuaRocks
- Motions and Navigation Notes
- LSP Server Config Notes
- Digraph Note
- Fold Methods Note

## God Nodes (most connected - your core abstractions)
1. `main()` - 14 edges
2. `die()` - 7 edges
3. `step()` - 6 edges
4. `Buffer-scoped Options (vim.bo)` - 5 edges
5. `Language Server Protocol (LSP)` - 5 edges
6. `get_m2c()` - 4 edges
7. `get_opposite_color()` - 4 edges
8. `get_middle_color()` - 4 edges
9. `get_builtin()` - 4 edges
10. `log()` - 4 edges

## Surprising Connections (you probably didn't know these)
- `Notifier:notify()` --calls--> `is_in()`  [INFERRED]
  lua/utils/Notifier.lua → lua/ext_lua/arr_ops.lua
- `ascii_preprocessing()` --calls--> `split()`  [INFERRED]
  lua/plugins/dashboard/collected_logos.lua → lua/ext_lua/str_ops.lua
- `make_cls()` --calls--> `split()`  [INFERRED]
  lua/snippets/python.lua → lua/ext_lua/str_ops.lua
- `ensure_installed()` --calls--> `ensure_local_bin_on_path()`  [INFERRED]
  lua/plugins/mason_lspconfig/utils/manual_install.lua → lua/utils/path.lua
- `PluginManager:bootstrap()` --calls--> `set_leader()`  [INFERRED]
  lua/utils/PluginManager.lua → lua/utils/utils.lua

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Three Nvim Lua API Layers** — misc_nvim_note_vim_api, misc_nvim_note_nvim_api, misc_nvim_note_lua_api [EXTRACTED 1.00]
- **LSP Setup Flow** — misc_nvim_note_lsp_server_installation, misc_nvim_note_lsp_server_config, misc_nvim_note_vim_lsp_enable, misc_nvim_note_lspattach [EXTRACTED 1.00]
- **Windows Font Setup Flow** — misc_font_setup_win_readme_powershell_execution_policy, misc_font_setup_win_readme_nerd_fonts_install_ps1, misc_font_setup_win_font_setup, misc_font_setup_win_readme_powershell_appearance_fontface [EXTRACTED 1.00]

## Communities (28 total, 14 thin omitted)

### Community 0 - "Core Settings and Shared Aliases"
Cohesion: 0.06
Nodes (5): ext_lua Package (core Lua extensions), ext_vim_lua Package (Lua extensions via Neovim APIs), apply_scrolloff(), get_scrolloff(), get_sidescrolloff()

### Community 1 - "Startup and Plugin Manager"
Cohesion: 0.10
Nodes (4): os_name(), os_sep(), PluginManager:bootstrap(), set_leader()

### Community 2 - "Lualine Status Bar"
Cohesion: 0.12
Nodes (6): create_mode_based_component(), create_separator(), get_m2c(), get_middle_color(), get_opposite_color(), interpolate_color()

### Community 4 - "String Ops and Snippets"
Cohesion: 0.11
Nodes (7): lstrip(), rstrip(), split(), strip(), ascii_preprocessing(), LogoManager:get_logo(), make_cls()

### Community 5 - "LSP Navigation and Pickers"
Cohesion: 0.23
Nodes (12): back(), current_location(), go_to(), go_to_definition(), push(), same_location(), step(), get_builtin() (+4 more)

### Community 6 - "LSP and Lua Notes"
Cohesion: 0.13
Nodes (16): Autocommand, Language Server Protocol (LSP), Lazy.nvim, LSP Config Merging, LSP Server Installation (manual or Mason), LSP Feature Changes Across Neovim v0.8-v0.11, LspAttach Event / Client:on_attach(), nvim_create_augroup (+8 more)

### Community 7 - "JDTLS Install Script"
Cohesion: 0.30
Nodes (14): acquire_lock(), check_dependencies(), die(), download_verified(), extract_build(), find_java_home(), find_tarball(), init_config() (+6 more)

### Community 8 - "Vim Options and Lua API Notes"
Cohesion: 0.15
Nodes (15): Buffer-scoped Options (vim.bo), cpoptions s/S Flags, Lua API (vim.*), Nvim Lua API Reference (3 layers), Nvim API (vim.api, written in C), nvim_set_option_value / nvim_get_option_value, Tab Page / Window / Buffer Model, User-defined Command (nvim_create_user_command) (+7 more)

### Community 9 - "LSP Servers and Treesitter"
Cohesion: 0.19
Nodes (4): ensure_installed(), attach(), detach(), ensure_local_bin_on_path()

### Community 10 - "Array, Dict and Notifier Utils"
Cohesion: 0.21
Nodes (5): is_in(), _get_dict(), get_keys(), get_vals(), Notifier:notify()

### Community 12 - "Windows Font Setup"
Cohesion: 0.29
Nodes (5): Nerd Fonts, install.ps1 (nerd-fonts repo), PowerShell Appearance Fontface Setting, PowerShell Execution Policy (RemoteSigned), Windows Font Setup Procedure

### Community 15 - "Vim Lua Dict Ops"
Cohesion: 0.83
Nodes (3): _get_dict(), get_keys(), get_vals()

### Community 17 - "Repo Readme and LuaRocks"
Cohesion: 0.50
Nodes (4): requirements-configNvim-1.rockspec, Lua Dependencies Installation, LuaRocks Package Manager, Nvim Configuration Repo

### Community 18 - "Motions and Navigation Notes"
Cohesion: 0.67
Nodes (3): Normal Mode Scrolling Shortcuts, nvim-tree, Vim Motion ({count}op{count}{motion})

## Knowledge Gaps
- **26 isolated node(s):** `Nvim Configuration Repo`, `LuaRocks Package Manager`, `requirements-configNvim-1.rockspec`, `ext_lua Package (core Lua extensions)`, `PowerShell Execution Policy (RemoteSigned)` (+21 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 122 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **14 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **What connects `Nvim Configuration Repo`, `LuaRocks Package Manager`, `requirements-configNvim-1.rockspec` to the rest of the system?**
  _26 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Core Settings and Shared Aliases` be split into smaller, more focused modules?**
  _Cohesion score 0.05649350649350649 - nodes in this community are weakly interconnected._
- **Should `Startup and Plugin Manager` be split into smaller, more focused modules?**
  _Cohesion score 0.09666666666666666 - nodes in this community are weakly interconnected._
- **Should `Lualine Status Bar` be split into smaller, more focused modules?**
  _Cohesion score 0.12 - nodes in this community are weakly interconnected._
- **Should `Telescope Pickers` be split into smaller, more focused modules?**
  _Cohesion score 0.10333333333333333 - nodes in this community are weakly interconnected._
- **Should `String Ops and Snippets` be split into smaller, more focused modules?**
  _Cohesion score 0.10822510822510822 - nodes in this community are weakly interconnected._
- **Should `LSP and Lua Notes` be split into smaller, more focused modules?**
  _Cohesion score 0.13333333333333333 - nodes in this community are weakly interconnected._