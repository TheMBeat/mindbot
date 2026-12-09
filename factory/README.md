# Run the factory
Prerequisites: local Git checkout, Python 3, authenticated Codex CLI supporting codex exec, pytest in the active environment. Install dependencies in an isolated environment as needed. Start on v2/factory, with a clean checkout.

    python factory/run.py --dry-run
    python factory/run.py --max-tasks 1
    python factory/run.py --max-tasks 7

The runner uses the default Codex sandbox/approval settings; no bypass flags. Run in a trusted checkout. Inspect local commits and evidence before manually pushing. If a task fails, inspect the working tree, fix the problem and commit or stash your recovery changes before resuming. Progress is inferred from committed PASS evidence, not an external service. No background daemon or paid API required beyond your configured Codex CLI. The runner is a starter orchestration tool, not a fully validated CI system. 
