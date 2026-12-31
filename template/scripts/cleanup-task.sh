#!/usr/bin/env bash
# Limpeza pós-merge de uma tarefa da Software Factory (rodar no terminal do Orchestrator / Maestro).
# Uso: cleanup-task.sh TASK-NNN <clickup-id> [--dry-run]
# Só rodar depois que o humano CONFIRMAR o merge de todas as PRs da tarefa.
set -u
TASK="${1:?TASK-NNN}"; CU="${2:?clickup-id}"; DRY="${3:-}"
FACTORY_DIR="$(cd "$(dirname "$0")/.." && pwd)"           # .../software-factory
ROOT="$(cd "$FACTORY_DIR/.." && pwd)"                      # raiz do workspace
CONF="$FACTORY_DIR/factory.conf"; [ -f "$CONF" ] && . "$CONF"  # REPOS="a b", DOCS_REPO=/caminho
# TASK-003 não pode casar com TASK-003-2 nem com TASK-0031.
com_limite(){ printf '%s([^0-9a-z-]|-[^0-9]|-?$)' "$1"; }
RT="$(com_limite "$TASK")"; RC="$(com_limite "$CU")"
run(){ echo "+ $*"; [ "$DRY" = "--dry-run" ] || eval "$@"; }

echo "== Portais da tarefa (alcançáveis pelo Maestro)"
maestri list 2>/dev/null | grep -oE 'portal: "[^"]+"' | sed 's/portal: //;s/"//g' | sort -u | while read -r P; do
  case "$P" in "FACTORY READER") continue;; esac
  N=${TASK#TASK-}; case "$N" in *[!0-9]*) CURTO="$RT";; *) CURTO="(^|[^0-9])T0*$((10#$N))([^0-9-]|-[^0-9]|$)";; esac
  # Convenção (FACTORY-PROTOCOL §11): todo portal de tarefa leva TASK-NNN (ou Tnnn) ou o id do ClickUp no nome.
  if echo "$P" | grep -qiE "$RT|$CURTO|$RC"; then run "maestri portal close \"$P\""; fi
done

echo "== Fichário da tarefa"
maestri list 2>/dev/null | grep -q "fichário \"$TASK\"" && run "maestri note delete --stack \"$TASK\""

echo "== Servidores locais servindo pastas da tarefa"
for p in $(pgrep -f "[h]ttp.server"); do
  cwd=$(readlink "/proc/$p/cwd" 2>/dev/null)
  if echo "$cwd" | grep -qiE "$RT|$RC"; then run "kill $p"; fi
done

echo "== Pastas locais da tarefa (já publicadas no repo de documentação)"
for d in "$FACTORY_DIR/evidence/$TASK" "$FACTORY_DIR/prototypes/$TASK"; do [ -d "$d" ] && run "rm -rf \"$d\""; done

echo "== Git: worktrees e branches locais da tarefa (só se já mergeadas)"
for R in ${REPOS:-} ${DOCS_REPO:-}; do
  [ -d "$R/.git" ] || [ -f "$R/.git" ] || continue
  git -C "$R" fetch -q origin 2>/dev/null
  git -C "$R" worktree list --porcelain | awk '/^worktree /{w=$2} /^branch /{print w" "$2}' | grep -iE "$RC" | while read -r W B; do
    [ "$W" = "$R" ] && continue; run "git -C \"$R\" worktree remove --force \"$W\""; done
  for B in $(git -C "$R" for-each-ref --format='%(refname:short)' refs/heads | grep -iE "$RC"); do
    cur=$(git -C "$R" branch --show-current)
    [ "$cur" = "$B" ] && run "git -C \"$R\" checkout -q main && git -C \"$R\" pull -q --ff-only origin main"
    if git -C "$R" merge-base --is-ancestor "$B" origin/main 2>/dev/null || [ -n "$(gh pr list -R "$(git -C "$R" remote get-url origin | sed -E 's#.*github.com[:/](.*)\.git#\1#')" --head "$B" --state merged --json number --jq '.[0].number' 2>/dev/null)" ]; then
      run "git -C \"$R\" branch -D \"$B\""
    else echo "  ! $B em $R NÃO está mergeada: mantida"; fi
  done
done
echo "== Feito. Atualize o FACTORY-BOARD (Concluídas) e o 00-TASK foi removido junto com o fichário."
