"""Piloto H3: 3 tarefas (menor, mediana e maior baseline), teto de gasto, resultados em results/pilot/."""
import dataclasses
import json
import sys
from pathlib import Path

from h3agents.agent import MODEL, PROMPT_SHA256, ClaudeAgent, CostMeter, dump_log
from h3agents.loop import TaskResult, run_task
from h3agents.suite import Task, check_version, load_circuit

DOCS = Path(__file__).resolve().parent.parent / "docs"
BUDGET_ATTEMPTS = 10
CAP_USD = 17.0


def pick_pilot_tasks(baselines: dict[str, int], order: list[str]) -> list[str]:
    """Menor, mediana (índice n//2 da lista ordenada) e maior baseline; empate pela ordem de TASKS.json."""
    ranked = sorted(order, key=lambda t: (baselines[t], order.index(t)))
    return [ranked[0], ranked[len(ranked) // 2], ranked[-1]]


def run_pilot(client, out_dir: Path, cap_usd: float = CAP_USD, budget: int = BUDGET_ATTEMPTS) -> dict:
    check_version()
    base = json.loads((DOCS / "BASELINE.json").read_text())
    order = json.loads((DOCS / "TASKS.json").read_text())["tasks"]
    chosen = pick_pilot_tasks({t: base[t]["baseline_best10_2q"] for t in order}, order)
    meter = CostMeter(cap_usd)
    results: list[TaskResult] = []
    for tid in chosen:
        family, n = tid.rsplit("_", 1)
        agent = ClaudeAgent(client, meter, task_id=tid)
        try:
            res = run_task(tid, load_circuit(Task(family, int(n))), agent, budget, base[tid]["baseline_best10_2q"])
        finally:
            dump_log(out_dir / f"{tid}.calls.jsonl", agent.log)
        results.append(res)
    summary = {
        "model": MODEL,
        "prompt_sha256": PROMPT_SHA256,
        "cap_usd": cap_usd,
        "spent_usd": round(meter.spent_usd, 4),
        "input_tokens": meter.input_tokens,
        "output_tokens": meter.output_tokens,
        "budget_stopped": meter.spent_usd >= cap_usd,
        "tasks": [dataclasses.asdict(r) for r in results],
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    return summary


if __name__ == "__main__":
    import anthropic

    out = Path(sys.argv[1] if len(sys.argv) > 1 else "results/pilot")
    out.mkdir(parents=True, exist_ok=True)
    s = run_pilot(anthropic.Anthropic(), out)
    print(json.dumps({k: v for k, v in s.items() if k != "tasks"}, indent=2))
