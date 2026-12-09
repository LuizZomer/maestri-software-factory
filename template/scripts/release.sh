#!/usr/bin/env bash
# Parte mecânica do release: confere a branch, faz push e abre a PR de código. Só rodar COM autorização humana.
#
# Uso: release.sh <repo-dir> --title "<título>" --body-file <pr.md> [--base develop] [--draft] [--check-only]
#
# Confere: branch != main/develop, working tree limpo, branch contém a base (sem conflito), commits à frente da base.
# --check-only: só confere (para o Orchestrator/Farol validarem antes de pedir autorização).
# NÃO faz merge, NÃO mexe em main/develop. A PR de docs e o comentário do PO não são feitos aqui
# (dependem do repositório de docs e do ClickUp): ficam com o Farol (ou o Orchestrator).
# Saída: linha final `PR: <url>` (ou `OK: pronto` no --check-only).
set -u
REPO=""; TITLE=""; BODY=""; BASE=""; DRAFT=""; CHECK=0
while [ $# -gt 0 ]; do
  case "$1" in
    --title) TITLE="${2:-}"; shift 2;;
    --body-file) BODY="${2:-}"; shift 2;;
    --base) BASE="${2:-}"; shift 2;;
    --draft) DRAFT="--draft"; shift;;
    --check-only) CHECK=1; shift;;
    -h|--help) sed -n 2,11p "$0"; exit 0;;
    *) [ -z "$REPO" ] && REPO="$1" || { echo "argumento inesperado: $1"; exit 2; }; shift;;
  esac
done
[ -d "$REPO" ] || { echo "uso: release.sh <repo-dir> --title T --body-file F [--base B]"; exit 2; }
cd "$REPO" || exit 2
FACTORY_DIR="$(cd "$(dirname "$0")/.." && pwd)"
[ -z "$BASE" ] && [ -f "$FACTORY_DIR/factory.conf" ] && . "$FACTORY_DIR/factory.conf" && BASE="${BASE_BRANCH:-}"
[ -z "$BASE" ] && BASE=develop
git fetch -q origin || { echo "BLOQUEADO: git fetch falhou"; exit 1; }
BR="$(git branch --show-current)"
case "$BR" in ""|main|master|develop) echo "BLOQUEADO: branch atual '$BR' não é uma branch de tarefa"; exit 1;; esac
[ -z "$(git status --porcelain)" ] || { echo "BLOQUEADO: working tree sujo"; git status --short | head; exit 1; }
git rev-parse --verify -q "origin/$BASE" >/dev/null || { echo "BLOQUEADO: origin/$BASE não existe"; exit 1; }
git merge-base --is-ancestor "origin/$BASE" HEAD || { echo "BLOQUEADO: a branch não contém origin/$BASE (atualize a base; se houver conflito, volte para a Forja)"; exit 1; }
AHEAD="$(git rev-list --count "origin/$BASE"..HEAD)"
[ "$AHEAD" -gt 0 ] || { echo "BLOQUEADO: nenhum commit à frente de origin/$BASE"; exit 1; }
echo "ok: $BR · $AHEAD commit(s) à frente de origin/$BASE · tree limpo"
if [ "$CHECK" = 1 ]; then echo "OK: pronto para push/PR"; exit 0; fi
[ -n "$TITLE" ] && [ -f "$BODY" ] || { echo "faltam --title e --body-file"; exit 2; }
git push -u origin "$BR" 2>&1 | tail -n 3 || exit 1
URL="$(gh pr create --base "$BASE" --head "$BR" --title "$TITLE" --body-file "$BODY" $DRAFT 2>&1 | tail -n 1)"
case "$URL" in http*) echo "PR: $URL";; *) echo "FALHA ao abrir a PR: $URL"; exit 1;; esac
