"""Run the abstraction planner on every problem in the benchmark suite."""

import json
import subprocess
import sys
import time
from pathlib import Path

from benchmarks.suite import BENCHMARKS_DIR, SUITE

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = PROJECT_ROOT / "benchmark-results"


def find_domain(problem):
    """Find the domain file using the naming conventions in downward-benchmarks."""
    candidates = (
        "domain.pddl",
        f"{problem.stem}-domain{problem.suffix}",
        f"{problem.name[:3]}-domain.pddl",
        f"domain_{problem.name}",
        f"domain-{problem.name}",
    )
    for name in candidates:
        domain = problem.parent / name
        if domain.is_file():
            return domain
    raise FileNotFoundError(f"No domain file found for {problem}")


def benchmark_tasks(benchmarks_dir=BENCHMARKS_DIR, suite=SUITE):
    for domain_name in suite:
        directory = Path(benchmarks_dir) / domain_name
        for problem in sorted(directory.glob("*.pddl")):
            if "domain" not in problem.name:
                yield domain_name, find_domain(problem), problem


def planner_command(domain, problem):
    return [sys.executable, "-m", "scripts.planner", "abstract", "--problem", str(problem), "--domain", str(domain)]


def run_task(domain_name, domain, problem, results_dir=RESULTS_DIR):
    result_file = Path(results_dir) / domain_name / f"{problem.stem}.json"
    if result_file.exists():
        return None

    started = time.perf_counter()
    completed = subprocess.run(
        planner_command(domain, problem),
        cwd=PROJECT_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    result = {
        "domain": domain_name,
        "problem": problem.name,
        "return_code": completed.returncode,
        "wall_time_seconds": time.perf_counter() - started,
        "output": completed.stdout,
    }

    result_file.parent.mkdir(parents=True, exist_ok=True)
    temporary = result_file.with_suffix(".tmp")
    temporary.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    temporary.replace(result_file)
    return result


def main():
    tasks = list(benchmark_tasks())
    remaining = sum(not (RESULTS_DIR / name / f"{problem.stem}.json").exists() for name, _, problem in tasks)
    print(f"Running {remaining} of {len(tasks)} benchmarks")

    try:
        for index, (domain_name, domain, problem) in enumerate(tasks, 1):
            result = run_task(domain_name, domain, problem)
            if result is not None:
                print(f"[{index}/{len(tasks)}] {domain_name}/{problem.name}: {result['return_code']}", flush=True)
    except KeyboardInterrupt:
        print("\nInterrupted. Run the same command to resume.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
