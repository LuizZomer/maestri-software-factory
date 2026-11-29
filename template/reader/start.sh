#!/usr/bin/env bash
# Sobe o Factory Reader (porta 8765). Rode de um terminal do Maestri conectado às notas (ex.: o Orchestrator).
cd "$(dirname "$0")"
[ -f reader.pid ] && kill "$(cat reader.pid)" 2>/dev/null
setsid nohup python3 "$PWD/server.py" > "$PWD/reader.log" 2>&1 < /dev/null &
echo $! > reader.pid
sleep 1; cat reader.log
