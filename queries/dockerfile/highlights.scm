;; extends

; Adds to nvim-treesitter's Dockerfile highlights so they can match IntelliJ
; (colors: dracula-pro.nvim, colors/dracula_pro_base.vim, "Dockerfile (IntelliJ)" section).

; Strings in exec-form arrays: CMD ["python", "main.py"], ENTRYPOINT [...], RUN [...]
(json_string) @string

; The whole $VAR / ${VAR} expansion, any case, like IntelliJ's DOCKER_VARIABLE.
; The upstream query only tags ALL_CAPS names, and only the name, not "$" or "{}".
; Priority above the default 100, so it also covers the "$" "{" "}" the upstream query colors separately.
((expansion) @variable
  (#set! priority 105))
