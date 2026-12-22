"""Baseline: transpilador Qiskit (optimization_level=3) numa base fixa."""
from collections.abc import Sequence

from qiskit import QuantumCircuit, transpile

BASIS = ["cx", "rz", "sx", "x"]
SEED_TRANSPILER = 19122026


def two_qubit_count(circuit: QuantumCircuit) -> int:
    """Número de portas de exatamente 2 qubits (barreiras não contam).

    Porta de 3 ou mais qubits lança ValueError: normalize antes com `to_basis`.
    """
    n = 0
    for inst in circuit.data:
        if inst.operation.name == "barrier":
            continue
        k = len(inst.qubits)
        if k > 2:
            raise ValueError(f"porta de {k} qubits ({inst.operation.name}): use to_basis")
        if k == 2:
            n += 1
    return n


def to_basis(circuit: QuantumCircuit) -> QuantumCircuit:
    """Decompõe na BASIS sem otimizar (nível 0), para contar o circuito do agente na mesma régua."""
    return transpile(circuit, basis_gates=BASIS, optimization_level=0)


def baseline_transpile(circuit: QuantumCircuit, seed: int = SEED_TRANSPILER) -> QuantumCircuit:
    """Transpila sem mapa de acoplamento (conectividade total), nível 3, seed fixa."""
    return transpile(
        circuit,
        basis_gates=BASIS,
        optimization_level=3,
        seed_transpiler=seed,
    )


def best_of_seeds(circuit: QuantumCircuit, seeds: Sequence[int]) -> QuantumCircuit:
    """Menor contagem de 2 qubits entre as seeds (empate: a primeira)."""
    if not seeds:
        raise ValueError("seeds vazio")
    return min((baseline_transpile(circuit, s) for s in seeds), key=two_qubit_count)
