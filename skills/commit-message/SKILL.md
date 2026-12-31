---
name: commit-message
description: Padrão de nome de commit e de título de PR em qualquer projeto, no formato Conventional Commits (feat, fix, chore, docs, refactor, test...). Use sempre que for criar, sugerir, reescrever ou revisar uma mensagem de commit ou o título de um PR, mesmo que o usuário peça só "commita isso".
---

# Nome de commit

```
<tipo>(<escopo>): <descrição> (<referência>)
```

`feat(backend): criar a rota de saúde (TASK-001 TK-06)`

## Tipo: obrigatório, um destes
| Tipo | Quando |
|---|---|
| `feat` | O sistema passa a fazer algo novo |
| `fix` | Corrige um comportamento errado |
| `refactor` | Muda o código sem mudar o comportamento |
| `perf` | Só melhora o desempenho |
| `test` | Só cria ou corrige testes |
| `docs` | Só documentação |
| `style` | Só formatação |
| `build` | Dependências, empacotamento, Dockerfile |
| `ci` | Workflows e scripts de CI |
| `chore` | Manutenção que não cabe nos outros |
| `revert` | Desfaz um commit |

Escolha pelo efeito principal, não pelos arquivos: função nova com testes é `feat`. Dois tipos com o mesmo peso são dois commits, salvo quando o processo do projeto pede um só.

## Regras
- **Escopo:** opcional; a pasta ou o módulo, em minúsculas (`app`, `backend`, `auth`). Sem escopo claro, omita.
- **Descrição:** diz o que muda, com verbo no infinitivo, inicial minúscula e sem ponto final. No idioma do histórico do repositório.
- **Tamanho:** a primeira linha tem até 72 caracteres sem contar a referência.
- **Referência:** o número da task ou issue vai no fim, entre parênteses, nunca no lugar do tipo. Não há? Omita.
- **Corpo:** só quando o motivo não é óbvio, depois de uma linha em branco. Explica o porquê.
- **Quebra de compatibilidade:** `!` antes dos dois-pontos e `BREAKING CHANGE: <o que quebra>` no rodapé.
- Linhas de atribuição exigidas pela ferramenta ficam no rodapé.

O projeto tem regra própria escrita (commitlint, CONTRIBUTING, AGENTS.md)? Ela vale sobre esta. Não reescreva commits já publicados só para ajustar o nome.

## Exemplos
| Errado | Certo |
|---|---|
| `TASK-001 TK-05: validar a entrada` | `feat(backend): validar a entrada com schema (TASK-001 TK-05)` |
| `ajustes` | `fix(auth): recusar token expirado` |
| `feat: Atualizado o README.` | `docs: explicar como subir o ambiente` |
