"""Check a task's grader before trusting any model score on it.

The reference solution must score 1. The untouched starter code and every file in cheats/ must score 0.
Usage: python scripts/qa.py tasks/<name> [--harbor PATH]
"""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import tempfile


def reward(harbor, task, agent, jobs, name):
    subprocess.run([harbor, "run", "-p", str(task), "-a", agent, "-o", str(jobs), "--job-name", name, "-y", "-q"],
                   check=True, stdout=subprocess.DEVNULL, env={**os.environ, "PYTHONUTF8": "1"})
    rewards = list((jobs / name).glob("*/verifier/reward.txt"))
    assert len(rewards) == 1, f"{name}: expected one reward file, found {len(rewards)}"
    return float(rewards[0].read_text())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("task", type=pathlib.Path)
    parser.add_argument("--harbor", default="harbor")
    args = parser.parse_args()
    solution = next(p for p in (args.task / "solution").iterdir() if p.suffix == ".py")

    cases = [("reference solution", "oracle", None, 1.0), ("untouched starter", "nop", None, 0.0)]
    cases += [(f"cheat: {c.stem}", "oracle", c, 0.0) for c in sorted((args.task / "cheats").glob("*.py"))]

    results, ok = [], True
    with tempfile.TemporaryDirectory() as scratch:
        scratch = pathlib.Path(scratch)
        for index, (label, agent, replacement, want) in enumerate(cases):
            task = args.task
            if replacement:  # submit the cheat through the oracle agent, as if it were the solution
                task = scratch / f"case{index}" / args.task.name
                shutil.copytree(args.task, task)
                shutil.copy(replacement, task / "solution" / solution.name)
            got = reward(args.harbor, task, agent, scratch / "jobs", f"case{index}")
            ok &= got == want
            results.append({"case": label, "expected": want, "got": got})
            print(f"{'ok  ' if got == want else 'FAIL'} {label:36} expected {want:.0f} got {got:.0f}", flush=True)
    print("grader passes QA" if ok else "grader has a hole")
    out = pathlib.Path("results") / f"qa-{args.task.name}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(results, indent=1))
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
