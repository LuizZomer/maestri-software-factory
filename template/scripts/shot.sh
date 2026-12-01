#!/usr/bin/env bash
# Tira screenshot de um portal do Maestri e copia para ./shots (dentro do cwd do agente),
# imprimindo o caminho novo. Evita o pedido de permissão de leitura fora dos diretórios de trabalho.
# Uso: shot.sh "<nome do portal>" [nome-do-arquivo.png]
set -euo pipefail
PORTAL="${1:?nome do portal}"; NAME="${2:-shot-$(date +%H%M%S).png}"
SRC="$(maestri portal check "$PORTAL" | tail -1 | tr -d '\r')"
mkdir -p ./shots
cp "$SRC" "./shots/$NAME"
echo "$(pwd)/shots/$NAME"
