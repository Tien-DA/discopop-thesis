# This file is part of the DiscoPoP software (http://www.discopop.tu-darmstadt.de)
#
# Copyright (c) 2020, Technische Universitaet Darmstadt, Germany
#
# This software may be modified and distributed under the terms of
# the 3-Clause BSD License.  See the LICENSE file in the package base
# directory for details.
"""Summaries of the parallelization suggestions stored under `.discopop/patch_generator`.

Each suggestion is a numbered directory holding one unified diff. Agents need the
id, location and pragma of each suggestion to choose one, so the summary is read
from those diffs directly instead of leaving the agent to open them.
"""

from pathlib import Path
from typing import Any, Optional

from mcp_server.tools.common.analysis_support import relative

# Upper bound on how many suggestions a single response lists in full.
MAX_LISTED_SUGGESTIONS = 20


def _summarize_patch(project_path: str, suggestion_id: str, patch_file: Path) -> dict[str, Any]:
    """Reduce one unified diff to its target file, first line, and OpenMP pragma."""
    files: list[str] = []
    first_line: int | None = None
    pragmas: list[str] = []
    added = 0
    try:
        text = patch_file.read_text(errors="replace")
    except OSError:
        text = ""
    # Original-file line of the next hunk line; the hunk header gives the first one,
    # but it includes leading context lines, so the change itself starts later.
    old_line: Optional[int] = None
    for raw in text.splitlines():
        if raw.startswith("--- ") and not files:
            original = raw[4:].split("\t")[0].strip()
            files.append(relative(project_path, Path(original)))
        elif raw.startswith("@@ "):
            # "@@ -133,6 +133,7 @@"
            try:
                old_line = int(raw.split()[1].lstrip("-").split(",")[0])
            except (IndexError, ValueError):
                old_line = None
        elif raw.startswith("+") and not raw.startswith("+++"):
            if first_line is None:
                # an inserted line goes before the original line old_line
                first_line = old_line
            added += 1
            body = raw[1:].strip()
            if body.startswith("#pragma omp") and len(pragmas) < 3:
                pragmas.append(body)
        elif old_line is not None and (raw.startswith(" ") or raw.startswith("-") or raw == ""):
            if first_line is None and raw.startswith("-"):
                first_line = old_line
            old_line += 1
    return {
        "id": suggestion_id,
        "file": files[0] if files else None,
        "line": first_line,
        "pragma": pragmas[0] if pragmas else None,
        "added_lines": added,
    }


def list_suggestions(project_path: str) -> list[dict[str, Any]]:
    """Every suggestion found in `.discopop/patch_generator`, sorted by numeric id."""
    patch_gen_dir = Path(project_path) / ".discopop" / "patch_generator"
    if not patch_gen_dir.is_dir():
        return []
    summaries: list[dict[str, Any]] = []
    for entry in sorted(patch_gen_dir.iterdir(), key=lambda p: int(p.name) if p.name.isdigit() else -1):
        if not (entry.is_dir() and entry.name.isdigit()):
            continue
        patch_files = sorted(entry.glob("*.patch"))
        if not patch_files:
            continue
        summaries.append(_summarize_patch(project_path, entry.name, patch_files[0]))
    return summaries
