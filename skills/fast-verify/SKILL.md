---
name: fast-verify
description: Verifica rápido uma mudança num repositório rodando só o que o diff exige (lint dos arquivos alterados, typecheck e testes relacionados em paralelo; build só se tocou config), com reaproveitamento por commit. Use quando o usuário digitar /fast-verify, pedir para "rodar só o que mudou", "testar rápido" ou antes de dar DONE numa tarefa pequena.
user-invocable: true
---

# /fast-verify: testar só o que mudou

Funciona em qualquer repositório com `package.json` (jest/vitest, eslint, tsc). Usa o script da fábrica; se ele não existir no workspace, use o do template: `~/.claude/software-factory-template/scripts/verify.sh`.

1. Descubra o repositório (cwd, ou o que o usuário citou) e a base (`origin/develop` ou `origin/main`; `--base` se for outra).
2. Veja o plano sem rodar: `verify.sh <repo> --dry-run`. Se não houver passo de lint/typecheck/teste relacionado, crie `software-factory/verify/<nome-do-repo>.conf` (modelo: `verify/exemplo.conf.example`) com os comandos que funcionam; não escreva dentro do repositório de código.
3. Rode `verify.sh <repo> --mode fast` (acrescente `--task TASK-NNN` dentro da fábrica, para os logs irem para `evidence/TASK-NNN/verify/`).
4. Resultado: reporte as linhas OK/FALHA e, nas falhas, o trecho do log. Não cole saída inteira.
5. `--mode full` (suíte completa e build) só uma vez no fim, ou se o usuário pedir. `--reuse` pula tudo se o mesmo commit já foi verificado.
