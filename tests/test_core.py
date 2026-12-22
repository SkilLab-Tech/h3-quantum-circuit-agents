from qiskit import QuantumCircuit

from h3agents.baseline import baseline_transpile, two_qubit_count
from h3agents.verify import equivalent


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
