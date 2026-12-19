"""Repeat the five queries using both runners and optionally real Gemini.
Offline results measure control flow, not LLM quality. Cloud outputs require review.
"""
import argparse
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cloud", action="store_true")
    opts = parser.parse_args()
    mode = "cloud" if opts.cloud else "offline"
    out = ROOT / "evidence" / mode
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for q in json.loads((ROOT / "experiments.json").read_text(encoding="utf-8")):
        for system in ("oneshot", "manual", "adk"):
            row = {"id": q["id"], "query": q["goal"], "system": system}
            if system == "oneshot" and not opts.cloud:
                rows.append(row | {"status": "NOT_RUN", "reason": "Gemini API key required"})
                continue
            folder = ROOT / ("adk-agent" if system == "adk" else "manual-agent")
            trace = out / f"{q['id']}_{system}.json"
            cmd = ["uv", "run", "python", "run_agent.py" if system == "adk" else "main.py",
                   q["goal"], "--trace", str(trace)]
            if system == "adk" and not opts.cloud:
                cmd += ["--offline", "--methods", *q["methods"]]
            elif system != "adk":
                cmd += ["--mode", "oneshot" if system == "oneshot" else
                        "agent" if opts.cloud else "offline"]
                if not opts.cloud:
                    cmd += ["--methods", *q["methods"]]
            proc = subprocess.run(cmd, cwd=folder, capture_output=True, text=True)
            if proc.returncode or not trace.exists():
                rows.append(row | {"status": "ERROR", "exit_code": proc.returncode})
                continue
            r = json.loads(trace.read_text(encoding="utf-8"))
            s = r.get("state", {})
            row |= {"status": s.get("status", "FINISHED"),
                    "answer": s.get("answer", r.get("answer")),
                    "actions": s.get("actions", r.get("actions")),
                    "decision_calls": s.get("llm_calls", r.get("decision_calls", r.get("llm_calls"))),
                    "actual_llm_calls": 0 if not opts.cloud else s.get(
                        "llm_calls", r.get("actual_llm_calls", r.get("llm_calls"))),
                    "elapsed_s": r["elapsed_s"],
                    "trace": str(trace.relative_to(ROOT)),
                    "correctness": None, "grounded": None, "hallucination": None}
            rows.append(row)
    (out / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2),
                                     encoding="utf-8")
    print(json.dumps(rows, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
