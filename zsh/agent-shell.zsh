# Sourced from ~/.zshenv; agents-sync adds the line.
# Claude Code and Codex run commands with `zsh -c`. There, pass a glob that
# matches nothing through as text, as bash does, instead of failing the command.
# Interactive shells and script files keep zsh's default.
if [[ ! -o interactive && -n ${ZSH_EXECUTION_STRING-} ]]; then
    setopt nonomatch
fi
