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

from mcp_server.tools.common.suggestions import list_suggestions

PATCH = """--- {root}/src/hotspot.cpp\t2026-11-13 00:12:56.000000000 +0100
+++ {root}/src/hotspot.cpp.discopop_patch_generator.temp\t2026-11-13 02:51:05.000000000 +0100
@@ -133,6 +133,7 @@
             continue;
         }

+        #pragma omp parallel for firstprivate(Cap_1,Rx_1)
         for (int i = 0; i < n; i++) {
+        x = 1;
"""


class TestListSuggestions(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = self._tmp.name

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def __write_patch(self, suggestion_id: str, text: str) -> None:
        directory = Path(self.root) / ".discopop" / "patch_generator" / suggestion_id
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "1.patch").write_text(text)

    def test_returns_empty_without_patch_generator(self) -> None:
        self.assertEqual(list_suggestions(self.root), [])

    def test_summarizes_file_line_and_pragma(self) -> None:
        self.__write_patch("3", PATCH.replace("{root}", self.root))
        (summary,) = list_suggestions(self.root)
        self.assertEqual(summary["id"], "3")
        self.assertEqual(summary["file"], "src/hotspot.cpp")
        # hunk starts at 133 with three context lines; the pragma goes before line 136
        self.assertEqual(summary["line"], 136)
        self.assertEqual(summary["pragma"], "#pragma omp parallel for firstprivate(Cap_1,Rx_1)")
        self.assertEqual(summary["added_lines"], 2)

    def test_sorts_numerically_and_skips_non_numeric_dirs(self) -> None:
        for suggestion_id in ["10", "2", "1"]:
            self.__write_patch(suggestion_id, PATCH.replace("{root}", self.root))
        (Path(self.root) / ".discopop" / "patch_generator" / "notes").mkdir()
        ids = [item["id"] for item in list_suggestions(self.root)]
        self.assertEqual(ids, ["1", "2", "10"])

    def test_suggestion_without_pragma_reports_none(self) -> None:
        self.__write_patch("4", "--- a/x.c\n+++ b/x.c\n@@ -5,1 +5,2 @@\n+  y = 2;\n")
        (summary,) = list_suggestions(self.root)
        self.assertIsNone(summary["pragma"])
        self.assertEqual(summary["line"], 5)


if __name__ == "__main__":
    unittest.main()
