import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.collect_benchmarks import collect
from scripts.run_benchmarks import benchmark_tasks, planner_command, run_task


class BenchmarkTests(unittest.TestCase):
    def test_discovers_problem_and_its_domain(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            benchmark = root / "example"
            benchmark.mkdir()
            domain = benchmark / "domain.pddl"
            problem = benchmark / "p01.pddl"
            domain.touch()
            problem.touch()

            self.assertEqual(list(benchmark_tasks(root, ["example"])), [("example", domain, problem)])

    def test_planner_gets_only_the_problem_and_domain(self):
        command = planner_command(Path("domain.pddl"), Path("problem.pddl"))

        self.assertEqual(
            command[1:], ["-m", "scripts.planner", "abstract", "--problem", "problem.pddl", "--domain", "domain.pddl"]
        )

    def test_existing_result_is_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            result = Path(directory) / "example" / "p01.json"
            result.parent.mkdir()
            result.touch()

            with patch("scripts.run_benchmarks.subprocess.run") as run:
                self.assertIsNone(run_task("example", Path("domain.pddl"), Path("p01.pddl"), directory))
                run.assert_not_called()

    def test_run_and_collect(self):
        output = "Horizon: 4\nPlan found: yes\nRefinement iterations: 1\nDecrements: 2\nTotal time: 1.250s\n"
        completed = subprocess.CompletedProcess([], 0, stdout=output)
        with (
            tempfile.TemporaryDirectory() as directory,
            patch("scripts.run_benchmarks.subprocess.run", return_value=completed),
        ):
            run_task("example", Path("domain.pddl"), Path("p01.pddl"), directory)
            rows = collect(directory)
            stored = json.loads((Path(directory) / "example" / "p01.json").read_text())

        self.assertEqual(stored["return_code"], 0)
        self.assertEqual(rows[0]["horizon"], 4)
        self.assertEqual(rows[0]["decrements"], 2)
        self.assertEqual(rows[0]["planner_time_seconds"], 1.25)


if __name__ == "__main__":
    unittest.main()
