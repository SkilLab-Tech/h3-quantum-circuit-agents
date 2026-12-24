"""Loop gerar → transpilar → medir 2q → verificar, uma tarefa por vez."""
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Literal

from qiskit import QuantumCircuit

from h3agents.baseline import best_of_seeds, to_basis, two_qubit_count
from h3agents.verify import TooLargeToVerify, equivalent

BASELINE_SEEDS = tuple(range(10))
Outcome = Literal["better", "equal", "worse", "incorrect", "unverified", "no_attempt"]


@dataclass(frozen=True)
class Feedback:
    """O que o agente vê da tentativa anterior (nunca o baseline do transpilador)."""

    attempt: int
    two_qubit: int | None
    correct: bool | None
    error: str | None = None
    agent_failed: bool = False


# Agente = qualquer função que, dado o circuito de referência e o feedback, devolve um circuito.
Agent = Callable[[QuantumCircuit, Feedback | None], QuantumCircuit]


@dataclass
class TaskResult:
    task_id: str
    baseline_2q: int
    best_2q: int | None
    attempts: int
    outcome: Outcome
    first_best_attempt: int | None = None
    history: list[Feedback] = field(default_factory=list)


def measure_baseline(reference: QuantumCircuit, seeds: Sequence[int] = BASELINE_SEEDS) -> int:
    """Melhor contagem de 2 qubits do nível 3 entre as seeds (régua do pré-registro)."""
    best = best_of_seeds(reference, seeds)
    if not equivalent(reference, best):
        raise AssertionError("baseline não equivalente ao circuito de referência")
    return two_qubit_count(best)


def attempt_once(reference: QuantumCircuit, candidate: QuantumCircuit, n: int) -> Feedback:
    """Normaliza na BASIS (nível 0), conta e verifica um candidato do agente."""
    try:
        basis = to_basis(candidate)
        count = two_qubit_count(basis)
    except Exception as exc:  # circuito malformado do agente é falha da tentativa, não do loop
        return Feedback(n, None, False, f"{type(exc).__name__}: {exc}"[:200])
    try:
        ok: bool | None = equivalent(reference, basis)
    except TooLargeToVerify as exc:
        return Feedback(n, count, None, str(exc))
    return Feedback(n, count, ok)


def run_task(
    task_id: str,
    reference: QuantumCircuit,
    agent: Agent,
    budget: int,
    baseline_2q: int | None = None,
) -> TaskResult:
    """Até `budget` tentativas. Vale a melhor tentativa EQUIVALENTE; "better" é estrito (< baseline).

    Sem tentativa equivalente: "incorrect" (ou "unverified" se nenhuma pôde ser verificada).
    """
    if budget < 1:
        raise ValueError("budget < 1")
    base = measure_baseline(reference) if baseline_2q is None else baseline_2q
    history: list[Feedback] = []
    last: Feedback | None = None
    for n in range(1, budget + 1):
        try:
            candidate = agent(reference, last)
        except Exception as exc:  # falha do agente (API, parsing) gasta a tentativa
            last = Feedback(n, None, False, f"{type(exc).__name__}: {exc}"[:200], agent_failed=True)
        else:
            last = attempt_once(reference, candidate, n)
        history.append(last)
    good = [f.two_qubit for f in history if f.correct and f.two_qubit is not None]
    if good:
        best = min(good)
        first = next(f.attempt for f in history if f.correct and f.two_qubit == best)
        outcome: Outcome = "better" if best < base else "equal" if best == base else "worse"
        return TaskResult(task_id, base, best, len(history), outcome, first, history)
    if any(f.correct is None for f in history):
        return TaskResult(task_id, base, None, len(history), "unverified", None, history)
    if all(f.agent_failed for f in history):
        return TaskResult(task_id, base, None, len(history), "no_attempt", None, history)
    return TaskResult(task_id, base, None, len(history), "incorrect", None, history)
