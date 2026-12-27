"""Run actual chess-agent experiments; never manufacture trajectories or game results.

Each run starts a fresh Modal sandbox and uses the declared model in OpenRouter.
The OpenRouter key limit is checked before each billable run.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.request

OUT = Path("artifacts")
MODEL_DEEPSEEK = "deepseek/deepseek-v4-flash-0731"
MODEL_GPT = "openai/gpt-oss-120b"

# (name, model, trajectory, result, additional CLI flags, step limit)
RUNS = [
    ("basic", MODEL_DEEPSEEK, "part3-trajectory.json", "game-result.json", [], 110),
    ("deepseek-no-legal", MODEL_DEEPSEEK, "part3-no-legal-moves-deepseek.json", "part3-no-legal-moves-deepseek-result.json", ["--omit-legal-moves"], 110),
    ("deepseek-legal", MODEL_DEEPSEEK, "part3-legal-moves-deepseek.json", "part3-legal-moves-deepseek-result.json", [], 110),
    ("gpt-oss-no-legal", MODEL_GPT, "part3-no-legal-moves-gpt-oss.json", "part3-no-legal-moves-gpt-oss-result.json", ["--omit-legal-moves"], 110),
    ("gpt-oss-legal", MODEL_GPT, "part3-legal-moves-gpt-oss.json", "part3-legal-moves-gpt-oss-result.json", [], 110),
    ("skill", MODEL_DEEPSEEK, "part3-python-skill-trajectory.json", "part3-python-skill-result.json", ["--programmatic-tools", "--skills-path", "tasks/chess-skills"], 9),
]


def remaining_key_budget() -> float | None:
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise ValueError("OPENAI_API_KEY is missing; no experiments started")
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/key",
        headers={"Authorization": "Bearer " + key},
    )
    with urllib.request.urlopen(req, timeout=25) as response:
        info = json.load(response).get("data", {})
    remaining = info.get("limit_remaining")
    if remaining is None:
        print("OpenRouter key remaining credit cap: unspecified", flush=True)
        return None
    remaining = float(remaining)
    print(f"OpenRouter key limit remaining: US$ {remaining:.3f}", flush=True)
    return remaining


def run_experiment(item: tuple) -> int:
    name, model, trajectory, result, extra, max_steps = item
    remaining = remaining_key_budget()
    if remaining is not None and remaining < 0.35:
        print(f"Stopping before {name}: key has less than US$0.35 remaining", flush=True)
        return 3
    OUT.mkdir(parents=True, exist_ok=True)
    cmd = [
        "uv", "run", "assignment-play-chess",
        "--task", "tasks/chess-terminal-move",
        "--patch", str(OUT / "fix.patch"),
        "--model", model,
        "--trajectory", str(OUT / trajectory),
        "--result", str(OUT / result),
        "--step-limit", str(max_steps),
        "--sandbox-timeout", "1200",
        *extra,
    ]
    # Limit prompt growth while keeping the ablation conditions identical.
    # Skill run should keep its initial tool interactions verbatim.
    if name != "skill":
        cmd += ["--compact-threshold-tokens", "8000"]
    print(f"\n=== REAL RUN {name} | model={model} | steps<={max_steps} ===", flush=True)
    proc = subprocess.run(cmd, check=False)
    print(f"=== {name}: exit={proc.returncode}; trace={trajectory}; result={result} ===", flush=True)
    return proc.returncode


def load_json(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON dict in {path}")
    return data


def metrics_for_run(trace: dict, result: dict) -> dict:
    responses = trace.get("responses", [])
    prompts = trace.get("prompts", [])
    attempts = 0
    rejected = 0
    illegal = 0
    for idx, response in enumerate(responses):
        choices = response.get("choices") or []
        if not choices:
            continue
        calls = (choices[0].get("message") or {}).get("tool_calls") or []
        move_calls = [c for c in calls if (c.get("function") or {}).get("name") == "play_move"]
        attempts += len(move_calls)
        if not move_calls or idx + 1 >= len(prompts):
            continue
        # The following prompt replays the assistant's tool observations.
        # Check the new suffix, not older errors already in the transcript.
        after = prompts[idx + 1]
        # The next prompt may have compacted its prefix. The newest complete
        # assistant/tool pair remains present by the compaction contract;
        # inspect only its tool replies so reused call IDs are safe.
        assistant_positions = [i for i, m in enumerate(after) if m.get("role") == "assistant"]
        tail = after[assistant_positions[-1] + 1:] if assistant_positions else []
        tool_replies = [m for m in tail if m.get("role") == "tool"]
        for move in move_calls:
            matched = [m for m in tool_replies if m.get("tool_call_id") == move.get("id")]
            if matched and "<chess_error>" in str(matched[0].get("content", "")):
                rejected += 1
                msg = str(matched[0].get("content", "")).lower()
                if any(word in msg for word in ("illegal", "not legal", "invalid move", "not allowed", "invalid uci")):
                    illegal += 1
    usage = [x.get("usage") or {} for x in responses]
    return {
        "play_move_calls": attempts,
        "rejected_calls": rejected,
        "illegal_rejections": illegal,
        "invalid_move_rate": rejected / attempts if attempts else None,
        "game_over": result.get("game_over") is True,
        "total_model_tokens": sum(int(x.get("total_tokens") or 0) for x in usage),
        "compactions": len(trace.get("compactions", [])),
    }


def report() -> bool:
    four = RUNS[1:5]
    records = []
    for name, model, trajectory, result, _, _ in four:
        trace_file, result_file = OUT / trajectory, OUT / result
        if not trace_file.is_file() or not result_file.is_file():
            print("Still missing genuine evidence:", trace_file, result_file, flush=True)
            return False
        trace, state = load_json(trace_file), load_json(result_file)
        records.append((name, model, trajectory, result, metrics_for_run(trace, state)))
    lines = [
        "# Chess observation A/B experiment",
        "",
        "## Setup",
        "",
        "Actual OpenRouter / Modal experiments. White is the AI agent; Black is the deterministic bot. Each trial starts a freshly reset board with the same Part 1 repaired game code. Only the legal-move-list observation is changed within each model's pair; both use the same 8,000-token context compaction threshold.",
        "",
        "| Model / observation | play_move calls | Rejected calls | Explicitly illegal | Invalid rate | Reached game_over |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for name, model, trajectory, result, m in records:
        rate = f"{100*m['invalid_move_rate']:.1f}%" if m["invalid_move_rate"] is not None else "n/a"
        lines.append(f"| {model} / {'with legal moves' if 'no-legal' not in name else 'board only'} | {m['play_move_calls']} | {m['rejected_calls']} | {m['illegal_rejections']} | {rate} | {str(m['game_over']).lower()} |")
    lines += [
        "",
        "Rejected calls are live play_move tool invocations receiving <chess_error> in the next model prompt; a narrower subset were explicitly described as illegal/invalid by the server. Invalid rate = rejected calls / attempted play_move calls. A final successful move ending a game has no next prompt but its terminal status is preserved in the result JSON. Counts exclude hypothetical simulate_move and run_python calls.",
        "",
        "## Comparison",
        "",
    ]
    for prefix, label in (("deepseek", "DeepSeek V4 Flash"), ("gpt-oss", "GPT-OSS 120B")):
        no = next(m for n, _, _, _, m in records if n == prefix + "-no-legal")
        yes = next(m for n, _, _, _, m in records if n == prefix + "-legal")
        def pct(m):
            return f"{100*m['invalid_move_rate']:.1f}%" if m["invalid_move_rate"] is not None else "n/a"
        lines.append(f"- **{label}:** Board-only {pct(no)} rejected, legal-move-list {pct(yes)} rejected. Terminal state: {no['game_over']} vs {yes['game_over']}. Model token totals: {no['total_model_tokens']} vs {yes['total_model_tokens']}.")
    lines += [
        "",
        "Including legal moves gives the model a reliable set of allowed actions and should reduce the need to infer legal moves from FEN. That benefit can vary by model, and longer legal-move observations carry extra prompt tokens. These four samples are descriptive, not proof of a statistically significant difference.",
        "",
        "## Reproducibility",
        "",
    ]
    for name, model, trajectory, result, _ in records:
        lines.append(f"- `{trajectory}` and `{result}` — {model}, {name}.")
    (OUT / "observation-experiment.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:13]), flush=True)
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["basic", "ab", "skill", "all"], required=True)
    args = parser.parse_args()
    if not (OUT / "fix.patch").is_file():
        raise SystemExit("Part 1 patch missing")
    selected = {
        "basic": [RUNS[0]],
        "ab": RUNS[1:5],
        "skill": [RUNS[5]],
        "all": RUNS,
    }[args.phase]
    results = {}
    for item in selected:
        try:
            rc = run_experiment(item)
        except Exception as exc:
            print(f"Run {item[0]} failed before completion: {type(exc).__name__}: {exc}", flush=True)
            rc = 1
        results[item[0]] = rc
        if rc == 3:
            print("Halted due to budget guard.", flush=True)
            break
    if args.phase in ("ab", "all"):
        report()
    print("Experiment exit codes:", results, flush=True)
    return 0 if all(v == 0 for v in results.values()) and len(results) == len(selected) else 1


if __name__ == "__main__":
    sys.exit(main())
