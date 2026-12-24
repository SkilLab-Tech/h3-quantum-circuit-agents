# Pré-registro H3 (rascunho para o OSF)

Status: RASCUNHO. Nada abaixo vale até ser colado no OSF e receber timestamp, antes de qualquer execução.

## Hipótese

Uma frota de agentes LLM com verificação por simulador produz circuitos para N tarefas-padrão com contagem de
portas de 2 qubits estritamente menor que a do melhor de 10 seeds do transpilador Qiskit (`optimization_level=3`) em pelo menos 20% das tarefas,
com corretude >= 95% (equivalência verificada por simulação).

Falha se: o limite inferior do IC de Wilson da taxa de tarefas superadas ficar abaixo de 20% (nível do IC: [FIXAR no OSF]), ou a corretude cair abaixo de 95%. Resultado nulo também é publicado.

## Desenho (decidido pelo Ivan em 22/12/2026)

- N = 30 tarefas, 3 a 8 qubits. 20% de 30 = 6 tarefas.
- Corretude: equivalência de unitária até fase global (3 a 8 qubits cabe em simulação densa).
- Baseline: Qiskit com `optimization_level=3`, mesma base de portas e mesma conectividade do agente; melhor contagem de 2 qubits entre as seeds 0 a 9 do transpilador (`BASELINE_SEEDS`).
- Métrica primária: número de portas de 2 qubits. Secundárias: profundidade, tokens gastos, tentativas.

## Escolhas fixadas (código no repo, commit do PR da THE-39035)

- Versões: Qiskit 2.6.3, MQT Bench 2.4.0 (MIT) com mqt-core 4.3.0 (os três conferidos por `check_version`), Python 3.14.4 (o do host de execução; não conferido pelo código). Qualquer mudança de versão exige emenda ao registro (os circuitos do MQT Bench mudam entre versões; `h3agents.suite.check_version` aborta se não bater).
- Base de portas `cx/rz/sx/x` e conectividade total (sem mapa de acoplamento).
- Baseline = menor contagem entre as seeds 0 a 9 do transpilador (`BASELINE_SEEDS`). A `SEED_TRANSPILER` (19122026) só é o padrão de `baseline_transpile` e não entra na métrica.
- Regra de contagem: o circuito do agente é normalizado na base (`to_basis`, nível 0) e conta portas de exatamente 2 qubits. A tarefa só conta como superada se for equivalente (unitária até fase global, atol 1e-8) **e** tiver contagem estritamente menor que o baseline. Circuito não equivalente, malformado ou erro do agente conta como falha (resultado `incorrect` ou `no_attempt`, ambos no denominador e fora do numerador de superadas e de corretas). `unverified` (circuito acima de 12 qubits; não ocorre nas 30 tarefas) fica fora do denominador da corretude e é reportado à parte. O loop roda o orçamento inteiro; vale a melhor tentativa equivalente, e a métrica secundária "tentativas" é `first_best_attempt` (a 1ª que atinge o melhor valor).
- Seleção das 30 tarefas: MQT Bench 2.4.0, nível ALG, sem medição final; pool = todo par (família, n) com 3 ≤ n ≤ 8 que gera circuito unitário com ≥ 1 porta de 2 qubits (157 pares). Sorteio com `random.Random(20261222).shuffle` sobre o pool ordenado, no máximo 3 tarefas por família. Lista em `docs/TASKS.json` (um teste a compara com o sorteio). Ângulos aleatórios do MQT Bench são reproduzíveis (conferido entre processos).
- Baselines medidos (antes de qualquer execução do agente): `docs/BASELINE.json`. As 30 tarefas passam na verificação de equivalência do próprio baseline. O baseline fica em ≤ 2 portas em `bv_4` e `ghz_3`: nesses dois, superar exige 0 ou 1 porta; seguem na lista porque o sorteio já estava fixado.

## Ainda a fixar antes de rodar o agente (decisão do dono do estudo)

- [FIXAR, achado do revisor, bloqueia o OSF] **Permutação de saída.** No nível 3 o transpilador elide SWAPs finais em uma permutação registrada no layout, e `equivalent` a aceita; o circuito do agente é contado no nível 0, sem layout, e paga os 3 `cx` do SWAP. A diferença bate com os SWAPs finais em `qft_3` (9 para 6), `qft_5` (26 para 20) e `qft_8` (68 para 56), e tende a aparecer em QPE. Isso desfavorece a H3 e contradiz "mesma base e conectividade". Opções: (a) medir o baseline sem elisão de permutação e regerar `BASELINE.json`; (b) deixar o agente declarar a permutação de saída; (c) manter a assimetria, declarada como regra. Recomendo (a) ou (b), por ser a comparação em igualdade.

- [FIXAR] Modelo e versão do agente, semente do agente, orçamento de tentativas por tarefa (o loop aceita `budget`; nenhum valor foi escolhido).
- [FIXAR] Nível do IC de Wilson (o texto da H3 fala em limite inferior; o nível e a regra de decisão ficam no OSF).

## Fora do escopo

QPU. Só entra medição de hardware que for citada no preprint, e só depois deste registro.
