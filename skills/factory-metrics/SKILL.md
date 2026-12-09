---
name: factory-metrics
description: Mostra onde o tempo da Software Factory está indo (por tarefa, por etapa e por trilha, separando tempo de IA e espera humana) a partir do metrics.tsv. Use quando o usuário digitar /factory-metrics, perguntar "por que demorou", "onde está o gargalo" ou pedir o desempenho da fábrica.
user-invocable: true
---

# /factory-metrics: onde o tempo está indo

1. Rode no workspace da fábrica: `software-factory/scripts/metrics.py report --last 10` (ou `--task TASK-NNN` se o usuário citou uma).
   - Sem dados ainda: explique que o Orchestrator registra com `metrics.py log TASK-NNN --stage <etapa> --event start|end --track <trilha>` a cada despacho/retorno, e que as tarefas futuras já entram. Não invente números.
2. Responda em até 8 linhas, em português:
   - tempo de IA × espera humana por tarefa (a espera humana não é gargalo da fábrica);
   - as 2 etapas que mais consomem tempo de IA e o % de cada uma;
   - média por trilha (Express deveria ser bem menor que Médio e Full; se não for, a dimensão está errada ou o Express está virando Médio);
   - **uma** recomendação concreta (ex.: "impl domina em Express: ver se o `verify fast` está detectando os testes relacionados"; "qa domina: o Vigia não está reaproveitando o `verify`").
3. Se o usuário pedir, abra `software-factory/evidence/metrics.tsv` para ver as linhas cruas.
