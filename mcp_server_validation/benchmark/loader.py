from __future__ import annotations

import json
from pathlib import Path

from benchmark.case import BenchmarkCase


class BenchmarkLoader:
    REQUIRED_FILE = (
        "benchmark.json",
    )

    def __init__(self, workspace_root: Path):
        self.workspace_root = workspace_root

    def load_cases(self) -> list[BenchmarkCase]:
        if not self.workspace_root.exists():
            raise FileNotFoundError(
                f"Workspace directory does not exist: "
                f"{self.workspace_root}"
            )

        cases: list[BenchmarkCase] = []

        benchmark_files = sorted(
            self.workspace_root.rglob("benchmark.json")
        )

        for benchmark_file in benchmark_files:
            task_path = benchmark_file.parent

            # The directory directly containing benchmark.json
            # is the actual benchmark task. The first directory below
            # the workspace root is the task family (repository); any
            # directories in between group tasks into categories, e.g.
            # openmp_data_race_repair/Y3_missing_synchronization/DRB106-...
            relative_parts = task_path.relative_to(self.workspace_root).parts
            if len(relative_parts) > 1:
                repository_path = self.workspace_root / relative_parts[0]
                category = "/".join(relative_parts[1:-1])
            else:
                repository_path = task_path.parent
                category = ""

            case = self._load_case(
                index=len(cases) + 1,
                repository_path=repository_path,
                task_path=task_path,
                category=category,
            )

            cases.append(case)

        return cases

    def _has_required_file(self, task_path: Path) -> bool:
        return all(
            (task_path / filename).is_file()
            for filename in self.REQUIRED_FILE
        )

    def _is_valid_task(self, task_path: Path) -> bool:
        missing = [
            filename
            for filename in self.REQUIRED_FILE
            if not (task_path / filename).is_file()
        ]

        if missing:
            print(
                f"[Loader] Skipping invalid task: "
                f"{task_path}"
            )
            print(
                f"[Loader] Missing: {', '.join(missing)}"
            )
            return False

        return True

    def _load_case(
        self,
        index: int,
        repository_path: Path,
        task_path: Path,
        category: str = "",
    ) -> BenchmarkCase:
        """
        Load benchmark metadata from benchmark.json.
        """

        benchmark_file = task_path / "benchmark.json"

        try:
            with benchmark_file.open(
                "r",
                encoding="utf-8",
            ) as file:
                data = json.load(file)

        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Invalid JSON in {benchmark_file}: {exc}"
            ) from exc

        name = (
            task_path.name
            if task_path != repository_path
            else "default"
        )

        return BenchmarkCase(
            index=index,
            repository=repository_path.name,
            category=category,
            name=name,
            workspace=task_path,
            task=data["task"],
            build_command=data["build_command"],
            test_command=data["test_command"],
            profiling_command=data.get("profiling_command"),
            language=str(data.get("language", "")),
            validator=data.get("validator"),
            performance_command=data.get("performance_command"),
            profiling_timeout_seconds=data.get("profiling_timeout_seconds"),
        )
