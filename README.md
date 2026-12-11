# Maestri Software Factory

Uma **fábrica de software multi-agente** no [Maestri](https://maestri.app) com Claude Code: um **Orchestrator** coordena 6 especialistas, que levam uma task do ClickUp até a PR. O caminho passa por especificação, arquitetura, design, implementação, QA e release, com aprovação humana nos pontos que importam.

```
 ClickUp ──/agents-flow──▶ Orchestrator (você conversa com ele)
                              │
   Lumen ─▶ Girder ─▶ Prisma ─▶ Forja ─▶ Vigia ─▶ Farol ──▶ PRs + docs + comentário PO
   PRD      TECHSPEC  DESIGN    código    QA       release
     ▲ aprovação humana            ▲ ciclos de correção (máx. 3)   ▲ aprovação humana
```

## O que vem no repositório

| Pasta | Conteúdo |
|---|---|
| `skills/agents-flow` | `/agents-flow`: entrada de tasks, fila e encerramento pós-merge |
| `skills/qa-flow` | `/qa-flow`: QA em esteira de tasks já em homologação; o agente de QA testa em silêncio, plano e roteiro manual ficam no FACTORY READER, texto de redev no fim |
| `skills/qa-setup` | `/qa-setup`: workspace enxuto só de QA (Orchestrator + Vigia · QA + FACTORY READER + portal), pergunta URL e credenciais |
| `skills/factory-setup` | `/factory-setup`: monta a fábrica num workspace novo (ou atualiza uma existente) |
| `skills/factory-metrics` | `/factory-metrics`: onde o tempo da fábrica está indo (IA × espera humana, por etapa e trilha) |
| `skills/fast-verify` | `/fast-verify`: roda só o que o diff exige (lint, typecheck, testes relacionados) em qualquer repositório |
| `template/` | Protocolo core (com `{{placeholders}}`), board, templates 00–08, 8 prompts de papel (incl. consultor descartável), leitor web e scripts (`new-task.py`, `board.py`, `verify.sh`, `release.sh`, `metrics.py`, `shot.sh`, `cleanup-task.sh`), apêndices do protocolo (`template/protocol/`) e o kit de QA (`template/qa/`: modelos de nota, `qa.conf.example`, `qa-new-task.py`) |
| `docs/` | Como funciona, QA Flow, fluxo de uma task, configuração do Maestri e lições aprendidas |
| `examples/exemplo-ecommerce` | Protocolo preenchido de um projeto real (sanitizado), como referência |

## Pré-requisitos

- **Maestri** com **Maestro Mode** no terminal do Orchestrator, e as skills `maestri`, `maestri-manager`, `maestri-workspace` e `maestri-portal`, que vêm com o próprio Maestri.
- **Claude Code** (`claude`) logado. Plano Team recomendado; Pro funciona, com limites menores.
- **GitHub CLI** (`gh`) logado e com acesso aos repositórios.
- **ClickUp MCP** conectado ao Claude Code.
- Um **repositório de documentação** (ex.: InnSpire Docs), com a skill/adaptador de docs do time, se houver.
- `git` e `python3` (para o leitor web e os scripts).

## Instalação

```bash
git clone git@github.com:LuizZomer/maestri-software-factory.git
cd maestri-software-factory
./install.sh            # cria links no ~/.claude (atualize depois com git pull)
# ./install.sh --copy   # copia em vez de linkar
# ./install.sh --dry-run
```

O script coloca `skills/agents-flow`, `skills/qa-flow`, `skills/qa-setup` e `skills/factory-setup` em `~/.claude/skills/` e o `template/` em `~/.claude/software-factory-template/`. Se já existir algo no destino, ele move para `~/.claude/.software-factory-backups/<data>/`, fora da pasta de skills, para não virar skill duplicada.

## Primeiro uso num projeto

1. No Maestri, abra o workspace do projeto e um terminal Claude Code com **Maestro Mode** ligado.
2. Rode **`/factory-setup`**. A skill:
   - investiga o projeto (CLAUDE.md, docker-compose, scripts, seeds);
   - pergunta o que faltar: repositórios, repositório de docs, lista do ClickUp, ambiente local e plano;
   - monta tudo: presets, roles, os 6 agentes, notas, conexões, leitor e partitura;
   - valida com um teste rápido entre os agentes.
3. Abra o portal **FACTORY READER** (http://localhost:8765) para ler os documentos formatados.

## Dia a dia

| Comando | O que faz |
|---|---|
| `/agents-flow 86abc123` | Abre a task, escolhe a trilha e despacha a primeira etapa |
| `/agents-flow id1 id2, id3` | A primeira entra; as demais vão para a fila (modo esteira) |
| `/agents-flow` | Mostra o estado da fábrica (em andamento, aguardando você, fila) |
| `/agents-flow merged TASK-007` | Depois do seu merge: fecha a task e **limpa o Maestri** (portais, fichário, servidores, branches) |
| `/qa-setup` | Prepara o workspace de QA (agente de QA, leitor, portal, URL e credenciais) |
| `/qa-flow id1, id2` | QA em esteira: o agente testa em silêncio; você acompanha o plano no FACTORY READER e recebe só o feedback final, o roteiro manual e o texto de redev |
| `/qa-flow done <id>` / `redev <id>` | Aprova a task ou devolve o texto de redev |

**Onde você entra** (o resto é automático):
1. Responder às perguntas de esclarecimento do PRD.
2. **Aprovar o PRD.**
3. **Aprovar o QA.** Você recebe um plano de teste manual, se quiser testar.
4. **Autorizar as PRs.**
5. Fazer o merge e avisar ("mergeei"), para a limpeza rodar.

**Trilhas** (o Orchestrator dimensiona e registra o motivo; cada trilha cria só as notas e conecta só os agentes de que precisa):
- **Express** (ajuste pontual, ≲ 2h): Forja (`verify fast`) → Vigia só prepara o teste manual → você testa → release. Sem PRD, TECHSPEC, DESIGN nem relatório de QA.
- **Médio** (escopo claro, sem impacto de arquitetura): Lumen (PRD + notas técnicas, numa rodada) → aprovação do PRD → (Prisma se houver UI) → Forja → Vigia → aprovação do QA → release. Sem Girder/Opus.
- **Full** (feature ampla, arquitetura/contrato): PRD → TECHSPEC → DESIGN → código → QA → release.

**Velocidade e tokens** (detalhes em `docs/velocidade-e-tokens.md`): testes escopados ao diff com `verify.sh` e reaproveitamento por commit, `release.sh` para a parte mecânica da PR, protocolo dividido em core + apêndices lidos sob demanda, notas por trilha, reinício de sessão condicional e métricas por etapa (`/factory-metrics`).

No release, o Release Manager **sempre** entrega a PR de código, a PR no repositório de docs e um **comentário curto para o PO** no ClickUp. Ele nunca altera o status da task.

## QA Flow (tasks já em homologação)

Quando a task já está desenvolvida e só falta validar, use o fluxo enxuto: **`/qa-setup`** uma vez por projeto (pergunta URL e credenciais e monta Orchestrator + Vigia · QA + FACTORY READER + portal) e **`/qa-flow <ids>`** no dia a dia.

```
 ClickUp ──/qa-flow──▶ Regente · QA ──▶ Vigia · QA ──▶ Portal do sistema
                          │               plano → testa em silêncio → roteiro manual → relatório
                          ▼                          ▼
            feedback final (1 por task)     notas ao vivo no FACTORY READER (fichário QA-<id>)
```

O agente de QA testa em silêncio; o plano e o status de cada caso ficam visíveis no leitor, e você recebe o roteiro manual para testar. Se houver problema, vem o texto de redev pronto para colar na task. Detalhes em [QA Flow](docs/qa-flow.md).

## Documentação

- [Como funciona](docs/como-funciona.md)
- [QA Flow: QA de tasks em homologação](docs/qa-flow.md)
- [Fluxo de uma task, ponta a ponta](docs/fluxo-de-uma-task.md)
- [Configuração do Maestri (presets, contas, permissões)](docs/configuracao-maestri.md)
- [Lições aprendidas](docs/licoes-aprendidas.md)

## Licenças de terceiros

`template/reader/vendor/marked.min.js` é o [marked](https://github.com/markedjs/marked) (MIT).
