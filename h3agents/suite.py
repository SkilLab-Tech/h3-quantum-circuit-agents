"""Suíte H3: carregador do MQT Bench (MIT) e sorteio fixo das N tarefas."""
import random
import warnings
from dataclasses import dataclass
from importlib.metadata import version

from mqt.bench import BenchmarkLevel, get_benchmark
from mqt.bench.benchmarks import get_available_benchmark_names
from qiskit import QuantumCircuit

from h3agents.baseline import to_basis, two_qubit_count

MQT_BENCH_VERSION = "2.4.0"
PINNED = {"mqt.bench": MQT_BENCH_VERSION, "mqt-core": "4.3.0", "qiskit": "2.6.3"}
MIN_QUBITS, MAX_QUBITS_SUITE = 3, 8
N_TASKS = 30
SEED_SELECTION = 20261222
MAX_PER_FAMILY = 3
_CONTROL_FLOW = {"if_else", "while_loop", "for_loop", "switch_case", "reset", "measure"}


@dataclass(frozen=True)
class Task:
    family: str
    n_qubits: int

    @property
    def id(self) -> str:
        return f"{self.family}_{self.n_qubits}"


def check_version() -> None:
    """Os circuitos mudam entre versões do MQT Bench: a suíte só vale na versão registrada."""
    for pkg, want in PINNED.items():
        found = version(pkg)
        if found != want:
            raise RuntimeError(f"{pkg} {found} != {want} (versão do pré-registro)")


def load_circuit(task: Task) -> QuantumCircuit:
    """Circuito algorítmico (nível ALG) sem medições finais, só unitário.

    Levanta ValueError se a tarefa não gera circuito unitário de `n_qubits` qubits.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        qc = get_benchmark(task.family, BenchmarkLevel.ALG, task.n_qubits)
    qc = qc.remove_final_measurements(inplace=False)
    if qc.num_qubits != task.n_qubits:
        raise ValueError(f"{task.id}: largura {qc.num_qubits}")
    if qc.num_clbits or qc.num_parameters:
        raise ValueError(f"{task.id}: bits clássicos ou parâmetros livres")
    if any(i.operation.name in _CONTROL_FLOW for i in qc.data):
        raise ValueError(f"{task.id}: não unitário")
    return qc


def candidate_pool() -> list[Task]:
    """Todos os pares (família, n) de 3 a 8 qubits que viram circuito unitário com ao menos 1 porta de 2 qubits
    na base fixa. Ordem lexicográfica, para o sorteio não depender da ordem do MQT Bench."""
    check_version()
    pool = []
    for family in sorted(get_available_benchmark_names()):
        for n in range(MIN_QUBITS, MAX_QUBITS_SUITE + 1):
            task = Task(family, n)
            try:
                qc = load_circuit(task)
            except Exception:  # qualquer falha do gerador exclui o par do pool
                continue
            if two_qubit_count(to_basis(qc)) > 0:
                pool.append(task)
    return pool


def select_tasks(pool: list[Task], n: int = N_TASKS, seed: int = SEED_SELECTION) -> list[Task]:
    """Sorteio por semente, no máximo MAX_PER_FAMILY por família (evita suíte dominada por uma família).

    Embaralha o pool e vai pegando em ordem; devolve ordenado por id para a lista ser estável.
    """
    shuffled = list(pool)
    random.Random(seed).shuffle(shuffled)
    per_family: dict[str, int] = {}
    picked: list[Task] = []
    for task in shuffled:
        if per_family.get(task.family, 0) >= MAX_PER_FAMILY:
            continue
        per_family[task.family] = per_family.get(task.family, 0) + 1
        picked.append(task)
        if len(picked) == n:
            return sorted(picked, key=lambda t: t.id)
    raise ValueError(f"pool insuficiente: {len(picked)} de {n}")


if __name__ == "__main__":
    import json
    import sys

    pool = candidate_pool()
    out = {
        "mqt_bench": MQT_BENCH_VERSION,
        "seed": SEED_SELECTION,
        "max_per_family": MAX_PER_FAMILY,
        "pool_size": len(pool),
        "tasks": [t.id for t in select_tasks(pool)],
    }
    json.dump(out, sys.stdout, indent=2)
    sys.stdout.write("\n")
