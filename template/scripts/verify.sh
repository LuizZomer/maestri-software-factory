#!/usr/bin/env bash
# Verificação rápida e escopada de um repositório (lint, typecheck e testes em paralelo, só no que o diff toca).
#
# Uso:
#   verify.sh <repo-dir> [--mode fast|full] [--base origin/develop] [--task TASK-NNN] [--reuse] [--dry-run]
#
# fast (padrão): lint só nos arquivos alterados, typecheck do projeto e testes RELACIONADOS ao diff
#                (jest --findRelatedTests / vitest related). Build só se o diff tocou config/tipos públicos.
# full:          lint, typecheck, suíte completa de testes e build. Rodar 1x no fim das trilhas Médio/Full.
# --reuse:       se já existe um resultado OK para o MESMO commit + mesmo diff, não roda de novo (usado pelo Vigia).
#
# Config opcional por repositório (fora do repo de código): software-factory/verify/<nome-do-repo>.conf
#   VERIFY_LINT="npx eslint {files}"            # {files} = arquivos alterados (ts/js/tsx/jsx/vue)
#   VERIFY_TYPECHECK="npx tsc --noEmit"
#   VERIFY_TEST_RELATED="npx jest --findRelatedTests {files} --passWithNoTests=false"
#   VERIFY_TEST_FULL="npm test --silent"
#   VERIFY_BUILD="npm run build"
#   VERIFY_BUILD_TRIGGERS="tsconfig|package.json|vite.config|next.config|nest-cli|\.d\.ts$"
# Sem conf, detecta o stack pelo package.json (npm/pnpm/yarn, jest/vitest, eslint, tsc).
#
# Saída: resumo curto no stdout (o que rodou, tempo, OK/FALHA); logs completos em
# software-factory/evidence/<TASK>/verify/ (ou /tmp se não houver --task). Códigos: 0 OK, 1 falha, 2 uso.
set -u
REPO=""; MODE=fast; BASE=""; TASK=""; REUSE=0; DRY=0
while [ $# -gt 0 ]; do
  case "$1" in
    --mode) MODE="${2:-}"; shift 2;;
    --base) BASE="${2:-}"; shift 2;;
    --task) TASK="${2:-}"; shift 2;;
    --reuse) REUSE=1; shift;;
    --dry-run) DRY=1; shift;;
    -h|--help) sed -n 2,24p "$0"; exit 0;;
    *) [ -z "$REPO" ] && REPO="$1" || { echo "argumento inesperado: $1"; exit 2; }; shift;;
  esac
done
[ -n "$REPO" ] && [ -d "$REPO" ] || { echo "uso: verify.sh <repo-dir> [--mode fast|full] ..."; exit 2; }
case "$MODE" in fast|full) ;; *) echo "modo inválido: $MODE"; exit 2;; esac
REPO="$(cd "$REPO" && pwd)"
FACTORY_DIR="$(cd "$(dirname "$0")/.." && pwd)"
NAME="$(basename "$REPO")"
cd "$REPO" || exit 2

# base do diff: --base, senão factory.conf BASE_BRANCH, senão origin/develop|main
if [ -z "$BASE" ]; then
  [ -f "$FACTORY_DIR/factory.conf" ] && . "$FACTORY_DIR/factory.conf"
  for c in "origin/${BASE_BRANCH:-}" origin/develop origin/main; do
    [ "$c" != "origin/" ] && git rev-parse --verify -q "$c" >/dev/null && { BASE="$c"; break; }
  done
fi
[ -n "$BASE" ] || { echo "não achei a branch base (use --base)"; exit 2; }
MB="$(git merge-base "$BASE" HEAD 2>/dev/null || echo "$BASE")"

# arquivos alterados (commits da branch + working tree + untracked)
CHANGED="$( { git diff --name-only --diff-filter=ACMR "$MB" HEAD; git diff --name-only --diff-filter=ACMR HEAD; git ls-files --others --exclude-standard; } | sort -u)"
CODE_FILES="$(echo "$CHANGED" | grep -E '\.(ts|tsx|js|jsx|mjs|cjs|vue)$' || true)"

# chave de cache: commit + hash do diff do working tree + modo
SIG="$(git rev-parse HEAD)-$( { git diff HEAD; git ls-files --others --exclude-standard | xargs -r sha1sum 2>/dev/null; } | sha1sum | cut -c1-10)"
if [ -n "$TASK" ]; then OUT="$FACTORY_DIR/evidence/$TASK/verify"; else OUT="${TMPDIR:-/tmp}/factory-verify"; fi
mkdir -p "$OUT"
MARK="$OUT/$NAME-$SIG"
# um OK em 'full' vale também para 'fast'
if [ "$REUSE" = 1 ]; then
  for m in "$MODE" full; do
    if [ -f "$MARK.$m.ok" ]; then echo "REUSADO: $NAME @ ${SIG:0:8} já verificado ($m) em $(cat "$MARK.$m.ok"). Nada a rodar."; exit 0; fi
  done
  echo "sem resultado reutilizável para $NAME @ ${SIG:0:8}: rodando $MODE."
fi

# ---- detecção do stack
PM=npm; [ -f pnpm-lock.yaml ] && PM=pnpm; [ -f yarn.lock ] && PM=yarn
has_script(){ [ -f package.json ] && node -e "process.exit((require('./package.json').scripts||{})['$1']?0:1)" 2>/dev/null; }
has_dep(){ [ -f package.json ] && node -e "const p=require('./package.json');process.exit(((p.dependencies||{})['$1']||(p.devDependencies||{})['$1'])?0:1)" 2>/dev/null; }
CONF="$FACTORY_DIR/verify/$NAME.conf"; [ -f "$CONF" ] && . "$CONF"
RUNX="npx"; [ "$PM" = pnpm ] && RUNX="pnpm exec"; [ "$PM" = yarn ] && RUNX="yarn"
[ -z "${VERIFY_LINT:-}" ] && has_dep eslint && VERIFY_LINT="$RUNX eslint {files}"
[ -z "${VERIFY_TYPECHECK:-}" ] && { has_script typecheck && VERIFY_TYPECHECK="$PM run typecheck" || { [ -f tsconfig.json ] && has_dep typescript && VERIFY_TYPECHECK="$RUNX tsc --noEmit"; }; }
if [ -z "${VERIFY_TEST_RELATED:-}" ]; then
  has_dep vitest && VERIFY_TEST_RELATED="$RUNX vitest related --run {files}"
  has_dep jest && VERIFY_TEST_RELATED="$RUNX jest --findRelatedTests {files}"
fi
if [ -z "${VERIFY_TEST_FULL:-}" ]; then has_script test && VERIFY_TEST_FULL="$PM test"; fi
[ -z "${VERIFY_BUILD:-}" ] && has_script build && VERIFY_BUILD="$PM run build"
TRIG="${VERIFY_BUILD_TRIGGERS:-tsconfig|package\.json|vite\.config|next\.config|nest-cli|\.d\.ts$}"

FILES_ARG="$(echo "$CODE_FILES" | tr '\n' ' ')"
sub(){ echo "${1//\{files\}/$FILES_ARG}"; }

# ---- monta a lista de passos
declare -a NAMES CMDS
add(){ NAMES+=("$1"); CMDS+=("$2"); }
if [ -z "$CODE_FILES" ] && [ "$MODE" = fast ]; then
  echo "diff sem arquivos de código ($NAME): nada a verificar em modo fast."; touch "$MARK.fast.ok" 2>/dev/null; date +%F\ %T > "$MARK.fast.ok"; exit 0
fi
if [ "$MODE" = fast ]; then
  [ -n "${VERIFY_LINT:-}" ] && add lint "$(sub "$VERIFY_LINT")"
  [ -n "${VERIFY_TYPECHECK:-}" ] && add typecheck "$VERIFY_TYPECHECK"
  [ -n "${VERIFY_TEST_RELATED:-}" ] && add test-related "$(sub "$VERIFY_TEST_RELATED")"
  [ -n "${VERIFY_BUILD:-}" ] && echo "$CHANGED" | grep -Eq "$TRIG" && add build "$VERIFY_BUILD"
else
  [ -n "${VERIFY_LINT:-}" ] && add lint "$(sub "$VERIFY_LINT")"
  [ -n "${VERIFY_TYPECHECK:-}" ] && add typecheck "$VERIFY_TYPECHECK"
  [ -n "${VERIFY_TEST_FULL:-}" ] && add test-full "$VERIFY_TEST_FULL"
  [ -n "${VERIFY_BUILD:-}" ] && add build "$VERIFY_BUILD"
fi
[ "${#NAMES[@]}" -gt 0 ] || { echo "nenhum passo detectado para $NAME (crie software-factory/verify/$NAME.conf)."; exit 2; }

echo "verify[$MODE] $NAME @ ${SIG:0:8} · base ${BASE} · $(echo "$CODE_FILES" | grep -c . ) arquivo(s) de código"
if [ "$DRY" = 1 ]; then for i in "${!NAMES[@]}"; do echo "  - ${NAMES[$i]}: ${CMDS[$i]}"; done; exit 0; fi

# ---- roda em paralelo
START=$(date +%s); declare -a PIDS
for i in "${!NAMES[@]}"; do
  ( s=$(date +%s); bash -c "${CMDS[$i]}" > "$OUT/$NAME-${NAMES[$i]}.log" 2>&1; rc=$?; echo "$rc $(( $(date +%s) - s ))" > "$OUT/$NAME-${NAMES[$i]}.rc" ) &
  PIDS+=($!)
done
wait "${PIDS[@]}"
FAIL=0
for i in "${!NAMES[@]}"; do
  read -r rc secs < "$OUT/$NAME-${NAMES[$i]}.rc"
  if [ "$rc" = 0 ]; then echo "  OK    ${NAMES[$i]} (${secs}s)"; else
    FAIL=1; echo "  FALHA ${NAMES[$i]} (${secs}s) · log: $OUT/$NAME-${NAMES[$i]}.log"; tail -n 15 "$OUT/$NAME-${NAMES[$i]}.log" | sed 's/^/        /'
  fi
done
echo "total $(( $(date +%s) - START ))s · logs em $OUT"
if [ "$FAIL" = 0 ]; then date '+%F %T' > "$MARK.$MODE.ok"; echo "RESULTADO: OK"; exit 0; fi
echo "RESULTADO: FALHA"; exit 1
