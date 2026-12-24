# Pré-registro H3 (rascunho para o OSF)

Status: RASCUNHO. Nada abaixo vale até ser colado no OSF e receber timestamp, antes de qualquer execução.
Os campos `[FIXAR]` precisam de valor antes do registro: o OSF não aceita pendência.

## Hipótese

Uma frota de agentes LLM com verificação por simulador produz circuitos para 30 tarefas-padrão com contagem de
portas de 2 qubits **estritamente menor** que a do melhor de 10 seeds do transpilador Qiskit
(`optimization_level=3`) em pelo menos 20% das tarefas (>= 6 de 30), com corretude >= 95% (>= 29 de 30).

Regras que impedem empate trivial: o agente não pode chamar `transpile` com `optimization_level >= 1`, nem pass de
otimização do Qiskit, como ferramenta. Só `to_basis` (nível 0) é permitido para normalizar a base de portas.

## Critério de decisão (único, numérico)

- **H3 confirmada:** k >= 6 tarefas em que o agente é estritamente melhor, **e** corretude >= 29/30.
- **H3 refutada:** k < 6, **ou** corretude < 29/30. Resultado nulo também é publicado.
- Corretude = fração das 30 tarefas em que o circuito **final submetido** é equivalente ao original. "Não submeteu"
  e "estourou o orçamento" contam como incorreto. A checagem final roda num verificador fora do loop do agente.
- Intervalo de Wilson 95% de k/30 e da corretude é reportado como descritivo; não muda a decisão.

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
- Baseline = menor contagem entre as seeds 0 a 9 do transpilador (`BASELINE_SEEDS`). A `SEED_TRANSPILER` (19122026) só é o padrão de `baseline_transpile` e não entra na métrica.
- Regra de contagem: o circuito do agente é normalizado na base (`to_basis`, nível 0) e conta portas de exatamente 2 qubits. A tarefa só conta como superada se for equivalente (unitária até fase global, atol 1e-8) **e** tiver contagem estritamente menor que o baseline. Circuito não equivalente, malformado ou erro do agente conta como falha (resultado `incorrect` ou `no_attempt`, ambos no denominador e fora do numerador de superadas e de corretas). `unverified` (circuito acima de 12 qubits; não ocorre nas 30 tarefas) fica fora do denominador da corretude e é reportado à parte. O loop roda o orçamento inteiro; vale a melhor tentativa equivalente, e a métrica secundária "tentativas" é `first_best_attempt` (a 1ª que atinge o melhor valor).
- Seleção das 30 tarefas: MQT Bench 2.4.0, nível ALG, sem medição final; pool = todo par (família, n) com 3 ≤ n ≤ 8 que gera circuito unitário com ≥ 1 porta de 2 qubits (157 pares). Sorteio com `random.Random(20261222).shuffle` sobre o pool ordenado, no máximo 3 tarefas por família. Lista em `docs/TASKS.json` (um teste a compara com o sorteio). Ângulos aleatórios do MQT Bench são reproduzíveis (conferido entre processos).
- Baselines medidos (antes de qualquer execução do agente): `docs/BASELINE.json`. As 30 tarefas passam na verificação de equivalência do próprio baseline. O baseline fica em ≤ 2 portas em `bv_4` e `ghz_3`: nesses dois, superar exige 0 ou 1 porta; seguem na lista porque o sorteio já estava fixado.

## Ainda a fixar antes de rodar o agente (decisão do dono do estudo)

- [FIXAR, achado do revisor, bloqueia o OSF] **Permutação de saída.** No nível 3 o transpilador elide SWAPs finais em uma permutação registrada no layout, e `equivalent` a aceita; o circuito do agente é contado no nível 0, sem layout, e paga os 3 `cx` do SWAP. A diferença bate com os SWAPs finais em `qft_3` (9 para 6), `qft_5` (26 para 20) e `qft_8` (68 para 56), e tende a aparecer em QPE. Isso desfavorece a H3 e contradiz "mesma base e conectividade". Opções: (a) medir o baseline sem elisão de permutação e regerar `BASELINE.json`; (b) deixar o agente declarar a permutação de saída; (c) manter a assimetria, declarada como regra. Recomendo (a) ou (b), por ser a comparação em igualdade.

- [FIXAR] Modelo e versão do agente, temperatura, semente do agente, orçamento de tentativas por tarefa (o loop aceita `budget`; nenhum valor foi escolhido).
- [FIXAR] Execuções independentes por tarefa e regra de agregação. A assimetria com o baseline de melhor de 10 fica explícita se o agente for "melhor de k": k e a agregação precisam ser declarados antes de rodar.
- [FIXAR] Nível do IC de Wilson (o texto da H3 fala em limite inferior; o nível e a regra de decisão ficam no OSF).

## Limitações

- Os circuitos do MQT Bench são públicos e podem ter sido vistos no treino do modelo (contaminação).
- Conectividade total e base fixa não representam hardware real.

## Fora do escopo

QPU. Só entra medição de hardware que for citada no preprint, e só depois deste registro.
