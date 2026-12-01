---
name: qa-setup
description: Monta um workspace enxuto só para QA (Orchestrator + Vigia · QA + FACTORY READER + portal do sistema), perguntando URL e credenciais no início. Use quando o usuário digitar /qa-setup ou pedir para preparar o ambiente do /qa-flow num projeto novo.
user-invocable: true
---

# /qa-setup: workspace de QA

Prepara o que o `/qa-flow` precisa: **você (Orchestrator)**, **1 agente de QA**, o **FACTORY READER** (onde o usuário acompanha o plano e o roteiro manual) e **1 portal** apontando para o sistema. Nada de PRD, arquitetura, design, dev ou release. Rode num terminal **Maestro** de um workspace do projeto; carregue as skills `maestri`, `maestri-manager` e `maestri-portal`.

Template: `~/.claude/software-factory-template/` (`roles/qa-flow-tester.md`, `reader/`, `qa/`). Se não existir, peça para rodar `install.sh` do repositório maestri-software-factory e pare.

## 1. Pré-voo
- `maestri list`: confirme `maestro: true`. Se já houver agente "Vigia · QA" e portal do sistema, é atualização: pergunte o que mudar e pule o que existe.
- Se o workspace já tem a Software Factory completa (6 especialistas), avise que o `/qa-flow` também funciona ali apontando `QA_AGENT` do `qa.conf` para o Vigia existente, e pergunte se é isso que o usuário quer.
- `claude` precisa funcionar.

## 2. Perguntar (uma vez, em bloco; AskUserQuestion quando houver opções)
1. **Nome do projeto** (padrão: basename do diretório do workspace).
2. **URL do sistema** a testar.
3. **Tipo de ambiente:** `homolog` ou `producao-autorizada`. Se a URL não tiver cara de homologação (`homolog`, `hml`, `staging`, `dev`, `localhost`), **pergunte explicitamente** se o usuário autoriza testar ali e registre a resposta. Sem autorização, pare.
4. **Login e senha** de um usuário de teste com acesso às telas que serão testadas, **ou** "vou logar manualmente no portal". Diga onde ficam guardadas (item 3.1) e que nunca vão para nota, chat ou relatório.
5. (Opcional) Lista do ClickUp, para o `/qa-flow` buscar tasks por nome.

## 3. Montar
1. Pasta `~/.qa-flow/<projeto>/` e `qa.conf` a partir de `qa/qa.conf.example`, **`chmod 600`**. Nunca ponha credenciais em repositório, nota, partitura ou na saída do terminal; confirme ao usuário só "salvo" (sem repetir a senha).
2. Role: `maestri role create "QA Flow Tester" "$(cat ~/.claude/software-factory-template/roles/qa-flow-tester.md)"` (ou `role set`, se existir).
3. Você: `maestri arrange "<seu nome>" --name "Regente · QA" --icon brain --color purple`.
4. Agente: `maestri recruit "Vigia · QA" --preset "Claude Sonnet" --role "QA Flow Tester" --icon shield.checkered --color orange`.
5. Leitor: copie `reader/` para `~/.qa-flow/<projeto>/reader/` e rode `start.sh` (o leitor mostra as notas visíveis ao terminal que o iniciou: este). Crie o portal: `maestri portal create "http://localhost:8765" "FACTORY READER" --size 1440x900`.
6. Portal do sistema: `maestri portal create "<URL>" "Portal <Projeto>" --size 1480x860` e ligue ao agente: `maestri connect "Vigia · QA" "Portal <Projeto>"` (agente primeiro e **sem** `--portal`: na ordem portal→agente o Maestri não acha o nome com "·"). Confira com `maestri list` que o portal aparece aninhado sob o Vigia.
7. Login: se houver credenciais, peça ao Vigia (ask, em segundo plano) para entrar no portal lendo só o `qa.conf`; se for manual, peça ao usuário para logar e avisar.
8. Valide com um único `ask` curto ao Vigia (abrir o portal, `snapshot`, responder numa linha o título da página e se está logado, sem expor credenciais) e confirme que o leitor responde (`curl localhost:8765/api/tree`).

## 4. Entregar (3 linhas)
O que foi criado, o que ficou manual (ex.: login), e o comando: `/qa-flow <id>[, <id>]`.
