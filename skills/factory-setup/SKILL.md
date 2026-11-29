---
name: factory-setup
description: Monta a Software Factory multi-agente (Orchestrator + 6 especialistas, protocolo, notas, leitor e limpeza) num workspace do Maestri a partir do template ~/.claude/software-factory-template. Use quando o usuário digitar /factory-setup ou pedir para levar a fábrica de agentes para outro projeto.
user-invocable: true
---

# /factory-setup: montar a Software Factory num projeto novo

Template: `~/.claude/software-factory-template/` (leia o README dele primeiro). Você será o **Orchestrator** e precisa estar num terminal **Maestro** do workspace do projeto (`maestri list` mostra `maestro: true`). Carregue as skills `maestri`, `maestri-manager` e `maestri-workspace`.

## 1. Pré-voo
- `maestri list`, `maestri role list`, `maestri preset list`, `maestri partitura list`. Se já existe uma fábrica no workspace (roles "Factory *" ou nota FACTORY-PROTOCOL), pare e pergunte se é para atualizar.
- Confirme que `claude` funciona. Os demais CLIs (Codex etc.) são opcionais.

## 2. Perguntar ao usuário (uma vez, em bloco; use AskUserQuestion quando houver opções)
1. Nome do projeto e raiz do workspace.
2. Repositórios de código (caminho, papel e branch base) e a convenção de branch.
3. Repositório de documentação (caminho local, slug no GitHub) e pasta do projeto nele (ex.: `Clientes/<Cliente>/<Projeto>`), além da skill/adaptador de docs, se houver.
4. Lista do ClickUp.
5. Ambiente local: como subir e reiniciar a API, o front e o banco; portas; fonte do login local; acesso ao banco sem ler segredos; quirks conhecidos.

   Investigue antes no código (CLAUDE.md, AGENTS.md, docker-compose, package.json, seeds) e só pergunte o que não achar.
6. Plano (Pro/Team), para os modelos por papel. Padrão: Opus só para o Architect.

## 3. Montar
1. Crie `<raiz>/software-factory/`:
   - copie `templates/`, `reader/`, `scripts/` e `FACTORY-BOARD.md`;
   - gere `FACTORY-PROTOCOL.md` a partir do `.template.md`, substituindo todos os `{{...}}` e escrevendo as seções §6 (repositórios) e §6.1 (ambiente) com o que levantou;
   - gere `roles/*.md` (substitua os placeholders) e `factory.conf`.

   Confira com `grep -r '{{' software-factory/` que nada ficou sem substituir.
2. Presets: `maestri preset create "Claude Opus|Claude Sonnet|Claude Haiku" --command "claude --model <m> [--fallback-model sonnet] --add-dir <raiz> --add-dir <pasta do repo de docs>" --quick-start off`, ou `preset set`, se já existirem.
3. Roles: `maestri role create "Factory <Papel>" "$(cat roles/<arquivo>.md)"` para os 7 papéis (escopo do workspace).
4. Você: `maestri arrange "<seu nome>" --name "Regente · Orchestrator" --icon brain --color purple`.
5. Recrute os 6, com nome, preset, role, ícone e cor:
   - Lumen (yellow/lightbulb, Sonnet);
   - Girder (blue/pencil.and.ruler, Opus);
   - Prisma (pink/paintbrush, Sonnet);
   - Forja (green/hammer, Sonnet);
   - Vigia (orange/shield.checkered, Sonnet);
   - Farol (cyan/flag, Haiku).
6. Notas: `FACTORY-PROTOCOL` (charcoal) e, nos fichários "00 · MANAGEMENT" … "06 · RELEASE", o `FACTORY-BOARD` e as notas `TPL-00..07` (cores por área). Os nomes de nota não aceitam "/": use "-".
7. Conexões:
   - em cadeia: Lumen↔Girder↔Prisma↔Forja↔Vigia↔Farol;
   - `FACTORY-PROTOCOL` ligado aos 6;
   - cada fichário de área ligado ao seu agente.

   Use `maestri connect` sem `--note`/`--fichario`.
8. Leitor: `software-factory/reader/start.sh` e `maestri portal create "http://localhost:8765" "FACTORY READER" --size 1440x900`.
9. Valide: um `maestri ask --batch` curto para os 6 (ler o protocolo e o próprio template, responder em 1 linha) e uma ida e volta de agente para agente.
10. Salve a partitura: `maestri partitura create "Software Factory" --commands on --note-text on --chat-history off`.

## 4. Entregar
Responda curto: agentes e modelos, o que foi testado, o que ficou manual e como usar (`/agents-flow <ids>`, `/agents-flow merged <TASK>`).
