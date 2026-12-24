import json
from pathlib import Path

import pytest

from h3agents import suite
from h3agents.suite import Task, candidate_pool, load_circuit, select_tasks

TASKS_JSON = Path(__file__).resolve().parent.parent / "docs" / "TASKS.json"


@pytest.fixture(scope="module")
def pool():
    return candidate_pool()


def test_version_pinned():
    suite.check_version()


def test_load_circuit_is_unitary_and_right_width():
    qc = load_circuit(Task("ghz", 4))
    assert qc.num_qubits == 4 and qc.num_clbits == 0
    assert all(i.operation.name != "measure" for i in qc.data)


def test_load_circuit_rejects_invalid_size():
    with pytest.raises(ValueError):
        load_circuit(Task("bell", 3))  # bell exige n par


def test_pool_respects_size_range(pool):
    assert len(pool) > suite.N_TASKS
    assert all(suite.MIN_QUBITS <= t.n_qubits <= suite.MAX_QUBITS_SUITE for t in pool)


def test_selection_is_deterministic_capped_and_sized(pool):
    a = select_tasks(pool)
    assert len(a) == len(set(a)) == suite.N_TASKS
    for fam in {t.family for t in a}:
        assert sum(t.family == fam for t in a) <= suite.MAX_PER_FAMILY
    assert a == select_tasks(pool)


def test_selection_fails_when_pool_too_small():
    with pytest.raises(ValueError):
        select_tasks([Task("ghz", 3), Task("ghz", 4)])


def test_committed_task_list_matches_selection(pool):
    """docs/TASKS.json é a lista que vai ao OSF: se o sorteio mudar, este teste quebra."""
    data = json.loads(TASKS_JSON.read_text())
    assert data["mqt_bench"] == suite.MQT_BENCH_VERSION
    assert data["seed"] == suite.SEED_SELECTION
    assert data["pool_size"] == len(pool)
    assert data["max_per_family"] == suite.MAX_PER_FAMILY
    assert data["tasks"] == [t.id for t in select_tasks(pool)]


def test_committed_baseline_matches_measurement():
    from qiskit.quantum_info import Operator

    from h3agents.baseline import baseline_transpile, to_basis, two_qubit_count
    from h3agents.loop import BASELINE_SEEDS, measure_baseline

    base = json.loads((TASKS_JSON.parent / "BASELINE.json").read_text())
    assert list(base) == json.loads(TASKS_JSON.read_text())["tasks"]
    for tid, row in base.items():
        fam, n = tid.rsplit("_", 1)
        qc = load_circuit(Task(fam, int(n)))
        assert row["ref_2q_basis"] == two_qubit_count(to_basis(qc))
        assert row["baseline_best10_2q"] == measure_baseline(qc)
        # régua igual: nenhum baseline carrega layout ou permutação final (equivalência crua, sem layout)
        for seed in BASELINE_SEEDS:
            out = baseline_transpile(qc, seed)
            assert out.layout is None or out.layout.final_layout is None, tid
            assert Operator(qc).equiv(Operator(out), atol=1e-8), tid


@pytest.mark.parametrize("tid,n", [("qft", 3), ("qft", 5), ("qft", 8)])
def test_baseline_ruler_equals_agent_ruler_on_qft(tid, n):
    """Régua igual (PREREG, permutação de saída, opção a): sem elisão, o baseline não tem layout nem permutação
    final, é equivalente ao original e não fica abaixo da contagem do próprio circuito normalizado (QFT: SWAPs finais)."""
    from h3agents.baseline import best_of_seeds, to_basis, two_qubit_count
    from h3agents.loop import BASELINE_SEEDS
    from h3agents.verify import equivalent

    qc = load_circuit(Task(tid, n))
    for seed in BASELINE_SEEDS:
        out = best_of_seeds(qc, [seed])
        assert out.layout is None or out.layout.final_layout is None
        assert equivalent(qc, out)
    best = best_of_seeds(qc, BASELINE_SEEDS)
    assert two_qubit_count(best) == two_qubit_count(to_basis(qc))  # 9, 26, 68 (antes: 6, 20, 56)


def test_baseline_pays_swaps_instead_of_eliding_them():
    from qiskit import QuantumCircuit

    from h3agents.baseline import baseline_transpile, two_qubit_count

    qc = QuantumCircuit(2)
    qc.swap(0, 1)
    assert two_qubit_count(baseline_transpile(qc)) == 3  # com elisão seria 0
