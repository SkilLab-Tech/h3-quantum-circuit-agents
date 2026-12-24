import pytest
from qiskit import QuantumCircuit

from h3agents.baseline import baseline_transpile, best_of_seeds, to_basis, two_qubit_count
from h3agents.verify import MAX_QUBITS, TooLargeToVerify, equivalent


def test_baseline_cancels_redundant_cx():
    qc = QuantumCircuit(2)
    qc.cx(0, 1)
    qc.cx(0, 1)
    assert two_qubit_count(qc) == 2
    out = baseline_transpile(qc)
    assert two_qubit_count(out) == 0
    assert equivalent(qc, out)


def test_equivalent_ignores_global_phase():
    a = QuantumCircuit(1)
    a.z(0)
    b = QuantumCircuit(1)
    b.rz(3.141592653589793, 0)
    assert equivalent(a, b)


def test_equivalent_rejects_different_circuits_and_widths():
    a = QuantumCircuit(2)
    a.cx(0, 1)
    b = QuantumCircuit(2)
    b.cz(0, 1)
    assert not equivalent(a, b)
    assert not equivalent(a, QuantumCircuit(3))


def test_swap_permutation_is_equivalent_after_transpile():
    qc = QuantumCircuit(2)
    qc.h(0)
    qc.swap(0, 1)
    assert equivalent(qc, baseline_transpile(qc))


def test_two_qubit_count_rejects_three_qubit_gates_and_to_basis_fixes():
    qc = QuantumCircuit(3)
    qc.ccx(0, 1, 2)
    with pytest.raises(ValueError):
        two_qubit_count(qc)
    assert two_qubit_count(to_basis(qc)) == 6


def test_swap_counts_as_three_cx_after_to_basis():
    qc = QuantumCircuit(2)
    qc.swap(0, 1)
    assert two_qubit_count(to_basis(qc)) == 3


def test_endianness_cx_direction_matters():
    a = QuantumCircuit(2)
    a.cx(0, 1)
    b = QuantumCircuit(2)
    b.cx(1, 0)
    assert not equivalent(a, b)


def test_measurement_is_not_equivalent():
    a = QuantumCircuit(1, 1)
    a.measure(0, 0)
    assert not equivalent(a, QuantumCircuit(1, 1))


def test_too_large_raises_instead_of_false():
    with pytest.raises(TooLargeToVerify):
        equivalent(QuantumCircuit(MAX_QUBITS + 1), QuantumCircuit(MAX_QUBITS + 1))


def test_best_of_seeds_not_worse_than_single_seed():
    qc = QuantumCircuit(3)
    qc.cx(0, 1)
    qc.cx(1, 2)
    qc.cx(0, 2)
    best = best_of_seeds(qc, [1, 2, 3])
    assert two_qubit_count(best) <= two_qubit_count(baseline_transpile(qc, 1))
    assert equivalent(qc, best)


def test_equivalent_handles_layout_of_default_transpile_with_elision():
    """O baseline não elide mais, mas `equivalent` ainda precisa aceitar permutação de saída registrada no layout."""
    from qiskit import transpile

    qc = QuantumCircuit(2)
    qc.swap(0, 1)
    out = transpile(qc, basis_gates=["cx", "rz", "sx", "x"], optimization_level=3, seed_transpiler=0)
    assert two_qubit_count(out) == 0
    assert equivalent(qc, out)
