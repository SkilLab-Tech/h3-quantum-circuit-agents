# Pré-registro H3 (rascunho para o OSF)

Status: RASCUNHO. Nada abaixo vale até ser colado no OSF e receber timestamp, antes de qualquer execução.
Os campos `[FIXAR]` precisam de valor antes do registro: o OSF não aceita pendência.

## Hipótese

Uma frota de agentes LLM com verificação por simulador produz circuitos para 30 tarefas-padrão com contagem de
portas de 2 qubits **estritamente menor** que a do melhor de 10 seeds do transpilador Qiskit
(`optimization_level=3`, sem elisão de permutação, ver "Escolhas fixadas nesta revisão") em pelo menos 20% das tarefas (>= 6 de 30), com corretude >= 95% (>= 29 de 30).

Regras que impedem empate trivial: o agente não pode chamar `transpile` com `optimization_level >= 1`, nem pass de
otimização do Qiskit, como ferramenta. Só `to_basis` (nível 0) é permitido para normalizar a base de portas.

## Critério de decisão (único, numérico)

- **H3 confirmada:** k >= 6 tarefas em que o agente é estritamente melhor, **e** corretude >= 29/30.
- **H3 refutada:** k < 6, **ou** corretude < 29/30. Resultado nulo também é publicado.
- Corretude = fração das 30 tarefas em que o circuito **final submetido** é equivalente ao original. "Não submeteu"
  e "estourou o orçamento" contam como incorreto. A checagem final roda num verificador fora do loop do agente.
- Intervalo de Wilson 95% (z = 1,96) de k/30 e da corretude é reportado como descritivo; não muda a decisão.

## Desenho (N e faixa decididos pelo Ivan em 22/12/2026)

- N = 30 tarefas, 3 a 8 qubits.
- Equivalência: `Operator.from_circuit(a).equiv(Operator.from_circuit(b), atol=1e-8)` (Qiskit 2.6.3, `rtol`
  padrão), até fase global, aplicando layout e permutação final. Código em `h3agents/verify.py`.
- Baseline: melhor contagem de 2 qubits entre as seeds 0 a 9 do transpilador (`BASELINE_SEEDS`, `h3agents/loop.py`), `optimization_level=3`,
  base cx/rz/sx/x, conectividade total. A `SEED_TRANSPILER` (19122026) é só o padrão de `baseline_transpile`.
- Régua de contagem do agente: `two_qubit_count(to_basis(c))`. Porta fora da base ou de 3+ qubits que não
  decomponha: circuito conta como incorreto.
- Entrada idêntica para agente e baseline: o mesmo QASM, **sem medições** (`remove_final_measurements()`).
- Métrica primária: portas de 2 qubits. Profundidade, tokens e tentativas são **exploratórias**, sem teste de
  hipótese.

## Escolhas fixadas (código no repo, commit do PR da THE-39035)

- Versões: Qiskit 2.6.3, MQT Bench 2.4.0 (MIT) com mqt-core 4.3.0 (os três conferidos por `check_version`), Python 3.14.4 (o do host de execução; não conferido pelo código). Qualquer mudança de versão exige emenda ao registro (os circuitos do MQT Bench mudam entre versões; `h3agents.suite.check_version` aborta se não bater).
- Base de portas `cx/rz/sx/x` e conectividade total (sem mapa de acoplamento).
- Baseline = menor contagem entre as seeds 0 a 9 do transpilador (`BASELINE_SEEDS`), sem elisão de permutação. A `SEED_TRANSPILER` (19122026) só é o padrão de `baseline_transpile` e não entra na métrica.
- Regra de contagem: o circuito do agente é normalizado na base (`to_basis`, nível 0) e conta portas de exatamente 2 qubits. A tarefa só conta como superada se for equivalente (unitária até fase global, atol 1e-8) **e** tiver contagem estritamente menor que o baseline. Circuito não equivalente, malformado ou erro do agente conta como falha (resultado `incorrect` ou `no_attempt`, ambos no denominador e fora do numerador de superadas e de corretas). `unverified` (circuito acima de 12 qubits; não ocorre nas 30 tarefas) fica fora do denominador da corretude e é reportado à parte. O loop roda o orçamento inteiro; vale a melhor tentativa equivalente, e a métrica secundária "tentativas" é `first_best_attempt` (a 1ª que atinge o melhor valor).
- Seleção das 30 tarefas: MQT Bench 2.4.0, nível ALG, sem medição final; pool = todo par (família, n) com 3 ≤ n ≤ 8 que gera circuito unitário com ≥ 1 porta de 2 qubits (157 pares). Sorteio com `random.Random(20261222).shuffle` sobre o pool ordenado, no máximo 3 tarefas por família. Lista em `docs/TASKS.json` (um teste a compara com o sorteio). Ângulos aleatórios do MQT Bench são reproduzíveis (conferido entre processos).
- Baselines medidos (antes de qualquer execução do agente): `docs/BASELINE.json`. As 30 tarefas passam na verificação de equivalência do próprio baseline. O baseline fica em ≤ 2 portas em `bv_4` e `ghz_3`: nesses dois, superar exige 0 ou 1 porta; seguem na lista porque o sorteio já estava fixado.

## Escolhas fixadas nesta revisão (THE-39044)

- **Permutação de saída (FIXADO, opção (a)).** O baseline é medido **sem elisão de permutação**: `baseline_transpile` usa `routing_method="none"`, que desliga no nível 3 a `ElidePermutations` e o `Split2QUnitaries(split_swap)` (elisão de SWAPs e permutações em qualquer ponto do circuito, não só os SWAPs finais da QFT), de modo que o circuito do baseline não carrega layout nem permutação final e paga os SWAPs como o agente (`h3agents/baseline.py`). `BASELINE.json` foi regerado. Muda 9 de 30 baselines: `ae_6` 30 para 42, `qft_3` 6 para 9, `qft_5` 20 para 26, `qft_8` 56 para 68, `qpeexact_3` 3 para 4, `qpeexact_4` 7 para 10, `qpeinexact_4` 12 para 15, `qpeinexact_5` 20 para 26 e `randomcircuit_5` 56 para 59. O teste `test_baseline_ruler_equals_agent_ruler_on_qft` prova a igualdade de régua em `qft_3`, `qft_5` e `qft_8`, e `test_committed_baseline_matches_measurement` confere nas 30 tarefas e nas 10 seeds que o baseline não tem layout nem permutação final (equivalência crua, sem layout). Esta correção não é calibração pelo resultado do agente: nenhuma execução do agente existe.
- **Execuções e agregação (FIXADO).** R = 1 execução independente por tarefa (R, para não confundir com o k de tarefas superadas). Vale a melhor tentativa equivalente dentro do orçamento de tentativas (o loop de `h3agents/loop.py` já roda o orçamento inteiro e escolhe o menor valor correto). Não há segunda rodada nem escolha de rodada. A assimetria com o "melhor de 10 seeds" do baseline é declarada: o agente tem `budget` = 10 tentativas com feedback (seção Modelo e orçamento), o baseline tem 10 seeds sem feedback.
- **IC de Wilson (FIXADO).** Nível 95% (z = 1,96, sem correção de continuidade), sobre k/30 e sobre a corretude, descritivo: não entra na regra de decisão.

## Modelo, orçamento e o que falta fixar (decisão do Ivan: custo)

- **Modelo e orçamento (FIXADO em 26/12/2026, decisão do Ivan, cartão `e0677826`).** Agente: Claude Opus 5.5 (`claude-opus-5-5`). Orçamento: 10 tentativas por tarefa. **Só o piloto está autorizado:** 3 tarefas, teto de US$ 17 (`docs/CUSTO.md`). A rodada completa das 30 tarefas (até US$ 170) **não está autorizada**; volta em cartão separado, com o custo real por tarefa medido no piloto. Ordem: fixar amostragem/esforço (PR #6) e congelar o prompt (PR antes da 1ª chamada à API) → piloto → cartão da rodada completa → colar no OSF → rodada completa.
- **Piloto (FIXADO, exploratório).** As 3 tarefas do piloto são as de menor, mediana e maior baseline em `BASELINE.json` (regra fixa; empate pela ordem de `TASKS.json`). O piloto é fora da amostra: seus resultados **não entram** em k nem na corretude; a rodada completa roda as 30 tarefas do zero (R = 1). Do piloto só se usam tokens e custo, para o cartão da rodada completa. Modelo, orçamento, esforço, `thinking`, `max_tokens`, `fallbacks` e prompt não mudam por causa do piloto; qualquer mudança vira emenda declarada no OSF. Limitação declarada: quem fixa a rodada completa terá visto o comportamento do agente em 3 das 30 tarefas. O custo do piloto (até US$ 17) soma ao da rodada completa.
- **Amostragem e esforço (FIXADO, THE-37187).** Segundo a referência da API da Anthropic consultada em 26/12/2026 (skill `claude-api`, cache de 06/10/2026), no `claude-opus-5-5` os parâmetros de amostragem (`temperature`, `top_p`, `top_k`) foram removidos e enviá-los devolve 400; a mesma referência não documenta parâmetro `seed` na Messages API (ausência na referência, não prova de inexistência). Logo **não há temperatura nem semente a fixar**: o agente roda com a amostragem padrão do modelo e a rodada não é reproduzível bit a bit; quem reexecutar obterá circuitos diferentes, e R = 1 não mede essa incerteza (limitação declarada). Fixa-se: `thinking: {"type": "adaptive", "display": "summarized"}` (sempre ligado no modelo), `output_config.effort = "medium"` (o padrão do modelo, para não ajustar o parâmetro por resultado) e `max_tokens` = 64000 por chamada, em streaming. **Sem `fallbacks`:** o agente é só o Opus 5.5; recusa do modelo (`stop_reason: "refusal"`) conta como tentativa `no_attempt`. **Registro (compromisso, ainda não implementado):** o loop salvará em `results/` o texto, as chamadas de ferramenta e o resumo de thinking de cada tentativa, mais o veredito do verificador; o raw chain of thought nunca é exposto pela API. **Parada por gasto:** o loop soma o custo de `usage` a cada chamada e interrompe o piloto ao atingir US$ 17 acumulados (tarefas e tentativas restantes viram `no_attempt`); sem isso o pior caso (3 tarefas × 10 tentativas × 64k de saída a US$ 20/MTok, cerca de US$ 38) passaria do teto. O `docs/CUSTO.md` não depende do esforço: é o piloto que mede o custo real com `medium`; mudar o esforço vira emenda declarada no OSF.
- **Prompt do agente (FIXADO, THE-39492).** `prompts/agent_v1.txt`, SHA-256 `96bb40e643ae99beb411e9f618bdc8bdba71134af9b49b91347e60b369f595a3` (mediana do piloto = índice n//2 = 15 da lista ordenada, a mediana superior; o mesmo valor está em `h3agents/agent.py`, e `load_prompt` aborta se o arquivo mudar). Vai como `system`; a entrada é o QASM 2 do circuito (`qasm2.dumps`), e o agente responde por uma ferramenta `submit_circuit` (`strict`, `tool_choice` automático com `disable_parallel_tool_use`: o modelo não aceita `tool_choice` forçado). O feedback por tentativa diz só contagem de 2 qubits e equivalência, nunca o baseline. A conversa é por tarefa e só cresce (thinking devolvido intacto). Mudar o prompt vira emenda declarada no OSF.
- **Implementado (THE-39492), SDK `anthropic==2.25.0`:** o loop salva em `results/pilot/` um `*.calls.jsonl` por tarefa (texto, entrada da ferramenta, resumo de thinking, tokens, custo, `stop_reason`) e o `summary.json`; a parada por gasto (`CostMeter`, teto US$ 17) é conferida antes de cada chamada, então o gasto de chamada que cai no meio do stream não entra na soma (limitação declarada); o gasto pode passar do teto em no máximo uma chamada (até ~US$ 1,3 de saída).

## Limitações

- Os circuitos do MQT Bench são públicos e podem ter sido vistos no treino do modelo (contaminação).
- Conectividade total e base fixa não representam hardware real.

## Fora do escopo

QPU. Só entra medição de hardware que for citada no preprint, e só depois deste registro.
