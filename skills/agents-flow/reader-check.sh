#!/usr/bin/env bash
# Garante que o FACTORY READER no ar é o DESTE workspace e que o portal aponta para ele.
# Uso (da raiz do workspace, no terminal do Orchestrator): reader-check.sh [--fix]
# Sem --fix só diagnostica (exit 1 se algo estiver errado). Com --fix sobe/realoca o leitor e corrige o portal.
set -u
FIX=0; [ "${1:-}" = "--fix" ] && FIX=1
SF="$PWD/software-factory"; RD="$SF/reader"; CONF="$SF/factory.conf"; PORTAL="FACTORY READER"
[ -f "$RD/server.py" ] || { echo "ERRO: $RD/server.py não existe (rode da raiz do workspace)"; exit 2; }

PORT=$(grep -E '^READER_PORT=' "$CONF" 2>/dev/null | head -1 | cut -d= -f2 | tr -dc '0-9')
PORT=${PORT:-8765}

owner_pid() { ss -ltnpH "sport = :$1" 2>/dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2; }
owner_dir() {  # diretório do processo que escuta na porta $1 (vazio se ninguém)
  local pid; pid=$(owner_pid "$1"); [ -n "$pid" ] && readlink "/proc/$pid/cwd" 2>/dev/null
}

start_reader() {
  (cd "$RD" && READER_PORT="$1" setsid nohup python3 "$RD/server.py" > "$RD/reader.log" 2>&1 < /dev/null &)
  for _ in 1 2 3 4 5; do sleep 1; [ "$(owner_dir "$1")" = "$RD" ] && { owner_pid "$1" > "$RD/reader.pid"; return 0; }; done
  echo "ERRO: leitor não subiu na porta $1:"; tail -5 "$RD/reader.log"; return 1
}

PROBLEMS=()
OWNER=$(owner_dir "$PORT")
if [ -z "$OWNER" ]; then
  PROBLEMS+=("leitor fora do ar na porta $PORT")
elif [ "$OWNER" != "$RD" ]; then
  PROBLEMS+=("porta $PORT ocupada por outro leitor: $OWNER")
fi

if [ ${#PROBLEMS[@]} -gt 0 ] && [ $FIX = 1 ]; then
  if [ -n "$OWNER" ] && [ "$OWNER" != "$RD" ]; then   # porta tomada por outra fábrica: não derruba, realoca
    NEW=$PORT; while o=$(owner_dir "$NEW"); [ -n "$o" ] && [ "$o" != "$RD" ]; do NEW=$((NEW+1)); done
    if grep -qE '^READER_PORT=' "$CONF"; then sed -i "s/^READER_PORT=.*/READER_PORT=\"$NEW\"/" "$CONF"
    else printf '\nREADER_PORT="%s"   # porta do FACTORY READER deste workspace (reader-check.sh)\n' "$NEW" >> "$CONF"; fi
    echo "Porta $PORT é de outro workspace; este leitor passa para $NEW (gravado em factory.conf)."
    PORT=$NEW
  fi
  [ "$(owner_dir "$PORT")" = "$RD" ] || start_reader "$PORT" || exit 1
  PROBLEMS=()
fi

# Conteúdo: a API tem que listar as notas deste workspace (FACTORY-BOARD + fichários TASK-* do canvas)
if [ ${#PROBLEMS[@]} -eq 0 ]; then
  TREE=$(curl -s --max-time 5 "localhost:$PORT/api/tree")
  echo "$TREE" | grep -q '"FACTORY-BOARD"' || PROBLEMS+=("api/tree não lista o FACTORY-BOARD")
  for s in $(maestri list 2>/dev/null | grep -o 'fichário: "TASK-[0-9]*"' | grep -o 'TASK-[0-9]*' | sort -u); do
    echo "$TREE" | grep -q "\"$s\"" || PROBLEMS+=("fichário $s do canvas não aparece no leitor")
  done
fi

# Portal: tem que apontar para a porta deste leitor
CUR=$(maestri portal info "$PORTAL" 2>/dev/null | sed -n 's/^url: *//p' | sed 's/[#?].*//')
WANT="http://localhost:$PORT/"
if [ -z "$CUR" ]; then
  PROBLEMS+=("portal '$PORTAL' não encontrado")
  [ $FIX = 1 ] && maestri portal create "$WANT" "$PORTAL" >/dev/null && echo "Portal '$PORTAL' criado em $WANT."
elif [ "${CUR%/}/" != "$WANT" ]; then
  PROBLEMS+=("portal aponta para $CUR (esperado $WANT)")
  [ $FIX = 1 ] && maestri portal edit "$PORTAL" --url "$WANT" >/dev/null && maestri portal navigate "$PORTAL" "$WANT" >/dev/null && echo "Portal corrigido para $WANT."
fi

if [ ${#PROBLEMS[@]} -eq 0 ]; then echo "OK: FACTORY READER deste workspace em $WANT"; exit 0; fi
printf 'PROBLEMA: %s\n' "${PROBLEMS[@]}"
[ $FIX = 1 ] && { echo "(correções aplicadas; rode de novo sem --fix para confirmar)"; exit 0; }
exit 1
