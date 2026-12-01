"""Standalone, evaluator-owned correctness oracle for parallelization tasks.

Task-local symlinks are dereferenced when hidden tests are copied into an
evaluation workspace. No third-party Python packages or OpenMP tooling APIs
are required. Instrumentation is used only in a separate diagnostic build.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import random
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading


class ValidationFailure(Exception):
    def __init__(self, message, code=1):
        super().__init__(message)
        self.code = code if code > 0 else 128 - code


def run_bounded(args, *, cwd, env=None, timeout=30):
    """Capture a command and kill its entire session on timeout, including MPI.

    Return a CompletedProcess even on timeout so evaluator result handling does
    not confuse a timed-out validation with an agent/infrastructure exception.
    """
    with subprocess.Popen(args, cwd=cwd, env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True, errors="replace",
                          start_new_session=True) as process:
        def kill_group(sig):
            try:
                os.killpg(process.pid, sig)
            except ProcessLookupError:
                pass

        def interrupted(signum, frame):
            raise ValidationFailure(f"validation interrupted by signal {signum}", 128 + signum)

        # An evaluator may wrap this oracle in another bounded command. Give
        # the inner oracle a chance to clean its separate child session before
        # escalating to SIGKILL. Worker threads cannot install signal handlers.
        handlers = {}
        if threading.current_thread() is threading.main_thread():
            for sig in (signal.SIGTERM, signal.SIGINT):
                handlers[sig] = signal.signal(sig, interrupted)
        try:
            try:
                stdout, stderr = process.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                kill_group(signal.SIGTERM)
                try:
                    stdout, stderr = process.communicate(timeout=1)
                except subprocess.TimeoutExpired:
                    kill_group(signal.SIGKILL)
                    stdout, stderr = process.communicate()
                return subprocess.CompletedProcess(
                    args, 124, stdout, stderr + f"\nvalidation timeout after {timeout:g}s\n")
        finally:
            kill_group(signal.SIGKILL)
            for sig, handler in handlers.items():
                signal.signal(sig, handler)
    return subprocess.CompletedProcess(args, process.returncode, stdout, stderr)


def positive_timeout(name, default):
    value = float(os.environ.get(name, default))
    if not math.isfinite(value) or value <= 0:
        raise ValidationFailure(f"{name} must be a finite positive number")
    return value


def checked(args, *, cwd, workers=None, report=None, build=False):
    env = os.environ.copy()
    env.update(OMP_DYNAMIC="FALSE", OMP_THREAD_LIMIT="4")
    if workers is not None:
        env["OMP_NUM_THREADS"] = str(workers)
    env.pop("PARALLEL_VALIDATION_REPORT", None)
    if report is not None:
        report.unlink(missing_ok=True)
        env["PARALLEL_VALIDATION_REPORT"] = str(report)
    timeout = positive_timeout(
        "PARALLEL_VALIDATION_BUILD_TIMEOUT" if build else "PARALLEL_VALIDATION_TIMEOUT",
        240 if build else 30,
    )
    print(f"validation command: {shlex.join(map(str, args))}", file=sys.stderr, flush=True)
    result = run_bounded(list(map(str, args)), cwd=cwd, env=env, timeout=timeout)
    if result.returncode:
        raise ValidationFailure(
            f"command failed ({result.returncode}, workers={workers}):\n"
            + result.stdout[-4000:] + result.stderr[-4000:], result.returncode)
    return result


# Keep string/comment lengths unchanged so insertions use original offsets.
# Preprocessor directives (including continuation lines) are also masked: their
# tokens must never be interpreted as C statements or brace delimiters.
LEXICAL = re.compile(
    r"//[^\n]*|/\*[\s\S]*?\*/|\"(?:\\[\s\S]|[^\"\\])*\"|'(?:\\[\s\S]|[^'\\])*'"
    r"|^[ \t]*\#(?:[^\n\\]|\\[^\n]|\\\n)*", re.M)


def code_tokens(source):
    masked = LEXICAL.sub(lambda match: re.sub(r"[^\n]", " ", match[0]), source)
    return list(re.finditer(r"[A-Za-z_]\w*|[^\s]", masked))


class Statements:
    """Locate statement boundaries in the benchmark's C/C++ loop subset.

    This is deliberately not a compiler frontend. Unsupported/ambiguous syntax
    fails closed; it must not silently produce evidence of parallel execution.
    The compiler still validates the instrumented translation unit afterwards.
    """
    def __init__(self, source):
        self.tokens = code_tokens(source)
        self.words = [token[0] for token in self.tokens]
        self.pairs = {}
        stack = []
        for index, word in enumerate(self.words):
            if word in ("(", "[", "{"):
                stack.append(index)
            elif word in (")", "]", "}"):
                if not stack or self.words[stack[-1]] != {")": "(", "]": "[", "}": "{"}[word]:
                    raise ValidationFailure("unsupported unbalanced source in kernel instrumentation")
                start = stack.pop()
                self.pairs[start] = index
        if stack:
            raise ValidationFailure("unsupported unbalanced source in kernel instrumentation")

    def end(self, start):
        words = self.words
        word = words[start]
        if word == "{":
            return self.pairs[start] + 1
        if word in ("for", "while", "switch", "if"):
            opening = start + 1
            if words[opening] != "(":
                raise ValidationFailure(f"unsupported {word} syntax in kernel")
            end = self.end(self.pairs[opening] + 1)
            if word == "if" and end < len(words) and words[end] == "else":
                end = self.end(end + 1)
            return end
        if word == "do":
            end = self.end(start + 1)
            if words[end:end + 2] != ["while", "("]:
                raise ValidationFailure("unsupported do/while syntax in kernel")
            end = self.pairs[end + 1] + 1
            if words[end] != ";":
                raise ValidationFailure("missing do/while terminator")
            return end + 1
        index = start
        while index < len(words):
            if words[index] == ";":
                return index + 1
            if words[index] in ("(", "[", "{"):
                index = self.pairs[index] + 1
            elif words[index] == "}":
                break
            else:
                index += 1
        raise ValidationFailure("unsupported loop body in kernel instrumentation")

    def functions(self, pattern):
        ranges = []
        for index, word in enumerate(self.words[:-1]):
            if re.fullmatch(pattern, word) and self.words[index + 1] == "(":
                closing = self.pairs[index + 1]
                if closing + 1 < len(self.words) and self.words[closing + 1] == "{":
                    start = closing + 1
                    ranges.append((start + 1, self.pairs[start]))
        return ranges


def instrument(source, function_pattern):
    """Record distinct team workers at nonempty innermost kernel loop sites.

    Keeping enclosing loop nests untouched preserves OpenMP collapse syntax.
    A worker is recorded only while executing an iteration in an active team.
    Empty regions outside the kernel, initialization and print routines cannot
    satisfy this requirement. This is execution evidence, not a race detector
    or a proof against deliberately adversarial source transformations.
    """
    statements = Statements(source)
    words, tokens = statements.words, statements.tokens
    ranges = statements.functions(function_pattern)
    if not ranges:
        raise ValidationFailure(f"cannot locate computational kernel: {function_pattern}")
    edits = []
    sites = 0
    for lower, upper in ranges:
        for index in range(lower, upper):
            if words[index] != "for":
                continue
            if words[index + 1] != "(":
                raise ValidationFailure("unsupported kernel loop syntax")
            body = statements.pairs[index + 1] + 1
            end = statements.end(body)
            if end > upper:
                raise ValidationFailure("kernel loop extends outside function")
            # Leave all enclosing loops intact, including perfectly nested
            # collapse(n) loops and vectorization directives on inner loops.
            if any(word in ("for", "while", "do") for word in words[body:end]):
                continue
            content = words[body:end]
            if not any(word in ("=", "+", "-", "*", "/", "(") for word in content):
                continue
            hit = f" pv_hit({sites}); "
            if words[body] == "{":
                edits.append((tokens[body].end(), hit))
            else:
                edits.extend(((tokens[body].start(), "{ " + hit),
                              (tokens[end - 1].end(), " }")))
            sites += 1
    if not sites:
        raise ValidationFailure("no supported nonempty computational loop to instrument")
    for offset, insertion in sorted(edits, reverse=True):
        source = source[:offset] + insertion + source[offset:]
    preamble = r'''
#include <omp.h>
#include <stdio.h>
#include <stdlib.h>
#ifdef __cplusplus
#define PV_TLS thread_local
#else
#define PV_TLS _Thread_local
#endif
static unsigned long long pv_workers[PV_SITES];
static PV_TLS unsigned char pv_seen[PV_SITES];
static void pv_hit(unsigned int site) {
  if (pv_seen[site]) return;
  if (!omp_in_parallel() || omp_get_num_threads() < 2) return;
  int worker = omp_get_thread_num();
  if (worker < 0 || worker >= 64) return;
  pv_seen[site] = 1;
  __atomic_fetch_or(&pv_workers[site], 1ULL << worker, __ATOMIC_RELAXED);
}
static void pv_report(void) {
  const char *path = getenv("PARALLEL_VALIDATION_REPORT");
  if (!path) return;
  FILE *file = fopen(path, "w");
  if (!file) return;
  for (unsigned int site = 0; site < PV_SITES; ++site)
    fprintf(file, "%u %llx\n", site, pv_workers[site]);
  fclose(file);
}
__attribute__((constructor)) static void pv_init(void) { atexit(pv_report); }
'''
    # The guard keeps an instrumented header that is included more than once valid.
    return (f"#ifndef PV_INSTRUMENTED\n#define PV_INSTRUMENTED\n#define PV_SITES {sites}\n"
            + preamble + "\n#endif\n" + source, sites)


def require_parallel(report, sites):
    if not report.is_file():
        raise ValidationFailure("missing kernel execution report")
    rows = report.read_text().splitlines()
    if len(rows) != sites:
        raise ValidationFailure("incomplete kernel execution report")
    masks = []
    for expected, row in enumerate(rows):
        fields = row.split()
        if len(fields) != 2 or fields[0] != str(expected):
            raise ValidationFailure("invalid kernel execution report")
        try:
            masks.append(int(fields[1], 16))
        except ValueError as error:
            raise ValidationFailure("invalid kernel worker mask") from error
    if not any(mask > 0 and mask & (mask - 1) for mask in masks):
        raise ValidationFailure("no computational loop site executed by multiple OpenMP workers")
    print("parallel execution: multiple workers executed a computational loop", file=sys.stderr)


def omp_flags():
    if sys.platform == "darwin":
        prefix = next((path for path in (Path("/opt/homebrew/opt/libomp"),
                                        Path("/usr/local/opt/libomp")) if path.is_dir()), None)
        if prefix is None:
            raise ValidationFailure("libomp is required on macOS")
        return ["-Xpreprocessor", "-fopenmp", f"-I{prefix / 'include'}",
                f"-L{prefix / 'lib'}", "-lomp"]
    return ["-fopenmp"]


# --- Declarative task specification ------------------------------------------------
# Every parallelization task is described by its hidden tests/app.json: how to build
# the candidate (src) and the trusted reference (tests/reference), how to generate
# inputs and run the program, which outputs to compare and how, and which kernel
# functions must execute a loop with several OpenMP workers. tests/performance.json
# reuses the same specification. Keys:
#   language            "c" or "c++"; compiler is $CC/$CXX (default cc/c++)
#   compiler            optional [environment variable, default], e.g. ["MPICXX", "mpicxx"]
#   reference           "serial" (default) or "parallel" (upstream OpenMP reference)
#   sources             globs relative to the source tree
#   trusted_sources     support files always taken from tests/reference (e.g. polybench.c)
#   include_dirs        relative to the source tree (default ["."])
#   flags, libs         compiler flags and libraries; flags may use {trusted}
#   validation_flags    flags of validation builds only (e.g. output switches)
#   two_pass            preprocess (-E) then compile each source, as miniMD's Makefile does
#   inputs              generated inputs: name -> {"generator": ..., parameters}
#   args                command line; placeholders {workers}, {exe}, {input} (task input/),
#                       {trusted}, workload parameters and input names; without {exe}
#                       the executable is prepended
#   validation_args     arguments appended in validation runs (e.g. a verification dump)
#   outputs             "stdout", "stderr" and/or files written to the working directory
#   ignore              regular expressions of nondeterministic lines (timing) to drop
#   compare             mode "exact" | "numeric" | "values" with tolerances, see app_compare
#   kernel              {"file": ..., "functions": regex} probed for multi-worker execution
#   validation_cases    workload parameters; "defines" maps to -D flags
#   probe_case          index of the validation case used for the probe (default 0)
#   kernel_timer        "polybench": performance builds time the instrumentation region

APP_PLACEHOLDER = re.compile(r"\{(\w+)\}")
NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?|[-+]?(?:nan|inf)", re.I)
SECTION = re.compile(r"^== (.+) ==$", re.M)


def app_config(root):
    return json.loads((Path(root) / "tests/app.json").read_text(encoding="utf-8"))


def app_compiler(config):
    cxx = config["language"] == "c++"
    variable, default = config.get("compiler") or (("CXX", "c++") if cxx else ("CC", "cc"))
    return shlex.split(os.environ.get(variable) or default)


def app_substitute(value, values):
    def replace(match):
        if match[1] not in values:
            raise ValidationFailure(f"unknown application placeholder: {match[1]}")
        return str(values[match[1]])
    return APP_PLACEHOLDER.sub(replace, str(value))


def app_sources(config, tree, trusted):
    """Candidate-tree sources plus trusted support sources, which always come from the reference."""
    names = set(config.get("trusted_sources", []))
    files = sorted({path for pattern in config["sources"] for path in Path(tree).glob(pattern)
                    if path.name not in names})
    if not files:
        raise ValidationFailure(f"no application sources in {tree}")
    return files, [Path(trusted) / name for name in sorted(names)]


def app_flags(config, tree, trusted, *, params=None, validation=False, openmp=None, extra=()):
    defines = [f"-D{name}={value}" for name, value in ((params or {}).get("defines") or {}).items()]
    includes = [f"-I{Path(tree) / directory}" for directory in config.get("include_dirs", ["."])]
    flags = [app_substitute(flag, {"trusted": trusted}) for flag in config.get("flags", [])]
    return ["-O3", *(omp_flags() if openmp is None else openmp), *flags,
            *(config.get("validation_flags", []) if validation else []), *defines, *extra, *includes]


def app_build_commands(config, tree, output, workdir, *, trusted, params=None, validation=False,
                       compiler=None, openmp=None, extra_flags=(), extra_sources=(), objects=None):
    """Compiler invocations building `output` from `tree`, using only the trusted specification.

    `objects` replaces the trusted support sources by prebuilt objects (performance timer).
    """
    compiler = compiler or app_compiler(config)
    flags = app_flags(config, tree, trusted, params=params, validation=validation, openmp=openmp,
                      extra=extra_flags)
    sources, support = app_sources(config, tree, trusted)
    sources = [*sources, *(support if objects is None else []), *map(Path, extra_sources)]
    libs = config.get("libs", [])
    if not config.get("two_pass"):
        return [[*compiler, *flags, *map(str, sources), *map(str, objects or []), *libs, "-o", str(output)]]
    commands, compiled = [], []
    for index, source in enumerate(sources):
        stem = Path(workdir) / f"{index}-{source.stem}"
        # Upstream macros may expand to literal pragmas; they only become directives
        # when the preprocessed file is compiled in a second invocation.
        commands.append([*compiler, *flags, "-E", str(source), "-o", f"{stem}.2.cpp"])
        commands.append([*compiler, *flags, "-c", f"{stem}.2.cpp", "-o", f"{stem}.o"])
        compiled.append(f"{stem}.o")
    commands.append([*compiler, *flags, *compiled, *map(str, objects or []), *libs, "-o", str(output)])
    return commands


def generate_hotspot3d(path, size, layers, seed, low, high):
    rng = random.Random(seed)
    with open(path, "w", encoding="utf-8") as handle:
        for _ in range(size * size * layers):
            handle.write(f"{low + (high - low) * rng.random():.6f}\n")


def generate_bfs_graph(path, nodes, degree, seed):
    """Rodinia graph format: nodes, (start, edges) per node, source, edge count, (id, cost) per edge."""
    rng = random.Random(seed)
    edges, rows, start = [], [], 0
    for node in range(nodes):
        count = rng.randint(1, 2 * degree - 1)
        targets = [rng.randrange(nodes) for _ in range(count)]
        # A ring edge keeps every node reachable from the source.
        targets.append((node + 1) % nodes)
        rows.append(f"{start} {len(targets)}")
        edges.extend(f"{target} {rng.randint(1, 10)}" for target in targets)
        start += len(targets)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(f"{nodes}\n" + "\n".join(rows) + f"\n\n0\n\n{len(edges)}\n" + "\n".join(edges) + "\n")


def generate_lud_matrix(path, size, seed):
    """Diagonally dominant matrix so the unpivoted LU factorization is stable."""
    rng = random.Random(seed)
    rows = [" ".join(f"{rng.random() + (size if i == j else 0):.6f}" for j in range(size))
            for i in range(size)]
    Path(path).write_text(f"{size}\n" + "\n".join(rows) + "\n", encoding="utf-8")


GENERATORS = {"hotspot3d": generate_hotspot3d, "bfs_graph": generate_bfs_graph,
              "lud_matrix": generate_lud_matrix}


def app_inputs(config, params, directory):
    """Generate the inputs of one workload once; returns placeholder name -> path."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    paths = {}
    for name, spec in config.get("inputs", {}).items():
        arguments = {key: (int(app_substitute(value, params)) if isinstance(value, str) else value)
                     for key, value in spec.items() if key != "generator"}
        path = directory / (f"{name}-" + "-".join(f"{key}{value}" for key, value in sorted(arguments.items())))
        if not path.exists():
            pending = path.with_suffix(".tmp")
            GENERATORS[spec["generator"]](pending, **arguments)
            pending.replace(path)
        paths[name] = path
    return paths


def app_args(config, executable, params, workers, inputs, *, input_dir, trusted, validation=False):
    values = {key: value for key, value in params.items() if not isinstance(value, (dict, list))}
    values.update({name: str(path) for name, path in inputs.items()})
    values.update(workers=workers, exe=executable, input=input_dir, trusted=trusted)
    args = [app_substitute(arg, values) for arg in config["args"]]
    args += [app_substitute(arg, values) for arg in (config.get("validation_args", []) if validation else [])]
    return args if any("{exe}" in arg for arg in config["args"]) else [str(executable), *args]


def app_clear_outputs(config, cwd):
    for name in config.get("outputs", ["stdout"]):
        if name not in ("stdout", "stderr"):
            (Path(cwd) / name).unlink(missing_ok=True)


def app_collect(config, stdout, stderr, cwd):
    """Concatenate declared outputs into `== name ==` sections; ignored (timing) lines are dropped."""
    parts = []
    for name in config.get("outputs", ["stdout"]):
        if name in ("stdout", "stderr"):
            text = stdout if name == "stdout" else stderr
        else:
            path = Path(cwd) / name
            text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
        parts.append(f"== {name} ==\n{text}" + ("" if not text or text.endswith("\n") else "\n"))
    ignore = [re.compile(pattern) for pattern in config.get("ignore", [])]
    text = "".join(parts)
    return "\n".join(line for line in text.splitlines() if not any(rx.search(line) for rx in ignore))


def app_rows(text, patterns):
    rows = []
    for line in text.splitlines():
        for pattern in patterns:
            match = re.search(pattern, line)
            if match:
                key, *values = match.groups()
                rows.append((" ".join(key.split()), [float(value) for value in values]))
                break
    return rows


def app_sections(rows, section, label):
    """Group rows that follow a `section` row (e.g. a timestep) into field -> values maps."""
    groups = []
    for key, values in rows:
        if key == section:
            groups.append((values, {}))
        elif not groups or key in groups[-1][1]:
            raise ValidationFailure(f"misplaced or duplicate output field {key}: {label}")
        else:
            groups[-1][1][key] = values
    return groups


def app_close(mine, theirs, rel, absolute):
    return len(mine) == len(theirs) and all(
        math.isfinite(a) and math.isclose(a, b, rel_tol=rel, abs_tol=absolute) for a, b in zip(mine, theirs))


def app_runtime_checks(config, text, workers, label, worker_patterns_only=False):
    """Required/forbidden patterns; {workers} is the worker count of this run.

    Performance runs check only the patterns that mention {workers} (e.g. a reported
    thread count), because they run without validation flags and arguments.
    """
    compare = config.get("compare", {})

    def selected(key):
        return [p for p in compare.get(key, []) if not worker_patterns_only or "{workers}" in p]

    for pattern in selected("required"):
        if not re.search(app_substitute(pattern, {"workers": workers}), text, re.M):
            raise ValidationFailure(f"missing required output /{pattern}/: {label}")
    for pattern in selected("forbidden"):
        if re.search(app_substitute(pattern, {"workers": workers}), text, re.M):
            raise ValidationFailure(f"forbidden output /{pattern}/: {label}")


def app_compare(actual, expected, config, label, workers=1):
    """Compare collected outputs; raises ValidationFailure on mismatch.

    exact    identical text
    numeric  same tokens; numbers within rel_tol/abs_tol
    values   rows extracted by `patterns` (first group = key, others = numbers) match in
             order within tolerance; rows whose values are all below `floor` are converged
             roundoff and may appear in only one run; with `section`, fields are grouped
             under each section row and compared by name.
    """
    print(f"output comparison: {label}", file=sys.stderr)
    for name, body in zip(SECTION.findall(actual), SECTION.split(actual)[2::2]):
        if not body.strip():
            raise ValidationFailure(f"missing output ({name}): {label}")
    app_runtime_checks(config, actual, workers, label)
    compare = config.get("compare", {"mode": "exact"})
    mode = compare["mode"]
    rel, absolute = compare.get("rel_tol", 0.0), compare.get("abs_tol", 0.0)
    if mode == "exact":
        if actual != expected:
            raise ValidationFailure(f"output differs from reference: {label}")
        return
    if mode == "numeric":
        tokens = [re.split(r"[\s,]+", text.strip()) for text in (actual, expected)]
        if len(tokens[0]) != len(tokens[1]):
            raise ValidationFailure(f"output structure differs from reference: {label}")
        for index, (mine, theirs) in enumerate(zip(*tokens)):
            if mine == theirs:
                continue
            if not (NUMBER.fullmatch(mine) and NUMBER.fullmatch(theirs)) or \
                    not app_close([float(mine)], [float(theirs)], rel, absolute):
                raise ValidationFailure(
                    f"output differs from reference at token {index} ({mine} vs {theirs}): {label}")
        return
    if mode != "values":
        raise ValidationFailure(f"unknown comparison mode: {mode}")
    floor = compare.get("floor", 0.0)
    rows = [[row for row in app_rows(text, compare["patterns"])
             if not row[1] or any(abs(value) >= floor for value in row[1])]
            for text in (actual, expected)]
    if not rows[1]:
        raise ValidationFailure(f"reference produced no comparable rows: {label}")
    if compare.get("section"):
        groups = [app_sections(item, compare["section"], label) for item in rows]
        if [step for step, _ in groups[0]] != [step for step, _ in groups[1]] or \
                any(mine.keys() != theirs.keys() for (_, mine), (_, theirs) in zip(*groups)):
            raise ValidationFailure(f"output rows differ from reference: {label}")
        pairs = [((f"{compare['section']} {step[0]:g}", name), mine[name], theirs[name])
                 for (step, mine), (_, theirs) in zip(*groups) for name in theirs]
    else:
        if [key for key, _ in rows[0]] != [key for key, _ in rows[1]]:
            raise ValidationFailure(f"output rows differ from reference: {label}")
        pairs = [(key, mine, theirs) for (key, mine), (_, theirs) in zip(*rows)]
    for key, mine, theirs in pairs:
        if not app_close(mine, theirs, rel, absolute):
            raise ValidationFailure(f"reference mismatch ({label}, {key}): candidate={mine}, reference={theirs}")


def validate_app(root, work):
    config = app_config(root)
    trusted, input_dir = root / "tests/reference", root / "input"

    def build(tree, name):
        directory = work / f"build-{name}"
        directory.mkdir()
        for command in app_build_commands(config, tree, directory / name, directory, trusted=trusted,
                                          validation=True):
            checked(command, cwd=work, build=True)
        return directory / name

    runs = iter(range(1 << 30))

    def execute(binary, params, workers, report=None):
        directory = work / f"run-{next(runs)}"
        directory.mkdir()
        inputs = app_inputs(config, params, work / "inputs")
        result = checked(app_args(config, binary, params, workers, inputs, input_dir=input_dir,
                                  trusted=trusted, validation=True),
                         cwd=directory, workers=workers, report=report)
        return app_collect(config, result.stdout, result.stderr, directory)

    # Compile and validate the real source before building the instrumented probe.
    candidate, reference = build(root / "src", "candidate"), build(trusted, "reference")
    expected = []
    for index, params in enumerate(config["validation_cases"]):
        expected.append(execute(reference, params, 1))
        for workers in (1, 4):
            app_compare(execute(candidate, params, workers), expected[index], config,
                        f"candidate case={index} workers={workers}", workers)
    # Probe only the declared kernel functions, outside setup and output code.
    kernel = config["kernel"]
    diagnostic = work / "diagnostic"
    shutil.copytree(root / "src", diagnostic, ignore=shutil.ignore_patterns("build", "Obj_*", "*.o"))
    text, sites = instrument((root / "src" / kernel["file"]).read_text(), kernel["functions"])
    (diagnostic / kernel["file"]).write_text(text)
    binary = build(diagnostic, "diagnostic")
    index = config.get("probe_case", 0)
    report = work / "workers.txt"
    app_compare(execute(binary, config["validation_cases"][index], 4, report), expected[index], config,
                f"diagnostic case={index} workers=4", 4)
    require_parallel(report, sites)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family", choices=("app",), help="task specification format (tests/app.json)")
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    try:
        with tempfile.TemporaryDirectory(prefix="parallel-validation-") as temporary:
            validate_app(args.root.resolve(), Path(temporary))
    except (ValidationFailure, OSError, ValueError, KeyError) as error:
        print(f"parallel validation failed: {error}", file=sys.stderr)
        return error.code if isinstance(error, ValidationFailure) else 1
    print("reference output and parallel kernel execution validated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
