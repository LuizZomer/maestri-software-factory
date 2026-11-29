# Configuração do Maestri

## Presets (criados pelo /factory-setup)
```
Claude Opus   → claude --model opus --fallback-model sonnet --add-dir <workspace> --add-dir <repo-docs>
Claude Sonnet → claude --model sonnet --add-dir <workspace> --add-dir <repo-docs>
Claude Haiku  → claude --model haiku  --add-dir <workspace> --add-dir <repo-docs>
```
O `--add-dir` evita pedidos de permissão quando os agentes leem os repositórios e as evidências. Os agentes rodam em `.maestri/roles/<id>/`, onde o Maestri coloca o prompt do papel como `CLAUDE.md`.

## Modelos por papel
O Opus fica só no Architect: é chamado uma vez por task, e um erro de arquitetura passa para as etapas seguintes. O Sonnet faz o trabalho pesado, e o Haiku o mecânico (release). Em plano Pro, o limite de 5h chega rápido. Nesse caso, troque o Architect para Sonnet com `maestri recruit --preset "Claude Sonnet" --replace "Girder · Software Architect"`.

## Contas
Os agentes usam a conta logada no momento em que o processo **inicia**. Depois de `/login` em outra conta, reinicie-os com `maestri recruit --preset <preset> --replace <agente>`.

## Permissões
- Pedido de leitura fora do diretório: responda **4** ("sim, mas pergunte de novo"). Nunca a 1, que altera a configuração global.
- Screenshots de portal ficam na pasta temporária do sistema: copie para `./shots` no cwd do agente antes de ler.
- O Orchestrator mantém um `Monitor` que avisa quando um agente para num pedido de permissão ou de limite.

## Leitor
`software-factory/reader/start.sh` sobe o FACTORY READER na porta 8765. Se o Maestri reiniciar e trocar o socket, o servidor encontra o socket novo sozinho.
