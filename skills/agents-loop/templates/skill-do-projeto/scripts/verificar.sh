#!/usr/bin/env bash
# Verificação completa deste repositório. O /agents-loop roda isto na raiz da worktree e só olha o código de saída.
#
# Contrato:  0 = tudo certo · qualquer outro = falhou. Na dúvida, falhe.
#   LOOP_BASE  branch com a qual comparar (ex.: origin/develop)      LOOP_TASK  id da task
#   Uma worktree nova não tem dependências instaladas: instale aqui o que faltar.
#   Não pode deixar arquivos sem commit para trás.
#   Linhas "ATENÇÃO ..." aparecem para o Orchestrator, sem reprovar.
set -euo pipefail
BASE="${LOOP_BASE:-origin/develop}"

# ---- 1. Preencha para este projeto -------------------------------------------------
TESTES=''          # regex dos caminhos de teste
TESTE_PULADO=''    # regex de teste pulado ou isolado nesta linguagem

verificar() {
  # instalar dependências, se faltarem; lint; tipos; TODOS os testes; build
  # Encadeie tudo com && para que qualquer falha derrube a verificação:
  #   instalar && lint && testar && compilar
  # Antes de confiar nela, quebre algo de propósito e veja se ela falha.
  echo "verificar.sh ainda não foi preenchido para este projeto"; return 1
}

# ---- 2. Comum ----------------------------------------------------------------------
if [ -n "$TESTES" ]; then
  git -c core.quotepath=off diff --name-status --diff-filter=MDR "$BASE" HEAD | while IFS=$'\t' read -r tipo arq _; do
    if [[ "$arq" =~ $TESTES ]]; then echo "ATENÇÃO teste existente alterado ou apagado ($tipo): $arq"; fi
  done
fi
if [ -n "$TESTE_PULADO" ] && git diff -U0 "$BASE" HEAD -- . ':!.claude' | grep -E '^\+' | grep -vE '^\+\+\+' | grep -E "$TESTE_PULADO"; then
  echo "FALHA: há teste pulado ou isolado nesta mudança"; exit 1
fi
set +e; ( set -e; verificar ); rc=$?
if [ "$rc" -eq 0 ]; then echo "verificação completa: OK"; else echo "verificação completa: FALHA"; fi
exit "$rc"
