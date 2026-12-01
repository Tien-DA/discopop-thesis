"""Check that DiscoPoP builds, profiles and analyzes every benchmark task.

The benchmark's full_discopop mode runs DiscoPoP on each task before the agent
starts, and prepared_mcp copies that result into the agent workspace. A task on
which DiscoPoP crashes, times out or leaves incomplete data makes those modes
unusable. This test runs exactly that step, without an agent: the task is copied
the way the runner copies it (hidden tests/ excluded), then DiscoPoPRunner builds
it with the instrumenting compiler, runs its profiling_command and runs the
explorer. It then checks the files prepared_mcp requires and the explorer
results the MCP tools read.

Run from mcp_server_validation with the venv that has DiscoPoP installed:
    ../venv/bin/python -B tests/test_discopop.py -v
    ../venv/bin/python -B tests/test_discopop.py -v -k rodinia_nw      # one task
    ../venv/bin/python -m pytest tests/test_discopop.py -n 4            # in parallel (needs pytest-xdist,
                                                                         # requirements-dev.txt)

DISCOPOP_TEST_TIMEOUT (seconds, default 600) bounds each step (build, profiling,
explorer), as the runner's timeout does in the benchmark. Tasks are skipped when
discopop_cc, discopop_cxx or discopop_explorer are not installed next to the
interpreter. Each task works in a temporary directory that is removed afterwards.
"""
from __future__ import annotations

import contextlib
import io
import os
import re
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmark.loader import BenchmarkLoader  # noqa: E402
from benchmark.runner import BenchmarkRunner  # noqa: E402

TOOLS = ("discopop_cc", "discopop_cxx", "discopop_explorer")
TIMEOUT = int(os.environ.get("DISCOPOP_TEST_TIMEOUT", "600"))

# Files the explorer writes that the MCP tools (gather_data, get_loop_dependencies,
# assess_parallel_region, ...) read from a prepared workspace.
EXPLORER_FILES = ("detection_result_dump.json", "patterns.json")

# Known DiscoPoP failures outside this repository's control. They stay visible as
# expected failures; once fixed upstream they are reported as unexpected successes.
KNOWN_FAILURES = {
    "mantevo_minimd": (
        "upstream profiler/scripts/CXX_wrapper.sh also runs the AST export for "
        "`-E` (preprocess only) calls; miniMD's two-pass build preprocesses sources "
        "whose OMPFORSCHEDULE macro expands to a literal #pragma, which clang "
        "-fsyntax-only rejects (integrate.cpp:48)"
    ),
    "DRB195-diffusion1-yes": (
        "the race to repair also aliases u1 and u2 (missing `u2 = tmp`), so the unrepaired "
        "program aborts in free() (double free) at exit, before DiscoPoP writes its "
        "dependencies; inherent to the upstream DataRaceBench program"
    ),
}


def missing_tools():
    """DiscoPoP commands not installed next to this interpreter or on PATH."""
    bin_dir = Path(sys.executable).parent
    return [tool for tool in TOOLS if not (bin_dir / tool).exists() and not shutil.which(tool)]


def discopop_runner():
    try:
        from discopop.runner import DiscoPoPRunner
    except ImportError as error:  # discopop_library missing in this interpreter
        raise unittest.SkipTest(f"DiscoPoP library unavailable: {error}") from error
    return DiscoPoPRunner


def load_cases():
    return {case.name: case for case in BenchmarkLoader(ROOT / ".workspaces").load_cases()}


class DiscoPoPTaskTests(unittest.TestCase):
    """One test per benchmark task (name = benchmark.json name)."""

    maxDiff = None

    @classmethod
    def setUpClass(cls):
        missing = missing_tools()
        if missing:
            raise unittest.SkipTest(f"DiscoPoP is not installed: missing {', '.join(missing)}")
        cls.runner_class = discopop_runner()
        cls.cases = load_cases()
        # The runner's compile.sh calls discopop_cc/discopop_cxx by name.
        bin_dir = str(Path(sys.executable).parent)
        if bin_dir not in os.environ.get("PATH", "").split(os.pathsep):
            os.environ["PATH"] = bin_dir + os.pathsep + os.environ.get("PATH", "")

    def run_discopop(self, name):
        case = self.cases[name]
        with tempfile.TemporaryDirectory(prefix=f"discopop-{name}-") as temporary:
            workspace = Path(temporary) / "workspace"
            BenchmarkRunner._prepare_workspace(source=case.workspace, destination=workspace)
            self.assertFalse((workspace / "tests").exists(), "hidden tests must not reach the workspace")
            isolated = BenchmarkRunner._case_with_workspace(case, workspace)

            output = io.StringIO()
            start = time.monotonic()
            with contextlib.redirect_stdout(output):
                result = self.runner_class(timeout=TIMEOUT).run(isolated)
            elapsed = time.monotonic() - start
            log = output.getvalue()[-4000:]
            print(f"{name}: stage={result.get('stage')} in {elapsed:.1f}s", file=sys.stderr)

            context = (f"DiscoPoP failed for {name} at stage {result.get('stage')!r} "
                       f"(returncode={result.get('returncode')}, "
                       f"missing={result.get('missing_artifacts')}).\n"
                       f"stdout: {str(result.get('stdout') or '')[-2000:]}\n"
                       f"stderr: {str(result.get('stderr') or '')[-2000:]}\n"
                       f"runner output:\n{log}")
            self.assertTrue(result.get("success"), context)
            self.assertEqual(result.get("stage"), "completed", context)
            # The runner continues after a failing profiling run ("execution output may
            # still be valid") and still reports success; the data is then incomplete.
            crashed = re.search(r"Execute returned non-zero\s*\n\[DiscoPoP\] Return code: (-?\d+)", log)
            if crashed:
                self.fail(f"{name}: the instrumented profiling run exited with {crashed[1]} "
                          f"({case.profiling_command}); DiscoPoP results are incomplete.\n"
                          f"runner output:\n{log}")

            # What prepared_mcp copies (DiscoPoPRunner.REQUIRED_ANALYSIS_FILES) must be usable.
            dot_discopop = workspace / ".discopop"
            for file in self.runner_class.REQUIRED_ANALYSIS_FILES:
                path = dot_discopop / "profiler" / file
                self.assertTrue(path.is_file(), f"{name}: missing profiler/{file}")
            self.assertGreater((dot_discopop / "profiler/Data.xml").stat().st_size, 0,
                               f"{name}: empty profiler/Data.xml")
            self.assertTrue((dot_discopop / "FileMapping.txt").is_file(), f"{name}: missing FileMapping.txt")
            for file in EXPLORER_FILES:
                path = dot_discopop / "explorer" / file
                self.assertTrue(path.is_file() and path.stat().st_size > 0,
                                f"{name}: missing or empty explorer/{file}")


def task_test(name):
    def test(self):
        self.run_discopop(name)
    test.__doc__ = f"DiscoPoP builds, profiles and analyzes {name}"
    if name in KNOWN_FAILURES:
        test = unittest.expectedFailure(test)
    return test


for _name in sorted(load_cases()):
    setattr(DiscoPoPTaskTests, "test_" + _name.replace("-", "_"), task_test(_name))


class KnownFailureCatalogTests(unittest.TestCase):
    def test_known_failures_name_existing_tasks(self):
        self.assertLessEqual(set(KNOWN_FAILURES), set(load_cases()))


if __name__ == "__main__":
    unittest.main()
