# Pré-registro H3 (rascunho para o OSF)

Status: RASCUNHO. Nada abaixo vale até ser colado no OSF e receber timestamp, antes de qualquer execução.

## Hipótese

Uma frota de agentes LLM com verificação por simulador produz circuitos para N tarefas-padrão com contagem de
portas de 2 qubits menor ou igual à do transpilador Qiskit (`optimization_level=3`) em pelo menos 20% das tarefas,
com corretude >= 95% (equivalência verificada por simulação).

Falha se: nenhuma tarefa for superada, ou a corretude cair abaixo de 95%. Resultado nulo também é publicado.

## Desenho (decidido pelo Ivan em 22/12/2026)

- N = 30 tarefas, 3 a 8 qubits. 20% de 30 = 6 tarefas.
- Corretude: equivalência de unitária até fase global (3 a 8 qubits cabe em simulação densa).
- Baseline: Qiskit com `optimization_level=3`, mesma base de portas e mesma conectividade do agente.
- Métrica primária: número de portas de 2 qubits. Secundárias: profundidade, tokens gastos, tentativas.

## Escolhas a fixar antes de rodar

- Versão do Qiskit: 2.6.3 (escolha do CAIO, a confirmar).
- Base de portas cx/rz/sx/x e conectividade total (escolha do CAIO, a confirmar).
- Semente do transpilador e do agente, modelo e versão do agente, orçamento de tentativas por tarefa.
- Regra de contagem: tarefa só conta como "igual ou melhor" se for equivalente; circuito incorreto conta como falha.
- Seleção das 30 tarefas: [CONFIRMAR: benchmark, nome exato, licença e critério de sorteio]. A seleção
  deve ser fixada por semente e listada no registro antes da 1ª execução do agente.

## Fora do escopo

QPU. Só entra medição de hardware que for citada no preprint, e só depois deste registro.
