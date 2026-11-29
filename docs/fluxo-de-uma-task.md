# Fluxo de uma task, ponta a ponta

1. **Você:** `/agents-flow 86abc123`
2. **Orchestrator:**
   - lê a task e o anexo (GIFs são vistos quadro a quadro num portal);
   - cria o `TASK-NNN` e escolhe a trilha;
   - se o escopo for amplo, faz **uma** pergunta;
   - despacha o Lumen.
3. **Lumen:** analisa o código pela `main` e traz perguntas numeradas, com recomendação. Você responde, e ele fecha o PRD.
4. **Você aprova o PRD.** Interpretações que ele fez ficam marcadas para você confirmar junto.
5. **Girder:** TECHSPEC com caminhos reais, contratos, testes por critério e riscos. O Orchestrator confere a cobertura e os caminhos.
6. **Prisma** (se houver tela): design e, se você quiser ver, um protótipo HTML navegável aberto num portal.
7. **Forja:** branch isolada, testes antes, implementação, lint/typecheck/build comparados com a `main` e commit. Ele sobe o front local.
8. **Vigia:** revisão do diff, suíte de testes e E2E pelo **portal do Maestri**.
   - Se reprovar, o Orchestrator abre um ciclo de correção (até 3) e o Vigia passa os bugs ao Forja.
   - Se aprovar, entrega o **plano de teste manual** (`TASK-NNN-08-MANUAL-TEST`).
9. **Você testa** (opcional) e **aprova o QA**, já autorizando as PRs.
10. **Farol:**
    - abre a PR de código;
    - abre a PR no repositório de docs (plano, spec, verificação, roteiro e evidências);
    - publica o comentário para o PO no ClickUp.
11. **Você faz o merge** e diz "mergeei", ou roda `/agents-flow merged TASK-NNN`. O Orchestrator confere as PRs, move para "Concluídas" e roda a limpeza.
