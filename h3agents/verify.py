"""Verificação de equivalência por simulação (matriz unitária, até fase global)."""
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator

MAX_QUBITS = 12  # a unitária cresce como 4^n; acima disso use verificação por estados


def equivalent(a: QuantumCircuit, b: QuantumCircuit, atol: float = 1e-8) -> bool:
    """True se a e b implementam a mesma unitária, ignorando fase global.

    Circuitos com medição, reset ou larguras diferentes são rejeitados (False)
    em vez de lançar exceção: o chamador conta isso como incorreto.
    """
    if a.num_qubits != b.num_qubits or a.num_qubits > MAX_QUBITS:
        return False
    try:
        return Operator(a).equiv(Operator(b), atol=atol)
    except Exception:
        return False
