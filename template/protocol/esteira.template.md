# Apêndice: esteira, sessões e encerramento
> Lido pelo Orchestrator. Referenciado pelo FACTORY-PROTOCOL (core).

## Várias tarefas (modo esteira)
Várias tarefas correm ao mesmo tempo **em etapas diferentes** (ex.: Lumen no PRD da TASK-002 enquanto Forja implementa a TASK-001).

1. **Um agente, uma tarefa por vez.** Só despache para agente livre; ocupado = fila no FACTORY-BOARD.
2. **Sessão: reinício condicional** (reiniciar zera o cache de prompt e custa releitura; não reinicie à toa):
   - **reinicie** (`maestri recruit --preset "<preset>" --replace "<agente>"`; espere uns segundos e confira com `maestri check`) quando a tarefa anterior do agente foi **Médio/Full**, quando a nova é Médio/Full, ou quando a sessão já foi reutilizada **1 vez**;
   - **reaproveite** a sessão quando a anterior e a nova são **Express** e ainda não houve reutilização. Registre no board: `board.py queue <agente> --busy "TASK-NNN (etapa, Express, sessão 2)"`. O número é a contagem de tarefas na sessão;
   - correção de QA da mesma tarefa: nunca reinicia.
   Presets: Girder = `Claude Opus`; Lumen/Prisma/Forja/Vigia = `Claude Sonnet`; Farol = `Claude Haiku`. Nunca simule `/clear` ou `/new` com `--raw`.
3. **Todo pedido cita o TASK-XXX** e pede resposta curta.
4. **Ambiente local é exclusivo (lock `local-env`).** API, banco, containers e portas atendem uma branch por vez. Só uma tarefa tem o lock durante implementação com ambiente e validação do Vigia. Quem não tem o lock trabalha só em código e testes que não dependem do ambiente. Ao trocar de dono: trocar a branch e reiniciar o container da API. Testes escopados (`verify fast`) que não precisam de ambiente rodam sem o lock.
5. **Worktree por tarefa** (`<repo>--feat-TASK-XXX-<slug>`). Nunca troque de branch na worktree de outra tarefa.
6. **Sobreposição de arquivos:** se duas tarefas ativas tocam os mesmos arquivos, avise o humano e sugira serializar.
7. **Correção tem prioridade** sobre tarefas novas no mesmo agente.

## Métricas
A cada despacho e a cada retorno: `metrics.py log TASK-NNN --stage <prd|techspec|design|impl|qa|release|human> --event start|end --track <trilha> --agent <nome>`. Espera de aprovação/teste humano usa `--stage human`. Resumo: `metrics.py report [--last 10]` (skill `/factory-metrics`).

## Encerramento pós-merge (limpeza do Maestri)
Quando o humano confirmar o merge (ou `/agents-flow merged <TASK|id>`):
1. Confira no GitHub que as PRs estão MERGED; registre no 00-TASK e mova no FACTORY-BOARD (`board.py done`).
2. `software-factory/scripts/cleanup-task.sh TASK-NNN <clickup-id>`: fecha portais, apaga o fichário e as notas, derruba servidores locais, apaga `evidence/TASK-NNN` (inclui os logs do verify) e `prototypes/TASK-NNN`, remove worktrees e branches mergeadas.
3. Não altera status no ClickUp.

**Nomes de portal:** todo portal de tarefa leva `TASK-NNN` (ex.: `QA Portal · TASK-005`); sem o ID não é limpo automaticamente.

## Manutenção
- `maestri role write/edit` **reinicia** os agentes que usam o role: só altere o role de um agente **livre** no board.
- Atualizar uma fábrica já montada para esta versão: rode `/factory-setup` e escolha "atualizar" (regrava `FACTORY-PROTOCOL`, `protocol/`, roles e scripts).
