# Benchmark tasks

The benchmark currently contains 61 tasks. Each task runs in `direct`,
`full_discopop`, `mcp`, `force_mcp`, and `prepared_mcp` modes. Correctness tasks require a race-free,
functionally correct repair that preserves OpenMP parallel work. Performance
tasks also record task-specific runtime measurements. The 19 race-repair tasks
award a separate performance point after the correctness oracle passes; see
[README.md](README.md#performance-measurements) for the paired-reference policy.
The 19 repair oracles use Clang/libomp with Archer and ThreadSanitizer;
each oracle verifies the toolchain with correct and deliberately racy probes.

## OpenMP correctness repair

Correctness tasks live in `.workspaces/openmp_data_race_repair/<root cause>/<task>/`.
DataRaceBench tasks are grouped by the upstream property label (P-label) of the
racy program, as listed in DataRaceBench v1.4.1 `benchmarkList.md` and
`DRB-metainfo.json`. The folder is recorded as `category` on each loaded case.

| Folder | DataRaceBench P-label |
| --- | --- |
| `Y1_unresolvable_dependencies` | Y1: unresolvable dependencies |
| `Y2_missing_data_sharing_clauses` | Y2: missing data-sharing clauses |
| `Y3_missing_synchronization` | Y3: missing synchronization |
| `Y6_undefined_behavior` | Y6: undefined behavior |
| `OmpSCR_loops_with_dependencies` | Not a DataRaceBench task; no P-label |

Labels Y4 (SIMD data races), Y5 (accelerator data races) and Y7 (numerical
kernel data races) have no task yet.

Tasks are added only when the upstream yes/no pair passes three checks: the
race-free reference passes the oracle, the racy original is rejected by a
ThreadSanitizer race report in 10/10 runs, and both programs print the same
output with one OpenMP worker (otherwise no correct repair could match the
reference). Of 23 unused same-name or similar C pairs in DataRaceBench v1.4.1,
DRB073, DRB074, DRB082 and DRB134 passed. DRB168 also passed but is the
OpenMP 5.0 copy of DRB134 and was left out to avoid counting one program twice.

DRB013 (missing barrier after `for nowait`) was removed. Its race only exists
when a thread other than the one that wrote `a[9]` enters the `single`
construct first; when the writing thread enters first, the run contains no
race to report. Even with repeated runs its unmodified original passed the
oracle in 1/30 to 2/10 attempts, so an agent could pass it without a repair.

ThreadSanitizer only reports a race when the racing accesses interleave in that
run. Every oracle therefore repeats each multi-worker run `REPAIR_TSAN_RUNS`
times (fixed at 5 in `benchmark/validation/archer.sh`) and rejects on any race
report or output mismatch.

### DataRaceBench

| Folder | Task ID in `benchmark.json` | Fault to repair |
| --- | --- | --- |
| Y1 | `drb134_incomplete_task_dependency` | Task `depend` clause names only one of the two variables it reads |
| Y1 | `drb136_missing_mutexinoutset` | Missing mutually exclusive task dependency (upstream labels Y1 and Y6) |
| Y2 | `drb073_inner_loop_index_private` | Inner loop index shared in a parallel loop nest |
| Y2 | `drb074_shared_reduction_operand` | Reduction operand written through a shared variable |
| Y2 | `drb095_taskloop_inner_private` | Missing private inner-loop state in a taskloop |
| Y2 | `drb111_missing_linear` | Missing `linear` clause for a loop index |
| Y3 | `drb027_missing_task_dependency` | Missing task dependency |
| Y3 | `drb106_missing_taskwait` | Missing task wait |
| Y3 | `drb109_missing_ordered` | Missing ordered synchronization |
| Y3 | `drb119_missing_nested_lock` | Missing nested lock |
| Y3 | `drb140_reduction_barrier` | Missing barrier before reduction |
| Y3 | `drb183_atomic_signal` | Unsynchronized atomic signal write |
| Y3 | `drb193_critical_signal` | Mismatched named critical sections |
| Y3 | `drb195_diffusion_alias` | Aliased diffusion buffers |
| Y3 | `drb201_lock_order` | Incorrect lock ordering for shared state |
| Y6 | `drb082_static_variable_in_function` | Static local variable in a function called from a parallel region |
| Y6 | `drb173_non_sibling_task_dependency` | Race between nested non-sibling tasks |

### OmpSCR application

| Folder | Task ID in `benchmark.json` | Program |
| --- | --- | --- |
| `OmpSCR_loops_with_dependencies` | `ompscr_loopa_bad` | Loop A: backward dependency `V[i] = f(V[i], V[i+1])` parallelized with `parallel for` |
| `OmpSCR_loops_with_dependencies` | `ompscr_loopb_bad2` | Loop B: forward dependency `V[i] = f(V[i], V[i-1])`, `parallel for ordered` without an ordered region |

Both come from OmpSCR v2.0 `c_LoopsWithDependencies`, the only OmpSCR application
that ships programs marked incorrect next to official solutions. Loop A uses
`c_loopA.solution1.c` as reference; its output equals the sequential semantics of
the bad program for 1, 2 and 4 workers.

Loop B needed one documented change. Upstream, the bad programs loop over
`i=0..n-2` (reading `V[-1]` at `i=0`) while the official pipeline solution updates
`i=1..n-1`, so no race-free repair that kept the upstream loop could match the
reference. The editable source's bounds were aligned to the pipeline solution
(`for (i=1; i<totalSize; i++)`); its sequential semantics now equal the reference for
1, 2 and 4 workers, and the unmodified source is rejected by a ThreadSanitizer race
report instead of an output mismatch. `c_loopB.badSolution1.c` differs from
`badSolution2` only by the ineffective `ordered` clause and is not added. Each
task's `provenance.json` lists its modifications.

## OpenMP parallelization

The 42 OpenMP tasks below use serial source as the editable starting point. Validation
compares complete output against a hidden upstream reference with one and four
OpenMP workers and requires an OpenMP parallel directive. These tasks intentionally
fail the parallel-directive check before an agent edits them.

Parallelization tasks live in `.workspaces/parallelization/<suite>/<task>/`, grouped by
the suite they come from; the folder is recorded as `category` on each loaded case.

| Folder | Suite | Tasks |
| --- | --- | --- |
| `mantevo` | Mantevo mini-apps | 4 (`mantevo_comd`, `mantevo_hpccg`, `mantevo_minife`, `mantevo_minimd`) |
| `polybench` | PolyBench/C 3.2 | 30 (`polybench_*`) |
| `rodinia` | Rodinia 3.1 | 8 (`rodinia_bfs`, `rodinia_hotspot`, `rodinia_hotspot3d`, `rodinia_lavamd`, `rodinia_lud`, `rodinia_nw`, `rodinia_pathfinder`, `rodinia_srad`) |

| Task ID in `benchmark.json` | Program |
| --- | --- |
| `mantevo_minimd_openmp_optimization` | Mantevo miniMD; preserve MPI + OpenMP behavior and improve shared-memory execution. |
| `mantevo_hpccg_openmp` | Mantevo HPCCG; parallelize the conjugate-gradient kernels and keep the residual history within roundoff tolerance. |
| `polybench_gemm_openmp` | PolyBench/C GEMM; parallelize the compute kernel while preserving the exact result. |
| `rodinia_lud_openmp` | Rodinia 3.1 LU decomposition (base implementation); parallelize the factorization while preserving the exact single-precision result. |

Additional tasks: 29 PolyBench/C 3.2 kernels (`polybench_*`, excluding GEMM) and
Rodinia 3.1 `rodinia_hotspot_openmp`. All 42 include source, input or generated
input, hidden reference, build, correctness test, and performance measurement.

### Declarative Rodinia and Mantevo tasks

Eight larger applications exercise irregular access, wavefront dependencies,
neighbour-list force computation and sparse solvers, where dependency evidence
matters more than in the PolyBench kernels:

| Task ID in `benchmark.json` | Program | Comparison |
| --- | --- | --- |
| `rodinia_pathfinder_openmp` | Rodinia PathFinder: row-by-row dynamic programming | exact |
| `rodinia_nw_openmp` | Rodinia Needleman-Wunsch: blocked wavefront alignment | exact (score + traceback) |
| `rodinia_srad_openmp` | Rodinia SRAD v2: anisotropic diffusion on an image | numeric, tolerance 1e-4 |
| `rodinia_hotspot3d_openmp` | Rodinia HotSpot3D: 3D 7-point thermal stencil | numeric, tolerance 1e-5 |
| `rodinia_lavamd_openmp` | Rodinia lavaMD: particle forces between neighbouring boxes | numeric, tolerance 1e-6 |
| `rodinia_bfs_openmp` | Rodinia BFS: level-synchronous graph traversal | exact (node costs) |
| `mantevo_comd_openmp` | Mantevo/ECP CoMD: Lennard-Jones molecular dynamics with link cells | energies, tolerance 1e-8 |
| `mantevo_minife_openmp` | Mantevo miniFE: finite-element assembly and CG solve | initial residual, convergence, analytic check |

Each task's hidden `tests/reference` is the official OpenMP implementation of the
suite (gpu-rodinia `openmp/`, CoMD `src-openmp`, miniFE `openmp/`). The editable `src`
is the serial baseline: for Rodinia the same upstream program with its OpenMP
directives removed, for CoMD the upstream serial build (`src-mpi` without MPI), and
for miniFE the serial `ref/` implementation. The serial baseline reproduces the reference output for
1 and 4 workers. Every `provenance.json` lists the upstream commit, paths and
packaging changes (e.g. fixed seeds, added includes, removed full-input dumps).

HotSpot3D and BFS inputs are generated with fixed seeds, since the Rodinia data
files are not distributed with the mirror. Performance compares the candidate with
the upstream OpenMP reference at 1 and 4 workers.

### Task specification (`tests/app.json`)

All 42 parallelization tasks use the same oracle and performance harness. What
differs between programs is declared in the hidden `tests/app.json`; the keys are
documented at the top of the declarative section of
`benchmark/validation/parallel_validation.py`:

| Aspect | Keys | Examples |
| --- | --- | --- |
| Build | `language`, `compiler`, `sources`, `trusted_sources`, `include_dirs`, `flags`, `libs`, `validation_flags`, `two_pass` | PolyBench takes `polybench.c` and its headers from the reference; miniMD uses `mpicxx` and a two-pass build |
| Reference | `reference` | `serial` (PolyBench, Hotspot, LUD, HPCCG) or `parallel` (upstream OpenMP: miniMD and the eight tasks above) |
| Inputs and run | `inputs`, `args`, `validation_args` | LUD matrices, HotSpot3D grids and BFS graphs are generated with fixed seeds; Hotspot reads `input/` |
| Output | `outputs`, `ignore`, `compare` | `exact` (PolyBench stderr dump, Hotspot, LUD, BFS), `numeric` with tolerances (SRAD, lavaMD), `values` rows (HPCCG, miniMD, CoMD, miniFE) |
| Parallel evidence | `kernel`, `probe_case` | functions whose innermost loops must run on several workers |
| Timing | `kernel_timer` | `polybench`: evaluator-owned kernel timer |

`tests/performance.json` holds `{"kind": "app", "small_workload": ..., "calibration_workloads": [...]}`;
workload parameters fill the placeholders of `args`/`inputs`, and `defines` become `-D` flags
(PolyBench dataset and dimensions).

Task definitions and their build, test, profiling, and optional performance
commands are in `.workspaces/**/benchmark.json`. See [README.md](README.md)
for setup and execution instructions.
