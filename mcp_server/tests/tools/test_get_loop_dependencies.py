# This file is part of the DiscoPoP software (http://www.discopop.tu-darmstadt.de)
#
# Copyright (c) 2020, Technische Universitaet Darmstadt, Germany
#
# This software may be modified and distributed under the terms of
# the 3-Clause BSD License.  See the LICENSE file in the package base
# directory for details.

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Optional
from unittest import mock

from discopop_explorer.enums.EdgeType import EdgeType

from mcp_server.tools.common.helpers import ToolContext
from mcp_server.tools.core import get_loop_dependencies


def _loop(start: int, end: int) -> Any:
    return SimpleNamespace(
        file_id=1, start_line=start, end_line=end, loop_iterations=10, start_position=lambda: f"1:{start}"
    )


def _dep(dtype: str, var: str, source: int, sink: int, inter: Optional[list[str]] = None) -> Any:
    return SimpleNamespace(
        etype=EdgeType.DATA,
        dtype=SimpleNamespace(name=dtype),
        var_name=var,
        source_line=f"1:{source}",
        sink_line=f"1:{sink}",
        intra_iteration=False,
        metadata_inter_iteration_dep=inter,
    )


class _Graph:
    def __init__(self, deps: list[Any]) -> None:
        self.deps = deps

    def edges(self, data: str) -> list[tuple[str, str, Any]]:
        return [("a", "b", dep) for dep in self.deps]


class TestGetLoopDependencies(unittest.TestCase):
    """Durbin-like nest: outer 10-20 carries alpha; inner 12-13 carries sum; inner 15-16 reads y of the outer."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "src").mkdir()
        (self.root / "src" / "k.c").write_text("\n" * 30)
        self.ctx = ToolContext(debug=False)
        self.loops = [_loop(10, 20), _loop(12, 13), _loop(15, 16)]
        deps = [
            _dep("RAW", "k", 10, 10),  # induction variable of the outer loop
            _dep("RAW", "alpha", 14, 11),  # written after it is read: carried by the outer loop
            _dep("RAW", "sum", 13, 13),  # recurrence confined to the inner loop 12-13
            _dep("RAW", "y", 16, 16),  # carried by 15-16 or by the outer loop
            _dep("WAR", "t", 11, 14),
            _dep("INIT", "z", 11, 11),
        ]
        detection = SimpleNamespace(
            pet=SimpleNamespace(g=_Graph(deps)), patterns=SimpleNamespace(do_all=[], reduction=[])
        )
        for target, value in (
            ("get_detection_result", detection),
            ("get_file_mapping", {1: self.root / "src" / "k.c"}),
        ):
            patcher = mock.patch.object(self.ctx, target, return_value=value)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = mock.patch.object(get_loop_dependencies, "_loops", return_value=self.loops)
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _call(self, **arguments: Any) -> dict[str, Any]:
        payload = {"project_path": str(self.root), "file_path": "src/k.c", **arguments}
        data: dict[str, Any] = json.loads(get_loop_dependencies.handle(payload, self.ctx)[0].text)
        return data

    def test_without_line_lists_profiled_loops(self) -> None:
        data = self._call()
        self.assertEqual(data["status"], "needs_loop")
        self.assertEqual([item["lines"] for item in data["loops"]], [[10, 20], [12, 13], [15, 16]])

    def test_outer_loop_reports_its_carried_variable_only(self) -> None:
        data = self._call(line=10)
        self.assertEqual(data["loop_carried_variables"], ["alpha"])
        self.assertEqual(data["possibly_loop_carried_variables"], [])
        sum_entry = next(item for item in data["variables"] if item["variable"] == "sum")
        self.assertEqual(sum_entry["carried_by_inner_loops"], [[12, 13]])
        self.assertNotIn("z", [item["variable"] for item in data["variables"]])
        self.assertEqual(data["dependency_basis"], "dependency_line_order")

    def test_inner_loop_marks_ambiguous_dependency_as_possible(self) -> None:
        data = self._call(line=15)
        self.assertEqual(data["loop"]["lines"], [15, 16])
        self.assertEqual(data["loop_carried_variables"], [])
        self.assertEqual(data["possibly_loop_carried_variables"], ["y"])

    def test_discopop_metadata_takes_precedence(self) -> None:
        detection = self.ctx.get_detection_result(str(self.root))
        assert detection is not None
        detection.pet.g.deps[:] = [_dep("RAW", "y", 16, 16, inter=["1:15"])]
        data = self._call(line=15)
        self.assertEqual(data["dependency_basis"], "discopop_metadata")
        self.assertEqual(data["loop_carried_variables"], ["y"])

    def test_unprofiled_file_is_an_error(self) -> None:
        data = self._call(file_path="src/other.c")
        self.assertEqual(data["status"], "error")


if __name__ == "__main__":
    unittest.main()
