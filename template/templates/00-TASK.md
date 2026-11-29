# TASK-XXX — <título curto>

```yaml
task_id: TASK-XXX
title: ""
source: ""            # link ClickUp/issue ou "pedido direto"
repos: []             # ex.: [meu-projeto-api, meu-projeto-front]
base_branch: develop
work_branch: ""       # definido pelo Software Engineer
status: CREATED

stages:
  prd: pending
  techspec: pending
  design: pending
  implementation: pending
  qa: pending
  release: pending

approval:
  prd: required
  techspec: automatic
  design: automatic
  implementation: automatic
  qa: required
  release: required

approvals_log: []     # - {stage: prd, by: humano, at: AAAA-MM-DD HH:MM, note: ""}

retry:
  qa_max_attempts: 3
  current_attempt: 0

owners:
  orchestrator: "Regente · Orchestrator"
  prd: "Lumen · Product Analyst"
  techspec: "Girder · Software Architect"
  design: "Prisma · UI-UX Designer"
  implementation: "Forja · Software Engineer"
  qa: "Vigia · QA Engineer"
  release: "Farol · Release Manager"
```

## Solicitação original
<texto literal do pedido>

## Próxima ação
- Responsável:
- O que falta:

## Bloqueios
- (nenhum)

## Decisões
| Data | Decisão | Quem | Motivo |
|---|---|---|---|

## Log de eventos
| Data/hora | Evento | Agente |
|---|---|---|
