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
- Baseline: `best_of_seeds(circuito, SEEDS)` com `optimization_level=3`, base cx/rz/sx/x, conectividade total.
  `SEEDS = [19122026, 1, 2, 3, 4, 5, 6, 7, 8, 9]` (a primeira é `SEED_TRANSPILER` de `h3agents/baseline.py`).
- Régua de contagem do agente: `two_qubit_count(to_basis(c))`. Porta fora da base ou de 3+ qubits que não
  decomponha: circuito conta como incorreto.
- Entrada idêntica para agente e baseline: o mesmo QASM, **sem medições** (`remove_final_measurements()`).
- Métrica primária: portas de 2 qubits. Profundidade, tokens e tentativas são **exploratórias**, sem teste de
  hipótese.

## Escolhas a fixar antes de rodar

- Versão do Qiskit 2.6.3, Python `[FIXAR]`, commit do código `[FIXAR]` (todos citados no registro).
- Agente: modelo e versão `[FIXAR]`, temperatura `[FIXAR]`, seed `[FIXAR]`, orçamento de tentativas por tarefa
  `[FIXAR]`, execuções independentes por tarefa `[FIXAR]` e agregação (a assimetria com o baseline de melhor de 10
  fica explícita se o agente for "melhor de k").
- Seleção das tarefas: MQT Bench `mqt.bench==2.4.0` (MIT; conferido no PyPI em 22/12/2026), nível de abstração
  independente de alvo, estratificado em 5 tarefas por tamanho (3 a 8 qubits), famílias elegíveis `[FIXAR]`,
  seed do sorteio `[FIXAR]`. A lista das 30 tarefas com hash do QASM é publicada antes da 1ª execução.
  Exclusão: circuito sem unitária (medição no meio, reset) e acima de 12 qubits (`TooLargeToVerify`).

## Limitações

- Os circuitos do MQT Bench são públicos e podem ter sido vistos no treino do modelo (contaminação).
- Conectividade total e base fixa não representam hardware real.

## Fora do escopo

QPU. Só entra medição de hardware que for citada no preprint, e só depois deste registro.
