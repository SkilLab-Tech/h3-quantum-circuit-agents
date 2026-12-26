# H3: custo estimado do agente (para o cartão de dinheiro)

Status: ESTIMATIVA. Preço é de fonte primária; tokens por tentativa são **premissa**, não medida (nenhuma execução do agente existe). Aceito em 26/12/2026 (cartão `e0677826`): Opus 5.5, 10 tentativas, só o piloto; a rodada completa segue sem autorização.

## Preço (fonte primária)

https://platform.claude.com/docs/en/about-claude/pricing, lida em 24/12/2026. USD por milhão de tokens (MTok):

| Modelo | Entrada | Saída | Entrada em lote | Saída em lote |
|---|---|---|---|---|
| Claude Fable 5.1 | 10 | 50 | 5 | 25 |
| Claude Fable 5.2 | 8 | 40 | não conferido | não conferido |
| Claude Opus 5.5 | 4 | 20 | 2 | 10 |
| Claude Sonnet 5.5 | 2 | 10 | 1 | 5 |
| Claude Haiku 5.5 (prompt até 100 mil tokens) | 0,10 | 0,50 | 0,05 | 0,25 |

A página também lista Fable 5.2, Opus 5.6 e Sonnet 5.6 (Opus 5.6 e Sonnet 5.6 com o mesmo preço da 5.5). A versão do agente precisa ser fixada no registro; o preço acima é só dessas quatro linhas. Cache de prompt não entra na conta: a estimativa é conservadora, porque o prefixo (QASM e tentativas anteriores) é cacheável (cache hit a 0,05x da entrada no Opus 5.5 e no Sonnet 5.5).

## Premissas de tokens (inferência, a medir num piloto)

- **Base:** 10 tentativas por tarefa, 30 tarefas, R = 1 (1 execução por tarefa): 300 tentativas. Por tentativa: 6 mil tokens de entrada (QASM de referência + feedback acumulado) e 4 mil de saída (raciocínio + circuito). Premissa otimista: circuitos grandes (o `qwalk_5` tem 342 portas de 2 qubits no QASM) e o histórico reenviado fazem a entrada crescer a cada tentativa.
- **Folga (2x de tentativas, 3,3x de entrada e 2,5x de saída por tentativa; 6,7x e 5x no total):** 20 tentativas por tarefa, 600 tentativas, 20 mil de entrada e 10 mil de saída.

## Custo da execução completa (USD, sem lote)

| Modelo | Base: 1,8 M entrada + 1,2 M saída | Folga: 12 M entrada + 6 M saída |
|---|---|---|
| Haiku 5.5 | 0,78 | 4,20 |
| Sonnet 5.5 | 15,60 | 84,00 |
| Opus 5.5 | 31,20 | 168,00 |
| Fable 5.1 | 78,00 | 420,00 |

Com o Batch API (50% de desconto, mas o loop com feedback é sequencial por tarefa; só caberia em tentativas independentes) o valor cai pela metade. A conversão para BRL fica para o cartão, com a cotação do dia.

## Recomendação (inferência)

Opus 5.5 ou o equivalente 5.6, com orçamento de **10 tentativas por tarefa** e teto de gasto de **US$ 170**. Os US$ 170 cobrem a folga de tokens da tabela acima (tokens por tentativa acima da premissa base), não 20 tentativas por tarefa. Piloto de 3 tarefas antes (1/10 da execução): US$ 3,12 na premissa base e US$ 16,80 na folga; teto do piloto: US$ 17. Sonnet 5.5 é a alternativa barata; o risco é perder tarefas que o modelo maior supera, o que aumentaria a chance de refutar H3 por capacidade do modelo, não da ideia. Fable não é recomendado: o custo é 2,5x o do Opus no 5.1 (2x no 5.2, a US$ 8 e US$ 40) sem evidência de ganho nesta tarefa.
