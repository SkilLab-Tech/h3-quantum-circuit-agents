# h3-quantum-circuit-agents

Pesquisa aberta da The Labs Group (Programa Quântico, aposta 3).

## Hipótese H3 (rascunho; será pré-registrada no OSF antes de qualquer rodada)

Uma frota de agentes LLM, com verificação por simulador, gera circuitos para N tarefas-padrão com
contagem de portas de 2 qubits **menor** que a do transpilador Qiskit (`optimization_level=3`, sem elisão de permutação) em pelo
menos 20% dos casos, com corretude ≥ 95% (equivalência verificada por simulação). "Menor" é estrito, contra o melhor das 10 seeds do baseline. A H3 falha se superar em menos de 20%
dos casos (k < 6 de 30; o IC de Wilson 95% é descritivo e não entra na decisão) ou se a corretude cair abaixo de 95%. Resultado nulo também é publicado.

O texto final (N, tamanhos de qubits, melhor de 10 seeds, IC de Wilson) fica no registro OSF; este
README não o substitui.

## Estado

Pronto: baseline (`h3agents/baseline.py`), verificador (`h3agents/verify.py`), suíte de 30 tarefas do MQT Bench 2.4.0
(`h3agents/suite.py`, lista em `docs/TASKS.json`, baselines em `docs/BASELINE.json`) e o loop gerar → transpilar → medir → verificar
(`h3agents/loop.py`). Agente LLM: `h3agents/agent.py` (prompt congelado em `prompts/`, hash no PREREG) e piloto `python -m h3agents.pilot` (exige `ANTHROPIC_API_KEY`). Falta: o registro no OSF e os resultados.
Escolhas já fixadas e as ainda abertas: `docs/PREREG.md`.
Simulador por padrão; QPU só para medições que entrem no preprint.

## Uso

```bash
pip install -e ".[dev]" && pytest
python -m h3agents.suite   # recalcula a lista das 30 tarefas (deve bater com docs/TASKS.json)
```

```python
from h3agents.suite import Task, load_circuit
from h3agents.loop import run_task

ref = load_circuit(Task("qft", 5))
result = run_task("qft_5", ref, my_agent, budget=3)  # my_agent(ref, feedback) -> QuantumCircuit
print(result.outcome, result.best_2q, result.baseline_2q)  # better | equal | worse | incorrect | unverified | no_attempt
```

## Licença

Apache-2.0.
