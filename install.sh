#!/usr/bin/env bash
# Instala a Software Factory no ~/.claude de quem clonou este repositório.
# Padrão: cria LINKS (atualize com `git pull`). Use --copy para copiar e --dry-run para só mostrar.
set -euo pipefail
REPO="$(cd "$(dirname "$0")" && pwd)"
CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
MODE=link; DRY=0
for a in "$@"; do case "$a" in --copy) MODE=copy;; --dry-run) DRY=1;; -h|--help) sed -n 2,4p "$0"; exit 0;; esac; done
run(){ echo "+ $*"; [ "$DRY" = 1 ] || "$@"; }
place(){ # origem destino
  local src="$1" dst="$2"
  if [ -L "$dst" ] && [ "$(readlink "$dst")" = "$src" ]; then echo "= $dst (já aponta para o repo)"; return; fi
  if [ -e "$dst" ] || [ -L "$dst" ]; then
    # backup FORA de ~/.claude/skills (senão o Claude Code carrega o backup como skill duplicada)
    local bk="$CLAUDE_DIR/.software-factory-backups/$(date +%Y%m%d%H%M%S)"; run mkdir -p "$bk"; run mv "$dst" "$bk/"
  fi
  if [ "$MODE" = link ]; then run ln -s "$src" "$dst"; else run cp -r "$src" "$dst"; fi
}
run mkdir -p "$CLAUDE_DIR/skills"
place "$REPO/skills/agents-flow"    "$CLAUDE_DIR/skills/agents-flow"
place "$REPO/skills/agents-loop"    "$CLAUDE_DIR/skills/agents-loop"
place "$REPO/skills/qa-flow"       "$CLAUDE_DIR/skills/qa-flow"
place "$REPO/skills/qa-setup"      "$CLAUDE_DIR/skills/qa-setup"
place "$REPO/skills/factory-setup"  "$CLAUDE_DIR/skills/factory-setup"
place "$REPO/skills/factory-metrics" "$CLAUDE_DIR/skills/factory-metrics"
place "$REPO/skills/fast-verify"     "$CLAUDE_DIR/skills/fast-verify"
place "$REPO/template"              "$CLAUDE_DIR/software-factory-template"
echo
echo "Pronto ($MODE). Abra o Claude Code num terminal Maestro do Maestri e rode /factory-setup no workspace do projeto."
for b in maestri claude gh python3 git; do command -v "$b" >/dev/null || echo "! pré-requisito ausente: $b"; done
