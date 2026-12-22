"""Baseline: transpilador Qiskit (optimization_level=3) numa base fixa."""
from qiskit import QuantumCircuit, transpile

BASIS = ["cx", "rz", "sx", "x"]
SEED_TRANSPILER = 19122026


def two_qubit_count(circuit: QuantumCircuit) -> int:
    """Número de portas que atuam em 2 ou mais qubits (barreiras não contam)."""
    return sum(
        1
        for inst in circuit.data
        if inst.operation.name != "barrier" and len(inst.qubits) >= 2
    )


def baseline_transpile(circuit: QuantumCircuit) -> QuantumCircuit:
    """Transpila sem mapa de acoplamento (conectividade total), nível 3, seed fixa."""
    return transpile(
        circuit,
        basis_gates=BASIS,
        optimization_level=3,
        seed_transpiler=SEED_TRANSPILER,
    )
