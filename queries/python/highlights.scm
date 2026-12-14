;; extends

; Adds to nvim-treesitter's Python highlights so they can match PyCharm
; (colors: dracula-pro.nvim, colors/dracula_pro_base.vim, "Python (PyCharm)" section).

; Each bracket type has its own color: PY.PARENTHS, PY.BRACKETS, PY.BRACES
([
  "("
  ")"
] @punctuation.bracket.round
  (#set! priority 101))

([
  "["
  "]"
] @punctuation.bracket.square
  (#set! priority 101))

; Only real braces: the "{" "}" of f-string fields keep their own color (PY.FSTRING_FRAGMENT_BRACES)
; (A predicate after a top-level [...] would become its own empty pattern, so the priority
; is set inside the pattern.)
([
  (dictionary
    [
      "{"
      "}"
    ] @punctuation.bracket.curly)
  (set
    [
      "{"
      "}"
    ] @punctuation.bracket.curly)
  (dictionary_comprehension
    [
      "{"
      "}"
    ] @punctuation.bracket.curly)
  (set_comprehension
    [
      "{"
      "}"
    ] @punctuation.bracket.curly)
]
  (#set! priority 101))

; Dunder names: PY.PREDEFINED_USAGE (__name__, obj.__dict__, super().__init__())
; Upstream tags __name__ like None (@constant.builtin), and "def __init__" like a class call.
((identifier) @variable.predefined
  (#lua-match? @variable.predefined "^__.*__$")
  (#set! priority 101))

; ...and their definitions: PY.PREDEFINED_DEFINITION (def __init__, def __eq__)
(function_definition
  name: (identifier) @function.predefined
  (#lua-match? @function.predefined "^__.*__$")
  (#set! priority 102))

; f-string format spec: the text is string, its ":" is PY.FSTRING_FRAGMENT_COLON
((format_specifier) @string
  (#set! priority 101))

(format_specifier
  ":" @punctuation.special
  (#set! priority 102))
