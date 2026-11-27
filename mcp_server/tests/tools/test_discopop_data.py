# This file is part of the DiscoPoP software (http://www.discopop.tu-darmstadt.de)
#
# Copyright (c) 2020, Technische Universitaet Darmstadt, Germany
#
# This software may be modified and distributed under the terms of
# the 3-Clause BSD License.  See the LICENSE file in the package base
# directory for details.

import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

from mcp_server.tools.common import discopop_data
from mcp_server.tools.common.helpers import ToolContext


class TestProjectFile(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "src").mkdir()
        (self.root / "src" / "a.c").write_text("int main(){}\n")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_path_inside_project_is_made_relative(self) -> None:
        self.assertEqual(discopop_data.project_file(str(self.root), self.root / "src" / "a.c"), "src/a.c")

    def test_path_from_copied_workspace_is_mapped_by_suffix(self) -> None:
        foreign = Path("/elsewhere/full_discopop/workspace/src/a.c")
        self.assertEqual(discopop_data.project_file(str(self.root), foreign), "src/a.c")


class TestFileMappingKeepsMissingPaths(unittest.TestCase):
    def test_paths_of_another_workspace_stay_in_the_mapping(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / ".discopop").mkdir()
            (Path(tmp) / ".discopop" / "FileMapping.txt").write_text("1\t/gone/workspace/src/a.c\n")
            mapping = ToolContext(debug=False).get_file_mapping(tmp)
            self.assertEqual(mapping, {1: Path("/gone/workspace/src/a.c")})


class TestPatternDetails(unittest.TestCase):
    def test_enriches_suggestion_with_explorer_pattern(self) -> None:
        var = lambda name, op=None: SimpleNamespace(name=name, operation=op)  # noqa: E731
        pattern = SimpleNamespace(
            pattern_id="0",
            start_line="1:12",
            private=[var("t")],
            first_private=[],
            last_private=[],
            shared=[var("a")],
            reduction=[var("sum", "+")],
            collapse_level=2,
            iterations_count=100,
        )
        detection = SimpleNamespace(patterns=SimpleNamespace(do_all=[], reduction=[pattern]))
        ctx = ToolContext(debug=False)
        with (
            mock.patch.object(ctx, "get_detection_result", return_value=detection),
            mock.patch.object(ctx, "get_file_mapping", return_value={1: Path("/p/src/k.c")}),
        ):
            summaries: list[dict[str, Any]] = [{"id": "0", "file": "src/k.c", "line": 12}]
            discopop_data.enrich_suggestions("/p", ctx, summaries)
        (summary,) = summaries
        self.assertEqual(summary["pattern_type"], "reduction")
        self.assertEqual(summary["reduction"], ["+:sum"])
        self.assertEqual(summary["private"], ["t"])
        self.assertEqual(summary["collapse_level"], 2)
        self.assertEqual(summary["iterations_count"], 100)
        self.assertNotIn("loop", summary)  # same location as the suggestion itself


class TestHotspots(unittest.TestCase):
    def test_lists_hot_regions_by_runtime_ratio_without_cold_ones(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / ".discopop" / "hotspot_detection"
            directory.mkdir(parents=True)
            regions = [
                {"typ": "loop", "name": "a", "fid": 1, "lineNum": 5, "hotness": "MAYBE", "ratio": 0.2},
                {"typ": "loop", "name": "b", "fid": 1, "lineNum": 9, "hotness": "YES", "ratio": 0.7},
                {"typ": "func", "name": "c", "fid": 1, "lineNum": 1, "hotness": "NO", "ratio": 0.9},
            ]
            # the analyzer leaves the closing brace out; the reader tolerates that
            (directory / "Hotspots.json").write_text('{"code_regions": ' + json.dumps(regions) + "\n")
            ctx = ToolContext(debug=False)
            with mock.patch.object(ctx, "get_file_mapping", return_value={1: Path(tmp) / "k.c"}):
                result = discopop_data.hotspots(tmp, ctx)
        self.assertEqual([item["name"] for item in result], ["b", "a"])
        self.assertEqual(result[0]["file"], "k.c")
        self.assertEqual(result[0]["runtime_ratio"], 0.7)

    def test_no_hotspot_file_gives_empty_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(discopop_data.hotspots(tmp, ToolContext(debug=False)), [])


if __name__ == "__main__":
    unittest.main()
