# Apêndice: release — {{PROJECT_NAME}}
> Lido por Farol e Orchestrator. Referenciado pelo FACTORY-PROTOCOL (core).

## Padrão de release (Release Manager, sempre, nesta ordem)
1. a(s) PR(s) de código: **mecânica por `software-factory/scripts/release.sh <repo> --title ... --body-file ... --base <base>`** (confere branch ≠ main/develop, tree limpo, base contida, commits à frente; faz push e `gh pr create`). Use `--check-only` antes de pedir autorização. A descrição da PR sai do `05-IMPLEMENTATION` e do `00-TASK`, sem reescrever o que já está lá;
2. a PR no repositório de documentação (abaixo);
3. um **comentário na task do ClickUp para o PO**: curto, em linguagem de negócio, sem detalhe técnico. Contém: o que mudou, onde, regras e fórmulas, o que não entra e pontos para o PO confirmar, com os links das PRs no final. Sem menções @ e **sem alterar o status da task**.

Nenhuma PR é aberta sem autorização humana; o comentário é publicado junto com as PRs autorizadas. Nunca fazer merge.

## Documentação persistida: InnSpire Docs (NÃO no repositório de código)
- Os documentos da tarefa NÃO vão para os repositórios de código (nada de `docs/factory/`). Decisão humana, 2026-11-29.
- O destino oficial é o InnSpire Docs: `{{DOCS_REPO}}` (repo `{{DOCS_REPO_SLUG}}`), pasta `{{DOCS_PROJECT_PATH}}/`, no formato da skill innspire-ia (`.claude/skills/innspire-ia/references/innspire-docs-adapter.md`):
  - `Planos/<Status>/CU-<id>-<slug>.md` (plano canônico com frontmatter);
  - `Dev Flow/<id>/spec.md`, `verification.md`, `manual-test-script.md`;
  - `Testes/<id>/result.json`, `evidencias-<id>.html/.pdf` (render da skill) e `screenshots/`;
  - nota `00 E-commerce.md` atualizada.
- Fluxo: branch `docs/<id>-<slug>` a partir de `origin/main` atualizada; `node scripts/sync-plan-tables.mjs --write`, revertendo tudo fora de `{{DOCS_PROJECT_ROOT}}` (`git checkout origin/main -- <arquivo>`); `node scripts/validate-innspire-docs.mjs`; commit, push e PR para main, SEM merge.
- Trilha Express: a documentação se resume a `Planos/` + `Dev Flow/<id>/verification.md` e ao `manual-test-script.md`; sem `spec.md` se não houve PRD.
