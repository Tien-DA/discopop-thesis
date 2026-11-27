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
from typing import Any

from mcp_server.tools.common.helpers import ToolContext
from mcp_server.tools.core import assess_parallel_region

SOURCE = """#include <stdio.h>

int total(int n) {
    int s = 0;
    for (int i = 0; i < n; i++) {
        s += i;
    }
    return s;
}
"""


class TestAssessCandidateRegions(unittest.TestCase):
    """Without a bounded region, assess returns candidates instead of an error."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = self._tmp.name
        os.makedirs(os.path.join(self.root, "src"))
        with open(os.path.join(self.root, "src", "sum.c"), "w") as f:
            f.write(SOURCE)
        self.ctx = ToolContext(debug=False)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _assess(self, arguments: dict[str, Any]) -> dict[str, Any]:
        payload = {"project_path": self.root, **arguments}
        result = assess_parallel_region.handle(payload, self.ctx)
        data: dict[str, Any] = json.loads(result[0].text)
        return data

    def test_file_alone_lists_functions_in_that_file(self) -> None:
        data = self._assess({"file_path": "src/sum.c"})
        self.assertEqual(data["status"], "needs_region")
        symbols = [item["symbol"] for item in data["candidates"] if item["kind"] == "function"]
        self.assertIn("total", symbols)

    def test_symbol_without_match_says_so(self) -> None:
        data = self._assess({"symbol": "does_not_exist"})
        self.assertEqual(data["status"], "needs_region")
        self.assertIn("does_not_exist", data["message"])
        self.assertEqual(data["candidates"], [])

    def test_no_arguments_still_returns_candidates_not_error(self) -> None:
        data = self._assess({})
        self.assertEqual(data["status"], "needs_region")
        self.assertNotIn("error", data)


if __name__ == "__main__":
    unittest.main()
