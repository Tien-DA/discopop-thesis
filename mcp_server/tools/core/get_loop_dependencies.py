# This file is part of the DiscoPoP software (http://www.discopop.tu-darmstadt.de)
#
# Copyright (c) 2020, Technische Universitaet Darmstadt, Germany
#
# This software may be modified and distributed under the terms of
# the 3-Clause BSD License.  See the LICENSE file in the package base
# directory for details.
"""DiscoPoP's profiled data dependencies of one loop, grouped by variable.

The dependencies come from the program execution graph that gather_data produced;
whether one is carried across iterations is DiscoPoP's own inter-iteration metadata.
"""

import json
import logging
from pathlib import Path
from typing import Any, Optional

from mcp.types import TextContent, Tool, ToolAnnotations

from mcp_server.tools.common.discopop_data import location, pattern_details, project_file, split_line_id
from mcp_server.tools.common.helpers import ToolContext

logger = logging.getLogger("discopop-mcp")

MAX_LOOPS_LISTED = 30
MAX_EXAMPLES_PER_VARIABLE = 3

TOOL = Tool(
    name="get_loop_dependencies",
    annotations=ToolAnnotations(readOnlyHint=True),
    description=(
        "Return DiscoPoP's profiled data dependencies inside one loop, grouped by variable: RAW/WAR/WAW counts, "
        "whether they are carried across iterations of this loop (or only of an inner loop), and example "
        "source (write) and sink (read) lines. Also says "
        "whether DiscoPoP detected a parallel pattern for the loop. Use it to understand why a loop was or was "
        "not suggested, or which variables two accesses actually share. Pass file_path and line of the loop "
        "header; with file_path alone it lists the profiled loops of that file. Requires gather_data."
    ),
    inputSchema={
        "type": "object",
        "properties": {
            "project_path": {"type": "string", "description": "Absolute project root."},
            "file_path": {"type": "string", "description": "Source file, absolute or project-relative."},
            "line": {"type": "integer", "description": "Line of the loop header, or any line inside the loop."},
            "max_variables": {
                "type": "integer",
                "description": "Maximum variables returned, 1-40. Default: 15.",
                "default": 15,
            },
        },
        "required": ["project_path", "file_path"],
        "additionalProperties": False,
    },
)


def _file_id(project_path: str, ctx: ToolContext, file_arg: str) -> Optional[int]:
    root = Path(project_path).resolve()
    path = Path(file_arg)
    target = (path if path.is_absolute() else root / path).resolve()
    try:
        wanted = str(target.relative_to(root))
    except ValueError:
        wanted = str(target)
    for file_id, mapped in (ctx.get_file_mapping(project_path) or {}).items():
        if project_file(project_path, Path(mapped)) == wanted:
            return int(file_id)
    return None


def _loops(detection: Any, file_id: int) -> list[Any]:
    from discopop_explorer.classes.PEGraph.LoopNode import LoopNode
    from discopop_explorer.functions.PEGraph.queries.nodes import all_nodes

    return sorted(
        (node for node in all_nodes(detection.pet, LoopNode) if node.file_id == file_id),
        key=lambda node: (node.start_line, node.end_line),
    )


def _pattern_for(
    project_path: str, ctx: ToolContext, loop: Any, details: dict[str, dict[str, Any]]
) -> Optional[dict[str, Any]]:
    mapped = location(project_path, ctx, str(loop.start_position()))
    for pattern_id, detail in details.items():
        loop_location = detail.get("loop") or {}
        if loop_location.get("line") == mapped.get("line") and loop_location.get("file") == mapped.get("file"):
            return {"suggestion_id": pattern_id, "pattern_type": detail.get("pattern_type")}
    return None


def _carried(
    dep: Any, source: tuple[int, int], sink: tuple[int, int], loop: Any, inner: list[Any]
) -> tuple[bool, Optional[list[int]], str]:
    """Whether DiscoPoP's data shows dep carried across iterations of loop.

    Returns (carried, inner loop lines when only an inner loop carries it, basis).
    DiscoPoP's inter-iteration metadata decides when the profiler recorded it.
    Otherwise the profiled lines decide: for a RAW dependency DiscoPoP stores the
    writing line as source and the reading line as sink, and a read that is not
    later in the body than the write it depends on can only see a value from an
    earlier iteration of an enclosing loop.
    """
    if dep.metadata_inter_iteration_dep is not None:
        return str(loop.start_position()) in dep.metadata_inter_iteration_dep, None, "discopop_metadata"
    if dep.dtype.name != "RAW" or source[1] < sink[1]:
        return False, None, "dependency_line_order"
    if source[1] == sink[1] == loop.start_line:
        # the loop's own induction variable
        return False, None, "dependency_line_order"
    for candidate in inner:
        if all(candidate.start_line <= line <= candidate.end_line for line in (source[1], sink[1])):
            return False, [candidate.start_line, candidate.end_line], "dependency_line_order"
    return True, None, "dependency_line_order"


def _dependencies(
    project_path: str, ctx: ToolContext, detection: Any, loop: Any, loops: list[Any], max_variables: int
) -> dict[str, Any]:
    from discopop_explorer.enums.EdgeType import EdgeType

    inner = [
        item
        for item in loops
        if item is not loop
        and loop.start_line <= item.start_line
        and item.end_line <= loop.end_line
        and (item.start_line, item.end_line) != (loop.start_line, loop.end_line)
    ]
    # Line order cannot tell this loop from an enclosing one; such dependencies are
    # reported as possibly carried by this loop when enclosing loops exist.
    enclosing = [
        [item.start_line, item.end_line]
        for item in loops
        if item.start_line <= loop.start_line
        and loop.end_line <= item.end_line
        and (item.start_line, item.end_line) != (loop.start_line, loop.end_line)
    ]
    by_variable: dict[str, dict[str, Any]] = {}
    seen: set[tuple[str, str, str, str]] = set()
    bases: set[str] = set()
    for _source, _target, dep in detection.pet.g.edges(data="data"):
        if dep.etype != EdgeType.DATA or dep.dtype is None or dep.dtype.name == "INIT":
            continue
        source = split_line_id(dep.source_line)
        sink = split_line_id(dep.sink_line)
        if source is None or sink is None:
            continue
        inside = all(
            file_id == loop.file_id and loop.start_line <= line <= loop.end_line for file_id, line in (source, sink)
        )
        if not inside:
            continue
        name = str(dep.var_name or "?")
        key = (name, dep.dtype.name, str(dep.source_line), str(dep.sink_line))
        if key in seen:
            continue
        seen.add(key)
        carried, inner_lines, basis = _carried(dep, source, sink, loop, inner)
        bases.add(basis)
        entry = by_variable.setdefault(
            name, {"variable": name, "RAW": 0, "WAR": 0, "WAW": 0, "loop_carried": False, "examples": []}
        )
        if dep.dtype.name in ("RAW", "WAR", "WAW"):
            entry[dep.dtype.name] += 1
        if inner_lines is not None:
            entry.setdefault("carried_by_inner_loops", [])
            if inner_lines not in entry["carried_by_inner_loops"]:
                entry["carried_by_inner_loops"].append(inner_lines)
        example = {"type": dep.dtype.name, "source_line": source[1], "sink_line": sink[1], "loop_carried": carried}
        if carried:
            entry["loop_carried"] = True
            if basis == "dependency_line_order" and enclosing:
                entry["carried_by"] = "this_or_enclosing_loop"
                entry["enclosing_loops"] = enclosing
            # carried dependencies are the informative examples; keep them first
            entry["examples"] = [example] + [item for item in entry["examples"] if not item["loop_carried"]]
            entry["examples"] = entry["examples"][:MAX_EXAMPLES_PER_VARIABLE]
        elif len(entry["examples"]) < MAX_EXAMPLES_PER_VARIABLE:
            entry["examples"].append(example)
    ordered = sorted(
        by_variable.values(),
        key=lambda item: (not item["loop_carried"], -(item["RAW"] + item["WAR"] + item["WAW"]), item["variable"]),
    )
    return {
        "dependency_basis": "discopop_metadata" if bases == {"discopop_metadata"} else "dependency_line_order",
        "variables": ordered[:max_variables],
        "variables_total": len(ordered),
        "loop_carried_variables": [
            item["variable"] for item in ordered if item["loop_carried"] and "carried_by" not in item
        ],
        "possibly_loop_carried_variables": [
            item["variable"] for item in ordered if item["loop_carried"] and "carried_by" in item
        ],
    }


def _summary(result: dict[str, Any]) -> str:
    carried = result["loop_carried_variables"]
    possible = result["possibly_loop_carried_variables"]
    parts = []
    if carried:
        parts.append(
            "Loop-carried RAW dependencies of this loop in DiscoPoP's data: "
            + ", ".join(carried)
            + ". Its iterations cannot run independently unless these are resolved (e.g. reduction)."
        )
    if possible:
        parts.append(
            "Carried by this loop or an enclosing loop (DiscoPoP's data does not say which): "
            + ", ".join(possible)
            + ". Check whether the read index depends on this loop's iteration variable."
        )
    if not parts:
        parts.append(
            "No loop-carried RAW dependency in DiscoPoP's data; WAR/WAW dependencies can be removed by privatization."
        )
    if result.get("dependency_basis") == "dependency_line_order":
        parts.append(
            "The profiler recorded no inter-iteration metadata, so carried dependencies are derived from the "
            "order of the profiled write and read lines."
        )
    return " ".join(parts)


def handle(arguments: dict[str, Any], ctx: ToolContext) -> list[TextContent]:
    project_path = str(arguments.get("project_path", ""))
    try:
        file_arg = str(arguments.get("file_path", "")).strip()
        line = int(arguments.get("line", 0) or 0)
        max_variables = max(1, min(40, int(arguments.get("max_variables", 15) or 15)))

        detection = ctx.get_detection_result(project_path)
        if detection is None:
            return ctx.error(
                "No DiscoPoP detection result found. Run gather_data first.", project_path, "get_loop_dependencies"
            )
        file_id = _file_id(project_path, ctx, file_arg)
        if file_id is None:
            return ctx.error(f"'{file_arg}' was not profiled by DiscoPoP.", project_path, "get_loop_dependencies")
        loops = _loops(detection, file_id)
        details = pattern_details(project_path, ctx)

        def describe(loop: Any) -> dict[str, Any]:
            item: dict[str, Any] = {"lines": [loop.start_line, loop.end_line]}
            iterations = getattr(loop, "loop_iterations", -1)
            if isinstance(iterations, int) and iterations >= 0:
                item["iterations"] = iterations
            pattern = _pattern_for(project_path, ctx, loop, details)
            item["discopop_pattern"] = pattern
            return item

        containing = [loop for loop in loops if loop.start_line <= line <= loop.end_line] if line > 0 else []
        if not containing:
            result: dict[str, Any] = {
                "status": "needs_loop",
                "file": location(project_path, ctx, f"{file_id}:1")["file"],
                "message": "Pass line with one of these profiled loops." if loops else "No profiled loop in this file.",
                "loops": [describe(loop) for loop in loops[:MAX_LOOPS_LISTED]],
            }
            ctx.log_response("get_loop_dependencies", result)
            return [TextContent(type="text", text=json.dumps(result))]

        # innermost loop that contains the line
        loop = min(containing, key=lambda item: item.end_line - item.start_line)
        result = {
            "status": "success",
            "file": location(project_path, ctx, f"{file_id}:1")["file"],
            "loop": describe(loop),
            **_dependencies(project_path, ctx, detection, loop, loops, max_variables),
        }
        result["summary"] = _summary(result)
        ctx.log_response("get_loop_dependencies", result)
        return [TextContent(type="text", text=json.dumps(result))]
    except Exception as exc:
        message = f"Error reading loop dependencies: {exc}"
        logger.error(message, exc_info=True)
        return ctx.error(message, project_path, "get_loop_dependencies")
