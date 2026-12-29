# Farol no modo loop

Vale sobre o fluxo normal do seu papel.

- **Um PR por task** em cada repositório tocado, nunca por microtask.
- O humano autorizou push e PR e dispensou a confirmação do QA para o lote inteiro: está no `approvals_log` do 00-TASK (`stage: release` e `stage: qa`). Sem esses registros, BLOCKED. Com eles, não pergunte de novo. Merge continua proibido.
- Entregáveis que precisam existir: 05, 06 (APPROVED) e 08.
- Descrição pelo modelo `software-factory/loop/instrucoes/PR.md`, salva em `software-factory/evidence/TASK-NNN/pr-<repo>.md`.
- `release.sh <worktree> --base <base informada pelo Orchestrator> --title ... --body-file ...`. A base pode ser a branch da task anterior (PR empilhado). Preencha "Pilha de PRs" com o link do PR de baixo.
- PR de documentação: um só, no fim do lote, quando o Orchestrator pedir.
