---
name: factory-setup
description: Monta a Software Factory multi-agente (Orchestrator + 6 especialistas, protocolo, notas, leitor e limpeza) num workspace do Maestri a partir do template ~/.claude/software-factory-template. Use quando o usuário digitar /factory-setup ou pedir para levar a fábrica de agentes para outro projeto.
user-invocable: true
---

# /factory-setup: montar a Software Factory num projeto novo

Template: `~/.claude/software-factory-template/` (leia o README dele primeiro). Você será o **Orchestrator** e precisa estar num terminal **Maestro** do workspace do projeto (`maestri list` mostra `maestro: true`). Carregue as skills `maestri`, `maestri-manager` e `maestri-workspace`.

## 1. Pré-voo
- `maestri list`, `maestri role list`, `maestri preset list`, `maestri partitura list`. Se já existe uma fábrica no workspace (roles "Factory *" ou nota FACTORY-PROTOCOL), pare e pergunte se é para atualizar. **Atualizar** = ir para a seção 5 (não recrie agentes, presets nem conexões).
- Confirme que `claude` funciona. Os demais CLIs (Codex etc.) são opcionais.

## 2. Perguntar ao usuário (uma vez, em bloco; use AskUserQuestion quando houver opções)
1. Nome do projeto e raiz do workspace.
2. Repositórios de código (caminho, papel e branch base) e a convenção de branch.
3. Repositório de documentação (caminho local, slug no GitHub) e pasta do projeto nele (ex.: `Clientes/<Cliente>/<Projeto>`), além da skill/adaptador de docs, se houver.
4. Lista do ClickUp.
5. Ambiente local: como subir e reiniciar a API, o front e o banco; portas; fonte do login local; acesso ao banco sem ler segredos; quirks conhecidos.

   Investigue antes no código (CLAUDE.md, AGENTS.md, docker-compose, package.json, seeds) e só pergunte o que não achar. **Faça `git fetch` e investigue em `origin/<branch base>` (`git show`/`git grep`), nunca só no checkout local:** ele pode estar em outra branch (ex.: `main`) e não ter módulos, testes e scripts que existem na base (aconteceu: protocolo dizia "sem testes" e "sem auditoria" e estava errado).
6. Plano (Pro/Team), para os modelos por papel. Padrão: Opus só para o Architect.

## 3. Montar
1. Crie `<raiz>/software-factory/`:
   - copie `templates/`, `reader/`, `scripts/`, `verify/` e `FACTORY-BOARD.md`;
   - gere `FACTORY-PROTOCOL.md` (**core**, curto) a partir do `.template.md` e os apêndices `protocol/ambiente.md`, `protocol/release.md` e `protocol/esteira.md` a partir de `protocol/*.template.md`, substituindo todos os `{{...}}`. Repositórios e ambiente local (o que você levantou) vão em `protocol/ambiente.md`;
   - gere `roles/*.md` (substitua os placeholders) e `factory.conf`.

   Confira com `grep -r '{{' software-factory/` que nada ficou sem substituir.
2. Presets: `maestri preset create "Claude Opus|Claude Sonnet|Claude Haiku" --command "claude --model <m> [--fallback-model sonnet] --add-dir <raiz>" --quick-start off`, ou `preset set`, se já existirem. **O `--add-dir <repo de docs>` entra SÓ no preset do Farol** (único que escreve lá): em cada reinício, o diretório extra gera um diálogo de confiança que trava o agente. Dê ao Farol um preset próprio (ex.: `Claude Haiku Docs`) e confie o diretório uma vez, abrindo `claude` nele.
3. Roles: `maestri role create "Factory <Papel>" "$(cat roles/<arquivo>.md)"` para os 8 papéis, incluindo o **Factory Consultant** (`consultant.md`, usado pelo Orchestrator para perguntas laterais; sem agente fixo, é recrutado e dispensado sob demanda). Escopo do workspace.
4. Você: `maestri arrange "<seu nome>" --name "Regente · Orchestrator" --icon brain --color purple`.
5. Recrute os 6, com nome, preset, role, ícone e cor:
   - Lumen (yellow/lightbulb, Sonnet);
   - Girder (blue/pencil.and.ruler, Opus);
   - Prisma (pink/paintbrush, Sonnet);
   - Forja (green/hammer, Sonnet);
   - Vigia (orange/shield.checkered, Sonnet);
   - Farol (cyan/flag, Haiku).
6. Notas: `FACTORY-PROTOCOL` (charcoal, só o core; os apêndices ficam em arquivo e os agentes leem sob demanda) e `FACTORY-BOARD` (soltas, sem fichário). NÃO crie os fichários por área nem as notas `TPL-*`: os templates ficam só em `software-factory/templates/*.md` e o Orchestrator os copia ao abrir cada tarefa. Os nomes de nota não aceitam "/": use "-".
7. Conexões:
   - em cadeia: Lumen↔Girder↔Prisma↔Forja↔Vigia↔Farol;
   - `FACTORY-PROTOCOL` ligado aos 6 (não há fichários de área).

   Use `maestri connect` sem `--note`/`--fichario`.
8. Leitor: `software-factory/reader/start.sh` e `maestri portal create "http://localhost:8765" "FACTORY READER" --size 1440x900`.
9. Valide: um `maestri ask --batch` curto para os 6 (ler o protocolo e o próprio template, responder em 1 linha) e uma ida e volta de agente para agente.
10. **Canvas organizado:** o CLI não posiciona nós, então o layout vem de uma partitura. Se existir a partitura global `Software Factory` (layout em zonas: agentes | referências: doc e protótipos | gestão: Regente, FACTORY READER, FACTORY-BOARD, FACTORY-PROTOCOL), use `maestri partitura insert "Software Factory"` **no lugar** dos passos de recrutamento manual 4 a 8 e só ajuste nomes de projeto, roles e portais. Se não existir, monte a fábrica, peça ao usuário para arrastar os nós para as 3 zonas e salve: `maestri partitura create "Software Factory" --scope global --commands on --note-text on --chat-history off`.
11. Copie para `software-factory/scripts/`: `board.py`, `new-task.py`, `shot.sh`, `cleanup-task.sh`, `verify.sh`, `release.sh`, `metrics.py` (já no template; `chmod +x`) e confira `factory.conf` (`BASE_BRANCH`, `AGENTS`).
12. **Verificação rápida por repositório:** rode `software-factory/scripts/verify.sh <repo> --mode fast --dry-run` em cada repositório de código. Se não detectar lint/typecheck/testes relacionados, crie `software-factory/verify/<nome-do-repo>.conf` (modelo em `verify/exemplo.conf.example`) com os comandos que funcionam em `origin/<base>`.

## 5. Atualizar uma fábrica existente (versão com trilhas, `verify` e protocolo dividido)
Só com todos os agentes **livres** no FACTORY-BOARD (`maestri role write` reinicia os agentes).
1. Faça backup de `software-factory/` (cópia fora do workspace) e leia o `factory.conf`, o `FACTORY-PROTOCOL.md` atual e as seções §6/§6.1 dele, que têm repositórios e ambiente já preenchidos.
2. Copie `scripts/` (todos), `templates/`, `verify/` e `protocol/` do template; gere `protocol/ambiente.md` reaproveitando o texto de §6/§6.1 do protocolo antigo, e `protocol/release.md` e `protocol/esteira.md` com os `{{...}}` do `factory.conf`.
3. Regrave `FACTORY-PROTOCOL.md` com o core novo e atualize a nota `FACTORY-PROTOCOL` (`maestri note write`).
4. Regrave os roles (`maestri role write "Factory <Papel>" ...`) com os `roles/*.md` novos, um por vez.
5. Crie `verify/<repo>.conf` se o `--dry-run` do `verify.sh` não detectar o stack. Teste: `new-task.py TASK-TESTE --track express --dry-run` e `board.py status`.

## 4. Entregar
Responda curto: agentes e modelos, o que foi testado, o que ficou manual e como usar (`/agents-flow <ids>`, `/agents-flow merged <TASK>`, `/factory-metrics`).
