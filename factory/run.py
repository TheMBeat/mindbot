"""Local sequential factory runner; uses the authenticated Codex CLI."""
import argparse
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

def run(args, **kw):
    return subprocess.run(args, cwd=ROOT, **kw)

def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

def passed(task):
    path = "factory/evidence/" + task["id"] + ".md"
    result = run(["git", "show", "HEAD:" + path], capture_output=True, text=True)
    return result.returncode == 0 and result.stdout.splitlines()[:1] == ["PASS"]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--max-tasks", type=int, default=1)
    parser.add_argument("--attempts", type=int, default=2)
    args = parser.parse_args()
    if args.max_tasks < 1 or args.attempts < 1:
        parser.error("limits must be positive")
    tasks = json.loads((ROOT / "factory/tasks.json").read_text())
    pending = [task for task in tasks if not passed(task)]
    if args.dry_run:
        for task in pending:
            print(task["id"], task["title"])
        return 0
    branch = git("branch", "--show-current")
    if branch != "v2/factory" and not branch.startswith("v2/factory/"):
        raise SystemExit("Use a dedicated v2/factory branch.")
    if git("status", "--porcelain"):
        raise SystemExit("A clean working tree is required to start.")
    for task in pending[:args.max_tasks]:
        evidence = ROOT / "factory/evidence" / (task["id"] + ".md")
        baseline = git("rev-parse", "HEAD")
        for attempt in range(args.attempts):
            prompt = (
                "Read AGENTS.md and factory/PLAN.md. Implement only this task: "
                + json.dumps(task)
                + ". Run all acceptance checks and write factory/evidence/"
                + task["id"] + ".md with first line PASS only if all criteria are met. "
                + "Otherwise write BLOCKED. Do not commit, push or edit factory control files. "
                + "Attempt " + str(attempt + 1) + "; inspect previous failures if present."
            )
            result = run(["codex", "exec", prompt])
            if git("rev-parse", "HEAD") != baseline:
                raise SystemExit("Unexpected commit; manual inspection required.")
            if git("diff", "HEAD", "--", "factory/run.py", "factory/tasks.json", "factory/PLAN.md", "AGENTS.md", "factory/README.md"):
                raise SystemExit("Factory controls changed; manual inspection required.")
            gate = run(task["gate"]) if result.returncode == 0 else None
            if (gate is not None and gate.returncode == 0 and evidence.is_file()
                    and evidence.read_text().splitlines()[:1] == ["PASS"]):
                # Full-suite gate also protects earlier milestones.
                if run([sys.executable, "-m", "pytest", "-q"]).returncode != 0:
                    continue
                run(["git", "add", "-A"], check=True)
                run(["git", "commit", "-m", "factory: " + task["id"] + " " + task["title"]], check=True)
                break
        else:
            print("BLOCKED:", task["id"], "— inspect retained changes.")
            return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
