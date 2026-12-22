# h3-quantum-circuit-agents

Pesquisa aberta da The Labs Group (Programa Quântico, aposta 3).

## Hipótese H3 (rascunho; será pré-registrada no OSF antes de qualquer rodada)

Uma frota de agentes LLM, com verificação por simulador, gera circuitos para N tarefas-padrão com
contagem de portas de 2 qubits **menor** que a do transpilador Qiskit (`optimization_level=3`) em pelo
menos 20% dos casos, com corretude ≥ 95% (equivalência verificada por simulação). "Menor" é estrito, contra o melhor das 10 seeds do baseline. A H3 falha se superar em menos de 20%
dos casos (limite inferior do IC de Wilson, a fixar no OSF) ou se a corretude cair abaixo de 95%. Resultado nulo também é publicado.

O texto final (N, tamanhos de qubits, melhor de 10 seeds, IC de Wilson) fica no registro OSF; este
README não o substitui.

## Estado

Andaime. Já existe: baseline (`h3agents/baseline.py`) e verificador (`h3agents/verify.py`).
O baseline aceita seed; o "melhor de 10 seeds" é `best_of_seeds`. Faltam: carga da suíte (MQT Bench, MIT), loop gerar → transpilar → medir → verificar, resultados.
Simulador por padrão; QPU só para medições que entrem no preprint.

## Uso

```bash
pip install -e ".[dev]" && pytest
```

## Licença

Apache-2.0.
