;; extends

; Adds to nvim-treesitter's YAML highlights so they can match IntelliJ's YAML highlighter
; (colors: dracula-pro.nvim, colors/dracula_pro_base.vim, "YAML (IntelliJ)" section).
; Upstream tags plain and quoted values both as @string; IntelliJ colors them differently.

; Quoted values: YAML_SCALAR_STRING / YAML_SCALAR_DSTRING
([
  (double_quote_scalar)
  (single_quote_scalar)
] @string.quoted
  (#set! priority 101))

; ...except quoted keys, which stay keys (YAML_SCALAR_KEY)
(block_mapping_pair
  key: (flow_node
    [
      (double_quote_scalar)
      (single_quote_scalar)
    ] @property)
  (#set! priority 102))

(flow_mapping
  (_
    key: (flow_node
      [
        (double_quote_scalar)
        (single_quote_scalar)
      ] @property))
  (#set! priority 102))

; Block scalars ("|" literal, ">" folded): YAML_SCALAR_LIST / YAML_SCALAR_VALUE
((block_scalar) @string.block
  (#set! priority 101))

; &anchor and *alias as one token, "&" / "*" included: YAML_ANCHOR
([
  (anchor)
  (alias)
] @label
  (#set! priority 101))
