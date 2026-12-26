import hashlib
from types import SimpleNamespace as NS

import pytest
from qiskit import QuantumCircuit, qasm2

from h3agents import agent as ag
from h3agents.agent import BudgetExceeded, ClaudeAgent, CostMeter, load_prompt
from h3agents.loop import run_task
from h3agents.pilot import pick_pilot_tasks


class FakeStream:
    def __init__(self, msg):
        self.msg = msg

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def get_final_message(self):
        return self.msg


class FakeClient:
    """Devolve mensagens roteirizadas e guarda os argumentos de cada chamada."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []
        self.messages = self

    def stream(self, **kw):
        self.calls.append({**kw, "messages": list(kw["messages"])})
        return FakeStream(self.replies.pop(0))


def reply(qasm=None, tin=1000, tout=500, stop="tool_use", cid="tu_1"):
    content = [NS(type="thinking", thinking="resumo")]
    if qasm is not None:
        content.append(NS(type="tool_use", id=cid, name="submit_circuit", input={"qasm": qasm}))
    else:
        content.append(NS(type="text", text="sem ferramenta"))
    usage = NS(input_tokens=tin, output_tokens=tout, cache_creation_input_tokens=0, cache_read_input_tokens=0)
    return NS(content=content, usage=usage, stop_reason=stop)


def ref():
    qc = QuantumCircuit(2)
    qc.cx(0, 1)
    qc.cx(0, 1)
    qc.cx(0, 1)
    return qc



def good_qasm():
    g = QuantumCircuit(2)
    g.cx(0, 1)
    return qasm2.dumps(g)


def test_prompt_hash_is_frozen(tmp_path):
    assert hashlib.sha256(ag.PROMPT_PATH.read_bytes()).hexdigest() == ag.PROMPT_SHA256
    assert "submit_circuit" in load_prompt()
    changed = tmp_path / "p.txt"
    changed.write_text("outro prompt")
    with pytest.raises(RuntimeError):
        load_prompt(changed)


def test_request_shape_and_conversation_is_append_only():
    c = FakeClient([reply(good_qasm(), cid="a"), reply(good_qasm(), cid="b")])
    a = ClaudeAgent(c, CostMeter(17.0), task_id="t")
    r = run_task("t", ref(), a, budget=2, baseline_2q=2)
    assert r.outcome == "better" and r.best_2q == 1
    k = c.calls[0]
    assert k["model"] == "claude-opus-5-5" and k["max_tokens"] == 64000
    assert k["output_config"] == {"effort": "medium"} and k["tool_choice"] == {"type": "auto", "disable_parallel_tool_use": True}
    assert "temperature" not in k and "top_p" not in k and "top_k" not in k and "fallbacks" not in k
    # o 2º pedido repete o 1º como prefixo e responde o tool_use da 1ª tentativa
    second = c.calls[1]["messages"]
    assert second[: len(c.calls[0]["messages"])] == c.calls[0]["messages"]
    last = second[-1]["content"][0]
    assert last["type"] == "tool_result" and last["tool_use_id"] == "a"
    assert "baseline" not in last["content"].lower() and "equivalent" in last["content"]


def test_budget_cap_turns_remaining_attempts_into_no_attempt():
    # 1 chamada de 1M tokens de saída = US$ 20 > teto 17: as demais tentativas não chamam a API
    c = FakeClient([reply(good_qasm(), tin=0, tout=1_000_000)])
    meter = CostMeter(17.0)
    r = run_task("t", ref(), ClaudeAgent(c, meter), budget=3, baseline_2q=2)
    assert len(c.calls) == 1 and meter.spent_usd == pytest.approx(20.0)
    assert r.attempts == 3 and [f.agent_failed for f in r.history] == [False, True, True]
    assert "BudgetExceeded" in r.history[1].error


def test_no_tool_call_is_agent_failure_and_next_turn_is_plain_text():
    c = FakeClient([reply(None, stop="end_turn"), reply(good_qasm())])
    r = run_task("t", ref(), ClaudeAgent(c, CostMeter(17.0)), budget=2, baseline_2q=2)
    assert r.history[0].agent_failed and r.outcome == "better"
    assert c.calls[1]["messages"][-1]["content"][0]["type"] == "text"


def test_invalid_qasm_is_failure_not_crash():
    r = run_task("t", ref(), ClaudeAgent(FakeClient([reply("OPENQASM 2.0; garbage")]), CostMeter(17.0)), 1, 2)
    assert r.outcome == "no_attempt" and r.history[0].agent_failed


def test_cost_meter_prices():
    m = CostMeter(17.0)
    m.add(NS(input_tokens=1_000_000, output_tokens=1_000_000))
    assert m.spent_usd == pytest.approx(24.0)


def test_pick_pilot_tasks_min_median_max_with_tie_by_order():
    order = ["a", "b", "c", "d", "e"]
    base = {"a": 5, "b": 1, "c": 3, "d": 1, "e": 9}
    assert pick_pilot_tasks(base, order) == ["b", "c", "e"]


def test_api_failure_keeps_unsent_feedback_for_next_call():
    class Boom(FakeClient):
        def stream(self, **kw):
            if len(self.calls) == 1 and not getattr(self, "boomed", False):
                self.boomed = True
                self.calls.append(kw)
                raise RuntimeError("rede")
            return super().stream(**kw)

    c = Boom([reply(good_qasm(), cid="a"), reply(good_qasm(), cid="b")])
    r = run_task("t", ref(), ClaudeAgent(c, CostMeter(17.0)), budget=3, baseline_2q=2)
    assert r.history[1].agent_failed
    kinds = [b["type"] for b in c.calls[-1]["messages"][-1]["content"]]
    assert kinds == ["tool_result", "text"]  # o resultado da tentativa 1 não se perdeu


def test_refusal_with_partial_tool_use_is_not_a_submission():
    c = FakeClient([reply(good_qasm(), stop="refusal")])
    r = run_task("t", ref(), ClaudeAgent(c, CostMeter(17.0)), budget=1, baseline_2q=2)
    assert r.outcome == "no_attempt"
    assert c.calls[0]["tool_choice"]["disable_parallel_tool_use"] is True
