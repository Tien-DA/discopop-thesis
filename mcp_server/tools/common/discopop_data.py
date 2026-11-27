# This file is part of the DiscoPoP software (http://www.discopop.tu-darmstadt.de)
#
# Copyright (c) 2020, Technische Universitaet Darmstadt, Germany
#
# This software may be modified and distributed under the terms of
# the 3-Clause BSD License.  See the LICENSE file in the package base
# directory for details.
"""Read-only views of data DiscoPoP has already computed for a project.

Everything here reads analysis results (the explorer's detection result and the
hotspot analyzer's Hotspots.json); nothing runs the program or the profiler.
"""

import json
import logging
from pathlib import Path
from typing import Any, Optional

from mcp_server.tools.common.helpers import ToolContext

logger = logging.getLogger("discopop-mcp")

# Hotspot regions listed in a gather_data result.
MAX_LISTED_HOTSPOTS = 10


def split_line_id(line_id: Any) -> Optional[tuple[int, int]]:
    """Parse a DiscoPoP LineID ("<file id>:<line>") into integers."""
    try:
        file_id, line = str(line_id).split(":", 1)
        return int(file_id), int(line)
    except (TypeError, ValueError):
        return None


def project_file(project_path: str, mapped: Path) -> str:
    """A FileMapping path relative to the project.

    FileMapping stores absolute paths from the run that profiled the project. When
    `.discopop` was copied from another workspace, those paths point there, so the
    longest path suffix that exists under this project is used instead.
    """
    root = Path(project_path).resolve()
    try:
        return str(Path(mapped).resolve().relative_to(root))
    except ValueError:
        pass
    parts = Path(mapped).parts
    for index in range(1, len(parts)):
        candidate = root.joinpath(*parts[index:])
        if candidate.exists():
            return str(candidate.relative_to(root))
    return str(mapped)


def location(project_path: str, ctx: ToolContext, line_id: Any) -> dict[str, Any]:
    """A LineID as {"file": project-relative path, "line": n}."""
    parsed = split_line_id(line_id)
    if parsed is None:
        return {"file": None, "line": None}
    file_id, line = parsed
    path = (ctx.get_file_mapping(project_path) or {}).get(file_id)
    return {"file": project_file(project_path, Path(path)) if path else f"file#{file_id}", "line": line}


def _names(variables: Any) -> list[str]:
    return sorted({str(getattr(item, "name", item)) for item in (variables or [])})


def _reductions(variables: Any) -> list[str]:
    result = []
    for item in variables or []:
        name = str(getattr(item, "name", item))
        operation = getattr(item, "operation", None)
        result.append(f"{operation}:{name}" if operation else name)
    return sorted(set(result))


def pattern_details(project_path: str, ctx: ToolContext) -> dict[str, dict[str, Any]]:
    """Structured data of every detected pattern, keyed by pattern id (= suggestion id)."""
    detection = ctx.get_detection_result(project_path)
    if detection is None:
        return {}
    details: dict[str, dict[str, Any]] = {}
    storage = getattr(detection, "patterns", None)
    for kind in ("do_all", "reduction"):
        for pattern in getattr(storage, kind, None) or []:
            pattern_id = str(getattr(pattern, "pattern_id", ""))
            if not pattern_id:
                continue
            iterations = getattr(pattern, "iterations_count", -1)
            entry: dict[str, Any] = {
                "pattern_type": kind,
                "loop": location(project_path, ctx, getattr(pattern, "start_line", None)),
                "private": _names(getattr(pattern, "private", None)),
                "firstprivate": _names(getattr(pattern, "first_private", None)),
                "lastprivate": _names(getattr(pattern, "last_private", None)),
                "shared": _names(getattr(pattern, "shared", None)),
                "reduction": _reductions(getattr(pattern, "reduction", None)),
                "collapse_level": getattr(pattern, "collapse_level", 1),
            }
            if isinstance(iterations, int) and iterations >= 0:
                entry["iterations_count"] = iterations
            details[pattern_id] = entry
    return details


def enrich_suggestions(project_path: str, ctx: ToolContext, summaries: list[dict[str, Any]]) -> None:
    """Add the explorer's pattern data to each suggestion summary in place."""
    try:
        details = pattern_details(project_path, ctx)
    except Exception:
        logger.debug("Could not read pattern details", exc_info=True)
        return
    for summary in summaries:
        detail = details.get(str(summary.get("id")))
        if detail:
            detail = dict(detail)
            loop = detail.pop("loop", None)
            if loop and (loop.get("file"), loop.get("line")) != (summary.get("file"), summary.get("line")):
                detail["loop"] = loop
            summary.update(detail)


def _load_hotspots_json(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(errors="replace")
    for candidate in (text, text.rstrip() + "}"):
        try:
            data = json.loads(candidate)
            regions = data.get("code_regions", []) if isinstance(data, dict) else []
            return [item for item in regions if isinstance(item, dict)]
        except json.JSONDecodeError:
            continue
    return []


def hotspots(project_path: str, ctx: ToolContext, limit: int = MAX_LISTED_HOTSPOTS) -> list[dict[str, Any]]:
    """Hottest code regions from the hotspot analyzer, highest runtime share first."""
    path = Path(project_path) / ".discopop" / "hotspot_detection" / "Hotspots.json"
    if not path.is_file():
        return []
    try:
        regions = _load_hotspots_json(path)
    except OSError:
        return []
    mapping = ctx.get_file_mapping(project_path) or {}

    def ratio(item: dict[str, Any]) -> float:
        try:
            return float(item.get("ratio", 0.0))
        except (TypeError, ValueError):
            return 0.0

    result = []
    for item in sorted(regions, key=ratio, reverse=True):
        if str(item.get("hotness", "")).upper() == "NO":
            continue
        file_id = item.get("fid")
        path_for_id = mapping.get(int(file_id)) if isinstance(file_id, int) else None
        result.append(
            {
                "kind": item.get("typ"),
                "name": item.get("name"),
                "file": project_file(project_path, Path(path_for_id)) if path_for_id else f"file#{file_id}",
                "line": item.get("lineNum"),
                "hotness": item.get("hotness"),
                "runtime_ratio": round(ratio(item), 4),
            }
        )
        if len(result) >= limit:
            break
    return result
