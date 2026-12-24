import pytest
from qiskit import QuantumCircuit

from h3agents.baseline import baseline_transpile
from h3agents.loop import Feedback, run_task


def ref() -> QuantumCircuit:
    qc = QuantumCircuit(3)
    qc.h(0)
    qc.cx(0, 1)
    qc.cx(1, 2)
    qc.cx(0, 1)
    qc.cx(0, 1)  # par redundante: o ótimo tem 2 portas de 2 qubits
    return qc


def test_agent_equal_to_transpiler_is_equal():
    r = run_task("t", ref(), lambda c, f: baseline_transpile(c), budget=2)
    assert r.outcome == "equal" and r.best_2q == r.baseline_2q == 2 and r.attempts == 2


def test_agent_beating_baseline_is_better_strictly():
    qc = QuantumCircuit(2)
    qc.cx(0, 1)
    qc.cx(0, 1)
    qc.cx(0, 1)  # equivale a 1 cx, mas o agente fingirá que o baseline é 2 (régua injetada)
    good = QuantumCircuit(2)
    good.cx(0, 1)
    r = run_task("t", qc, lambda c, f: good, budget=1, baseline_2q=2)
    assert r.outcome == "better" and r.best_2q == 1


def test_wrong_circuit_is_incorrect_even_if_cheaper():
    wrong = QuantumCircuit(3)
    r = run_task("t", ref(), lambda c, f: wrong, budget=2)
    assert r.outcome == "incorrect" and r.best_2q is None
    assert r.history[0].correct is False and r.history[0].two_qubit == 0


def test_best_correct_attempt_wins_and_feedback_is_passed():
    seen: list[Feedback | None] = []
    cheap_wrong = QuantumCircuit(3)

    def agent(c, f):
        seen.append(f)
        return cheap_wrong if len(seen) == 1 else baseline_transpile(c)

    r = run_task("t", ref(), agent, budget=2)
    assert r.outcome == "equal"
    assert seen[0] is None and seen[1] is not None and seen[1].correct is False


def test_agent_exception_and_malformed_circuit_cost_an_attempt():
    def boom(c, f):
        raise RuntimeError("api")

    r = run_task("t", ref(), boom, budget=2)
    assert r.outcome == "no_attempt" and r.attempts == 2

    r = run_task("t", ref(), lambda c, f: "nao é circuito", budget=1)  # type: ignore[arg-type,return-value]
    assert r.outcome == "incorrect"


def test_too_large_is_unverified_not_incorrect():
    big = QuantumCircuit(13)
    big.cx(0, 1)
    r = run_task("t", big, lambda c, f: big, budget=1, baseline_2q=1)
    assert r.outcome == "unverified"


def test_budget_must_be_positive():
    with pytest.raises(ValueError):
        run_task("t", ref(), lambda c, f: c, budget=0)


def test_min_over_several_correct_attempts_and_first_best():
    qc = QuantumCircuit(2)
    qc.cx(0, 1)
    qc.cx(0, 1)
    qc.cx(0, 1)
    one = QuantumCircuit(2)
    one.cx(0, 1)
    seq = iter([qc, one, qc])
    r = run_task("t", qc, lambda c, f: next(seq), budget=3, baseline_2q=3)
    assert r.outcome == "better" and r.best_2q == 1 and r.first_best_attempt == 2


def test_mixed_histories():
    big = QuantumCircuit(13)
    big.cx(0, 1)
    seq = iter([big, QuantumCircuit(13)])  # 1 verificável-não, depois incorreto? ambos 13q: unverified
    r = run_task("t", big, lambda c, f: next(seq), budget=2, baseline_2q=1)
    assert r.outcome == "unverified"

    def agent(c, f):
        if f is None:
            raise RuntimeError("api")
        return "lixo"  # type: ignore[return-value]

    assert run_task("t", ref(), agent, budget=2).outcome == "incorrect"


def test_wrong_width_is_incorrect():
    r = run_task("t", ref(), lambda c, f: QuantumCircuit(2), budget=1)
    assert r.outcome == "incorrect"


def test_non_circuit_return_is_incorrect_not_no_attempt():
    def bad(c, f):
        class Weird:
            data = None
        return Weird()  # type: ignore[return-value]

    assert run_task("t", ref(), bad, budget=1).outcome == "incorrect"
