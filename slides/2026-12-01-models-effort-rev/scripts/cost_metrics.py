"""Price each banked run from its transcript at Claude or OpenAI API list rates.
GLM is a local model with no list price; its cost cells stay empty.

  python3 -I scripts/cost_metrics.py --runs-root .../experiments/<experiment>/runs --output public/<experiment>-cost.csv

Every assistant message in the transcript is one API call, priced by its own model and usage.
A Codex run's calls are its final attempt's token_usage_record lines, one per response_id.
A pi (GLM) run's calls are its session's assistant message and compaction entries, one per entry id.
result.json's total_cost_usd drops calls on some runs; this reads the transcript instead.

OPENAI_PER_MTOK: Standard tier, short context (<=272K input tokens), from
https://developers.openai.com/api/docs/pricing, read 2026-12-01. No Codex call in
v2-models-effort reaches 272K input or writes to the cache, so the long-context and
cache-write rates are not used.
Reads banked run data; writes only the requested CSV.
"""

import argparse
import csv
import json
from datetime import datetime
from pathlib import Path

PER_MTOK = {
    "claude-fable-5-2": {"input": 8.0, "output": 40.0, "cache_read": 0.20, "cache_5m": 10.0, "cache_1h": 16.0},
    "claude-fable-5-1": {"input": 10.0, "output": 50.0, "cache_read": 0.25, "cache_5m": 12.5, "cache_1h": 20.0},
    "claude-opus-5-5": {"input": 4.0, "output": 20.0, "cache_read": 0.20, "cache_5m": 5.0, "cache_1h": 8.0},
    "claude-sonnet-5-5": {"input": 2.0, "output": 10.0, "cache_read": 0.10, "cache_5m": 2.5, "cache_1h": 4.0},
    "claude-haiku-5-5": {"input": 0.10, "output": 0.50, "cache_read": 0.01, "cache_5m": 0.125, "cache_1h": 0.20},
    # median over OpenRouter's 37 providers, 2026-12-04; none price cache writes, so they bill as input
    "glm-5.3-flash": {"input": 0.14, "output": 0.50, "cache_read": 0.03, "cache_5m": 0.14, "cache_1h": 0.14},
}
OPENAI_PER_MTOK = {
    "gpt-6.1-sol": {"input": 2.0, "cached_input": 0.10, "output": 10.0},
    "gpt-6.1-terra": {"input": 1.0, "cached_input": 0.05, "output": 5.0},
    "gpt-6-astra": {"input": 10.0, "cached_input": 1.0, "output": 50.0},
    "gpt-6-luna": {"input": 0.10, "cached_input": 0.01, "output": 0.50},
}
OPENAI_LONG_PROMPT = 272_000
PI_MODELS = ("glm-5.3-flash",)
MODELS = (*PER_MTOK, *OPENAI_PER_MTOK)
HAIKU_LONG = {"input": 0.50, "output": 2.50, "cache_read": 0.05, "cache_5m": 0.625, "cache_1h": 1.0}
LONG_PROMPT = 100_000

COLUMNS = ("run_id", "model", "effort", "direction", "api_calls", "input_tokens", "cache_write_tokens", "cache_read_tokens", "output_tokens", "transcript_cost_usd", "result_cost_usd", "result_total_tokens", "transcript_total_tokens")


def rates(model: str, usage: dict) -> dict:
    prompt = usage.get("input_tokens", 0) + usage.get("cache_creation_input_tokens", 0) + usage.get("cache_read_input_tokens", 0)
    if model == "claude-haiku-5-5" and prompt > LONG_PROMPT:
        return HAIKU_LONG
    return PER_MTOK[model]


def price(model: str, usage: dict) -> float:
    if model in OPENAI_PER_MTOK:
        return openai_price(model, usage)
    r = rates(model, usage)
    creation = usage.get("cache_creation") or {}
    write_5m = creation.get("ephemeral_5m_input_tokens", 0)
    write_1h = creation.get("ephemeral_1h_input_tokens", 0)
    if not creation:
        write_5m = usage.get("cache_creation_input_tokens", 0)
    return (
        usage.get("input_tokens", 0) * r["input"]
        + write_5m * r["cache_5m"]
        + write_1h * r["cache_1h"]
        + usage.get("cache_read_input_tokens", 0) * r["cache_read"]
        + usage.get("output_tokens", 0) * r["output"]
    ) / 1_000_000


def openai_price(model: str, usage: dict) -> float:
    if usage["cache_creation_input_tokens"] or usage["input_tokens"] + usage["cache_read_input_tokens"] > OPENAI_LONG_PROMPT:
        raise ValueError(f"{model} call outside the priced tier: {usage}")
    r = OPENAI_PER_MTOK[model]
    return (usage["input_tokens"] * r["input"] + usage["cache_read_input_tokens"] * r["cached_input"] + usage["output_tokens"] * r["output"]) / 1_000_000


def codex_usage(usage: dict) -> dict:
    """Codex counts cached and cache-write tokens inside input_tokens; split them out the way Claude reports them."""
    return {
        "input_tokens": usage["input_tokens"] - usage["cached_input_tokens"] - usage["cache_write_input_tokens"],
        "cache_creation_input_tokens": usage["cache_write_input_tokens"],
        "cache_read_input_tokens": usage["cached_input_tokens"],
        "output_tokens": usage["output_tokens"],
    }


def pi_usage(usage: dict) -> dict:
    """pi reports input net of cache reads and folds reasoning into output, as Claude does."""
    return {
        "input_tokens": usage["input"],
        "cache_creation_input_tokens": usage["cacheWrite"],
        "cache_read_input_tokens": usage["cacheRead"],
        "output_tokens": usage["output"],
    }


def jsonl(path: Path):
    """Records split on "\n" alone: str.splitlines also splits on U+2028 inside a JSON string and drops the record."""
    for line in path.read_text().split("\n"):
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if isinstance(record, dict):
            yield record


def timestamp(stamp: str) -> datetime:
    return datetime.fromisoformat(stamp.replace("Z", "+00:00"))


def codex_rollouts(run_dir: Path) -> list[Path]:
    """Rollouts the final invocation started; a resumed run keeps its failed attempt's rollout beside the new one."""
    run = json.loads((run_dir / "run.json").read_text())
    started = timestamp((run.get("invocations") or [{"started": run["created"]}])[-1]["started"])
    rollouts = [path for path in sorted(run_dir.glob("transcript/.codex/**/rollout-*.jsonl")) if timestamp(next(jsonl(path))["payload"]["timestamp"]) >= started]
    if not rollouts:
        raise ValueError(f"no rollout from the final attempt: {run_dir.name}")
    return rollouts


def transcript_paths(run_dir: Path) -> list[Path]:
    if (run_dir / "transcript" / ".codex").is_dir():
        return codex_rollouts(run_dir)
    return sorted(run_dir.glob("transcript/**/*.jsonl"))


def transcript_calls(run_dir: Path) -> dict:
    """Claude Code rewrites a message's usage as it streams; the last record for an id holds the final count."""
    calls = {}
    for path in transcript_paths(run_dir):
        for record in jsonl(path):
            if record.get("type") == "token_usage_record":
                payload = record["payload"]
                calls.setdefault(payload["response_id"], ("", codex_usage(payload["usage"])))
            if record.get("type") == "message" and record["message"].get("role") == "assistant":
                calls.setdefault(record["id"], ("", pi_usage(record["message"]["usage"])))
            if record.get("type") == "compaction":
                calls.setdefault(record["id"], ("", pi_usage(record["usage"])))
            if record.get("type") == "assistant":
                message = record["message"]
                if message.get("model") == "<synthetic>":
                    continue
                calls[message["id"]] = (message.get("model", ""), message["usage"])
    return calls


def output_tokens(run_dir: Path) -> int:
    """Output tokens of every model call in the run's final attempt: main loop, subagents, compaction.
    Claude Code: result.json modelUsage. Codex and pi: the transcript's calls."""
    transcript = run_dir / "transcript"
    if (transcript / ".codex").is_dir() or (transcript / ".pi").is_dir():
        calls = transcript_calls(run_dir)
        if not calls:
            raise ValueError(f"no model calls in transcript: {run_dir.name}")
        total = sum(usage["output_tokens"] for _, usage in calls.values())
        if (transcript / ".codex").is_dir():
            reported = sum(codex_reported_output(path) for path in codex_rollouts(run_dir))
            if total != reported:
                raise ValueError(f"{run_dir.name}: per-response output {total} != rollout total {reported}")
        return total
    model_usage = claude_result(run_dir).get("modelUsage")
    if not model_usage:
        raise ValueError(f"no modelUsage in result.json: {run_dir.name}")
    return sum(usage["outputTokens"] for usage in model_usage.values())


def codex_reported_output(rollout: Path) -> int:
    last = 0
    for record in jsonl(rollout):
        payload = record.get("payload") or {}
        if record.get("type") == "event_msg" and payload.get("type") == "token_count" and payload.get("info"):
            last = payload["info"]["total_token_usage"]["output_tokens"]
    return last


def claude_result(run_dir: Path) -> dict:
    """result.json as Claude Code writes it; a Codex run's result.json is its event stream, so empty."""
    path = run_dir / "result.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text())
    except ValueError:
        return {}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs-root", type=Path, required=True, action="append", help="repeat to cover several experiments")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = []
    for run_json in sorted(path for root in args.runs_root for path in root.glob("*/run.json")):
        run = json.loads(run_json.read_text())
        params = run.get("params") or {}
        if run.get("exit_code") != 0 or run.get("excluded") or params.get("source-language") not in ("python", "javascript"):
            continue
        if params.get("model") not in MODELS:
            continue
        run_dir = run_json.parent
        calls = transcript_calls(run_dir)
        totals = {"input_tokens": 0, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "output_tokens": 0}
        cost = 0.0
        for model, usage in calls.values():
            cost += price(model or params["model"], usage)
            for key in totals:
                totals[key] += usage.get(key, 0)
        result = claude_result(run_dir)
        result_usage = result.get("usage") or {}
        target = "javascript" if params["source-language"] == "python" else "python"
        rows.append(
            {
                "run_id": run_dir.name,
                "model": params.get("model", ""),
                "effort": params.get("effort", ""),
                "direction": f"{params['source-language']}→{target}",
                "api_calls": len(calls),
                "input_tokens": totals["input_tokens"],
                "cache_write_tokens": totals["cache_creation_input_tokens"],
                "cache_read_tokens": totals["cache_read_input_tokens"],
                "output_tokens": totals["output_tokens"],
                "transcript_cost_usd": round(cost, 4),
                "result_cost_usd": "" if result.get("total_cost_usd") is None else round(result["total_cost_usd"], 4),
                "result_total_tokens": sum(result_usage.get(k, 0) for k in totals) if result_usage else "",
                "transcript_total_tokens": sum(totals.values()),
            }
        )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} runs to {args.output}", flush=True)


if __name__ == "__main__":
    main()
