"""Verificação de equivalência por simulação (matriz unitária, até fase global)."""
from qiskit import QuantumCircuit
from qiskit.exceptions import QiskitError
from qiskit.quantum_info import Operator

# A unitária cresce como 4^n (12 qubits = ~268 MB por matriz); acima disso é preciso outro método.
MAX_QUBITS = 12


class TooLargeToVerify(Exception):
    """Circuito grande demais para a unitária: é 'não verificado', nunca 'incorreto'.

    O chamador exclui esses casos do denominador da corretude e os reporta à parte.
    """


def equivalent(a: QuantumCircuit, b: QuantumCircuit, atol: float = 1e-8) -> bool:
    """True se a e b implementam a mesma unitária, ignorando fase global.

    `Operator.from_circuit` aplica o layout e a permutação final que o transpilador
    registra, então SWAPs elididos no nível 3 não geram falso negativo.
    Larguras diferentes, medição ou reset dão False. Acima de MAX_QUBITS lança TooLargeToVerify.
    """
    if a.num_qubits != b.num_qubits:
        return False
    if a.num_qubits > MAX_QUBITS:
        raise TooLargeToVerify(f"{a.num_qubits} qubits > {MAX_QUBITS}")
    try:
        return Operator.from_circuit(a).equiv(Operator.from_circuit(b), atol=atol)
    except QiskitError:
        return False
