"""Run N independent single-shot trials per model and task, resuming from results/trials.json.

Needs the provider's API key in the environment. Usage: python scripts/trials.py --harbor PATH [--budget SECONDS]
"""
import argparse
import json
import os
import pathlib
import subprocess
import time

MODELS = ["groq/openai/gpt-oss-120b", "groq/openai/gpt-oss-20b"]
TASKS = ["webhook-ledger", "usage-report"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--harbor", default="harbor")
    parser.add_argument("--n", type=int, default=5)
    parser.add_argument("--budget", type=float, default=float("inf"))
    args = parser.parse_args()
    deadline = time.time() + args.budget
    out = pathlib.Path("results/trials.json")
    runs = json.loads(out.read_text()) if out.exists() else []
    done = {(r["model"], r["task"], r["trial"]) for r in runs if r["reward"] is not None}

    for trial in range(1, args.n + 1):
        for model in MODELS:
            for task in TASKS:
                if (model, task, trial) in done:
                    continue
                if time.time() > deadline:
                    print(f"budget reached, {len(done)} scored")
                    return
                name = f"ss-{model.split('/')[-1]}-{task}-{trial}-{int(time.time())}"
                subprocess.run(
                    [args.harbor, "run", "-p", f"tasks/{task}", "-a", "agents.single_shot:SingleShot", "-m", model,
                     "-o", "jobs", "--job-name", name, "-y", "-q"],
                    env={**os.environ, "PYTHONUTF8": "1", "PYTHONPATH": "."}, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, timeout=500,
                )
                folder = next(p for p in pathlib.Path("jobs", name).iterdir() if p.is_dir())
                error = folder / "exception.txt"
                reward = folder / "verifier" / "reward.txt"
                scored = reward.exists() and not error.exists()
                run = {"model": model, "task": task, "trial": trial,
                       "reward": float(reward.read_text()) if scored else None,
                       "error": None if scored else (error.read_text(errors="ignore").strip().splitlines()[-1][:200]
                                                     if error.exists() else "no reward")}
                runs = [r for r in runs if (r["model"], r["task"], r["trial"]) != (model, task, trial)] + [run]
                out.write_text(json.dumps(runs, indent=1))
                if scored:
                    done.add((model, task, trial))
                print(f"{model.split('/')[-1]:14} {task:16} #{trial} reward={run['reward']} {run['error'] or ''}",
                      flush=True)
    print(f"finished, {len(done)} scored")


if __name__ == "__main__":
    main()
