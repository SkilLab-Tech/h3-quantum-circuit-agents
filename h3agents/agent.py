"""Agente gerador: Claude Opus 5.5 com a ferramenta `submit_circuit`, conversa por tarefa."""
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from qiskit import QuantumCircuit, qasm2

from h3agents.loop import Feedback

MODEL = "claude-opus-5-5"
EFFORT = "medium"
MAX_TOKENS = 64000
PRICE_IN_PER_MTOK = 4.0
PRICE_OUT_PER_MTOK = 20.0
PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "agent_v1.txt"
# Hash do prompt congelado (PREREG). Mudar o texto sem emenda declarada no OSF quebra `load_prompt`.
PROMPT_SHA256 = "96bb40e643ae99beb411e9f618bdc8bdba71134af9b49b91347e60b369f595a3"

TOOL: dict[str, Any] = {
    "name": "submit_circuit",
    "description": "Submit one candidate circuit (OpenQASM 2, full text) for verification.",
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {"qasm": {"type": "string", "description": "Complete OpenQASM 2 program."}},
        "required": ["qasm"],
        "additionalProperties": False,
    },
}


class BudgetExceeded(Exception):
    """Teto de gasto atingido: a tentativa vira `no_attempt` e o piloto para."""


class Streamer(Protocol):
    """O que o agente usa do SDK: `client.messages.stream(**kw)` como context manager com `get_final_message()`."""

    messages: Any


def load_prompt(path: Path = PROMPT_PATH) -> str:
    raw = path.read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if got != PROMPT_SHA256:
        raise RuntimeError(f"prompt {path.name}: sha256 {got} != {PROMPT_SHA256} (prompt congelado)")
    return raw.decode()


@dataclass
class CostMeter:
    """Soma o custo de `usage` (sem cache: o agente não envia `cache_control`) e aplica o teto."""

    cap_usd: float
    spent_usd: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0

    def check(self) -> None:
        if self.spent_usd >= self.cap_usd:
            raise BudgetExceeded(f"gasto US$ {self.spent_usd:.2f} >= teto US$ {self.cap_usd:.2f}")

    def add(self, usage: Any) -> float:
        tin = (
            usage.input_tokens
            + (getattr(usage, "cache_creation_input_tokens", 0) or 0)
            + (getattr(usage, "cache_read_input_tokens", 0) or 0)
        )
        tout = usage.output_tokens
        cost = (tin * PRICE_IN_PER_MTOK + tout * PRICE_OUT_PER_MTOK) / 1_000_000
        self.input_tokens += tin
        self.output_tokens += tout
        self.spent_usd += cost
        return cost


def feedback_text(fb: Feedback) -> str:
    if fb.agent_failed:
        return f"Attempt {fb.attempt} produced no valid submission ({fb.error}). Try again."
    if fb.error and fb.two_qubit is None:
        return f"Attempt {fb.attempt} could not be processed: {fb.error}. Try again."
    verdict = {True: "equivalent", False: "NOT equivalent", None: "not verified"}[fb.correct]
    return f"Attempt {fb.attempt}: {fb.two_qubit} two-qubit gates after decomposition; {verdict}."


@dataclass
class ClaudeAgent:
    """Agente com estado por tarefa: `feedback is None` reinicia a conversa.

    `log` recebe um registro por chamada (texto, ferramenta, resumo de thinking, usage, custo, stop_reason).
    """

    client: Any
    meter: CostMeter
    log: list[dict[str, Any]] = field(default_factory=list)
    task_id: str = ""
    _messages: list[dict[str, Any]] = field(default_factory=list, init=False)
    _tool_use_id: str | None = field(default=None, init=False)
    _unsent: list[dict[str, Any]] = field(default_factory=list, init=False)
    _system: str = field(default_factory=load_prompt, init=False)

    def __call__(self, reference: QuantumCircuit, feedback: Feedback | None) -> QuantumCircuit:
        self.meter.check()
        if feedback is None:
            self._messages, self._tool_use_id, self._unsent = [], None, []
            user: list[dict[str, Any]] = [{"type": "text", "text": qasm2.dumps(reference)}]
        elif self._unsent:  # a chamada anterior caiu na API: reenvia o que o modelo ainda não viu
            user = [*self._unsent, {"type": "text", "text": feedback_text(feedback)}]
        elif self._tool_use_id is not None:
            user = [
                {
                    "type": "tool_result",
                    "tool_use_id": self._tool_use_id,
                    "content": feedback_text(feedback),
                    "is_error": feedback.agent_failed or feedback.two_qubit is None,
                }
            ]
        else:  # a tentativa anterior não chamou a ferramenta: não há tool_use a responder
            user = [{"type": "text", "text": feedback_text(feedback)}]
        self._unsent = user
        messages = [*self._messages, {"role": "user", "content": user}]

        with self.client.messages.stream(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=self._system,
            thinking={"type": "adaptive", "display": "summarized"},
            output_config={"effort": EFFORT},
            tools=[TOOL],
            tool_choice={"type": "auto", "disable_parallel_tool_use": True},
            messages=messages,
        ) as stream:
            msg = stream.get_final_message()
        cost = self.meter.add(msg.usage)
        self._unsent = []

        blocks = list(msg.content)
        call = next((b for b in blocks if b.type == "tool_use" and b.name == TOOL["name"]), None)
        self.log.append(
            {
                "task": self.task_id,
                "attempt": sum(1 for m in messages if m["role"] == "assistant") + 1,
                "message_id": getattr(msg, "id", None),
                "stop_details": getattr(msg, "stop_details", None),
                "stop_reason": msg.stop_reason,
                "cost_usd": cost,
                "input_tokens": msg.usage.input_tokens,
                "output_tokens": msg.usage.output_tokens,
                "thinking_summary": [b.thinking for b in blocks if b.type == "thinking"],
                "text": [b.text for b in blocks if b.type == "text"],
                "tool_input": call.input if call is not None else None,
            }
        )
        # Histórico append-only: o turno entra com o conteúdo do modelo intacto (thinking incluso).
        self._messages = [*messages, {"role": "assistant", "content": blocks}]
        if call is None:
            self._tool_use_id = None
            raise ValueError(f"sem chamada a submit_circuit (stop_reason={msg.stop_reason})")
        self._tool_use_id = call.id
        if msg.stop_reason in ("refusal", "max_tokens"):  # tool_use parcial não é submissão (PREREG)
            raise ValueError(f"turno sem submissão válida (stop_reason={msg.stop_reason})")
        return qasm2.loads(call.input["qasm"], custom_instructions=qasm2.LEGACY_CUSTOM_INSTRUCTIONS)


def dump_log(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records))
