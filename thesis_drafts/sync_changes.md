# Thesis sync changes

Decisions already applied in this file:
1. Conditions: 3 access conditions (direct, full precomputed DiscoPoP, optional MCP) plus 2 variants that make MCP use mandatory (`force_mcp`, `prepared_mcp`).
2. Code quality is removed everywhere (not measured).
3. RQ4 is about which MCP tools the agent selects and how often it calls them (already recorded in the run events).
4. OpenCode and Claude Code are mentioned only in Section 5.1, not in the Abstract.

Apply the changes in Overleaf in the order below. Each "Old" text is quoted from the current draft; replace it with "New".

---

## A. Abstract

**A1.** Paragraph 2. Replace
> The benchmark evaluates the coding agent on the same OpenMP repair and parallelization tasks under three conditions:

with
> The benchmark comprises 49 OpenMP tasks, 15 data-race repair tasks and 34 parallelization tasks. A coding agent solves these tasks under three access conditions:

**A2.** Paragraph 2, end of the same paragraph. Replace
> and access to DiscoPoP analysis through targeted MCP tools.

with
> and access to DiscoPoP analysis through targeted MCP tools. Two further variants require the use of MCP tools.

**A3.** Paragraph 3. Replace
> The evaluation considers solution correctness, token consumption, execution time, code quality and tool usage across a set of programming tasks.

with
> The evaluation considers solution correctness, token consumption, execution time, the runtime of the generated parallel code, and tool usage.

---

## B. Chapter 1: Introduction

**B1 (label, needed by Section 5.1).** Directly after `\chapter{Introduction}`, add
> \label{chap:introduction}

**B2. Contribution 2.** Replace
> We investigate an interaction mechanism through which a coding agent can request analysis information at different levels of detail. Rather than supplying all available results at once, the agent can retrieve relevant information as needed. This approach is intended to reduce unnecessary context while preserving access to details required for a programming task.

with
> We investigate an interaction mechanism through which a coding agent retrieves analysis information on demand. Rather than supplying all available results at once, the agent calls workflow-level tools as needed. The thesis records which tools the agent selects, how often it calls them, and how these choices affect token consumption and correctness.

**B3. Contribution 3, first sentence.** Replace
> We establish an experimental framework to compare three configurations:

with
> We establish an experimental framework to compare three access conditions:

and, at the end of the same sentence (after "...accessed through MCP tools."), add
> Two further variants make the use of MCP tools mandatory.

**B4. Contribution 3, evaluation sentence.** Replace
> The evaluation examines solution correctness and quality, token consumption, execution time, and tool usage across programming tasks.

with
> The evaluation examines solution correctness, token consumption, execution time, the runtime of the generated parallel code, and tool usage across the 49 OpenMP tasks.

**B5. RQ1.** Replace
> How does access to DiscoPoP analysis affect the correctness and quality of generated code across different programming tasks?

with
> How does access to DiscoPoP analysis affect the correctness of generated code across different programming tasks?

**B6. RQ4.** Replace
> How does providing program analysis information at different levels of detail influence the coding agent's ability to retrieve and use relevant information efficiently?

with
> Which MCP tools does the coding agent select, how often does it call them, and how do these choices relate to correctness and token consumption?

---

## C. Chapter 2: Related Work

**C1. P4OMP.** Replace
> It includes an evaluation with 108 C++ applications, out of which all were successfully compiled, as against GPT-3.5-Turbo, which was not able to compile 20.

with
> It is evaluated on 108 C++ programs: P4OMP compiles all cases in which parallelization is possible, whereas GPT-3.5-Turbo without retrieval fails to compile 20 of them.

Check this against the paper before submission; the figures were taken from a search summary, not from the PDF.

**C2. OMPar.** Replace `monoocoder-OMP` with `MonoCoder-OMP`. Check the model name in the paper.

**C3. RepoOMP.** Replace `one\_REPOOMP` with `RepoOMP`. The author "Qian" in the bib is not confirmed; check arXiv 2608.05855.

**C4. Klepl et al.** In the paragraph citing `klepl2026abstractions`, after "...for parallel HPC applications.", add
> In the evaluated setting, direct generation of C code outperformed the user-guided optimization frameworks, and prompt specificity mattered more than whether the model worked directly in C/C++ or through these frameworks.

**C5. Research Gap, second paragraph.** Replace
> the thesis creates a benchmark with a comparison between four cases: generation without analysis tools, generation with precomputed DiscoPoP analyses, optional usage of MCP tools, and required usage of MCP tools in the beginning. The benchmark consists of OpenMP data-race repair and parallelization problems. The evaluation is based on the criteria of functional correctness, thread safety, generated OpenMP code structures, semantic equivalence, runtime efficiency, and tool usage strategies of the agent.

with
> the thesis creates a benchmark with a comparison between three access conditions: generation without analysis tools, generation with precomputed DiscoPoP analyses, and optional usage of MCP tools. Two variants require MCP usage: forced usage after an explicit setup step, and a workflow on precomputed analysis. The benchmark consists of 15 OpenMP data-race repair tasks and 34 parallelization tasks. The evaluation is based on functional correctness, data-race freedom, equivalence of program output with a reference, use of OpenMP directives, runtime efficiency, token consumption, and tool usage strategies of the agent.

**C6. Last paragraph of Related Work.** Replace
> The experimental study considers direct generation, full pre-computed information by DiscoPoP, optional and mandatory use of MCP tools.

with
> The experimental study considers direct generation, full pre-computed information by DiscoPoP, optional use of MCP tools, and two variants with mandatory MCP use.

---

## D. Chapter 4: Foundation

**D1. Definition of a successful repair.** Replace
> For this thesis, a race repair is considered successful if the patched program compiles and passes the necessary validation tests without triggering any of the configured race detectors.

with
> For this thesis, a race repair is considered successful if the patched program compiles, produces output equivalent to a trusted reference at one, two, and four worker threads, and triggers none of the configured race detectors. Parallelization tasks are checked at one and four workers and must additionally contain an OpenMP parallel directive.

**D2. Mandatory tool use.** Replace
> Namely, the use of tools is mandatory if the force\_mcp condition is specified within the experimental harness \parencite{mcp_tools_spec}.

with
> The benchmark defines the conditions itself: tool use is mandatory in the forced variants (`force_mcp` and `prepared_mcp`), which the benchmarking harness specifies. The MCP specification defines only the tool interface \parencite{mcp_tools_spec}.

**D3. Transport.** After the sentence about stdio and Streamable HTTP, add
> The server in this work runs as a local daemon reached through a proxy; this is a deployment choice, not part of the protocol.

**D4. Typo.** In the DiscoPoP paragraph, replace "an then" with "and then".

---

## E. Section 5.1 (new text, Chapter 5 "Approach")

Insert this section at the start of Chapter 5. It replaces the empty `\section{Overview of the Approach}` stub.

```latex
\section{Overview of the Approach}
\label{sec:approach-overview}

The approach connects DiscoPoP analysis with an LLM-based coding agent, so that the agent can repair and parallelize OpenMP code using evidence about data dependencies. Three elements make up the approach. DiscoPoP produces the analysis by profiling the program and recording the dependencies observed during its execution \parencite{li2015discopop}. A Model Context Protocol (MCP) server exposes selected parts of this analysis as tools that the agent can call during its work \parencite{mcp_tools_spec}. An independent validation oracle decides whether a repair is correct, so that the outcome does not depend on the agent's own assessment.

The central question is not only whether the agent receives analysis information, but also how that information is provided. Coding agents work in an interaction loop in which they plan, act, observe the result, and revise their solution \parencite{yao2023react}. Every observation enters the agent's context and is paid for in input tokens. Long contexts also affect how reliably a model uses the information they contain \parencite{liu2024lost}. The approach therefore compares different ways of delivering the same analysis.

The benchmark defines the following conditions for the agent:
\begin{itemize}
    \item \textbf{Direct:} the agent receives the source tree and the standard shell tools. No DiscoPoP information is available.
    \item \textbf{Full DiscoPoP:} the agent additionally receives the complete DiscoPoP output of the task, which is generated before the agent starts. The agent may read it, but no tool is offered for retrieving it.
    \item \textbf{MCP:} the agent receives the source tree and the DiscoPoP MCP server. It decides independently whether, when, and which tools to call.
    \item \textbf{Forced MCP:} the agent must use the MCP tools to set up DiscoPoP and to generate its analysis, and it is then asked to use the remaining tools to complete the task.
    \item \textbf{Prepared MCP:} the DiscoPoP output is already available in the workspace. The agent must work through the MCP tools on this prepared analysis, but does not repeat the setup or the profiling.
\end{itemize}
The first three conditions correspond to the research questions in Chapter~\ref{chap:introduction}, in which the agent's access to analysis is optional. The last two conditions make tool use mandatory. They separate the cost of producing the analysis from the cost of using it, which is relevant for the evaluation of resource efficiency.

The MCP server offers its capabilities as workflow-level tools rather than as one tool per analysis artifact. The tools cover the setup of a project (\texttt{prepare\_project\_analysis}), the collection of analysis data (\texttt{gather\_data}), the assessment of a candidate parallel region (\texttt{assess\_parallel\_region}), the diagnosis of failures that depend on the number of OpenMP threads (\texttt{triage\_parallel\_failure}), the functional validation of a repair (\texttt{validate\_parallel\_behavior}), the measurement of scaling behavior (\texttt{evaluate\_parallel\_performance}), and the management of patches (\texttt{manage\_patches}). Each tool returns a compact result together with an indication of the next useful step, so that the agent does not have to interpret the raw profiler files itself. The design of the individual tools is described in Section~\ref{sec:mcp-tool-design}.

Each repair is checked by a validation oracle that is separated from the agent. The agent works in its own workspace, while the hidden test files are copied only into a separate evaluator workspace, so the agent cannot change the oracle. The oracle compiles the program with Clang and the LLVM OpenMP runtime and runs it under Archer and ThreadSanitizer, which detect data races in OpenMP programs \parencite{atzeni2016archer,llvmtsan}. A repair is considered successful if the program compiles, produces output equivalent to a trusted reference at one, two, and four worker threads, and triggers none of the race detectors. Parallelization tasks are checked at one and four workers and must additionally contain an OpenMP parallel directive. This follows the definition of a data race as a pair of conflicting, unsynchronized memory accesses \parencite{openmp2021spec}.

During each run, the benchmark records the tokens consumed, the execution time, and every tool call with its result. These records allow the comparison of the conditions with respect to correctness, resource consumption, and tool usage, which are the criteria of the research questions. The same prompts and result files are used for both agent harnesses, OpenCode and Claude Code, so that the conditions can be compared independently of the harness. The workflow of an individual run is described in Section~\ref{sec:agent-workflow}, and the measurement design in Section~\ref{sec:measurement-design}.
```

---

## E2. Section 5.2 (new text, Chapter 5 "Approach")

Replace the empty `\section{Information Provision Strategies}` stub with the following.

```latex
\section{Information Provision Strategies}
\label{sec:information-provision}

The conditions of the benchmark differ in three respects: when the analysis becomes available, how much of it the agent receives, and who decides which part is used. These three aspects are varied in combination, so each condition is defined by its position on all three.

In the \emph{full DiscoPoP} condition, the analysis is produced before the agent starts and is placed in the workspace as the complete output of the profiler. The agent receives the path of this output in its prompt. The output contains the program structure (\file{Data.xml}), the static and dynamic dependencies (\file{static\_dependencies.txt} and \file{dynamic\_dependencies.txt}), a mapping from instruction identifiers to source lines (\file{instructionID\_to\_lineID\_mapping.txt}), and the abstract syntax tree (\file{ast\_dump.json}) \parencite{li2015discopop}. This form of delivery puts the full selection problem on the agent: it must find the relevant entries, resolve the identifiers, and interpret the format. For a representative task, the output occupies about 316\,KB on disk, of which the dependency files account for only about 3\,KB, while the structural files are considerably larger. The agent decides what to read, but any entry it opens enters its context.

The \emph{MCP} condition also makes the analysis available before the first step, but the agent obtains it through tool calls. The server provides eight workflow-level tools in its default configuration (Section~\ref{sec:approach-overview}). The design follows a stated rationale: every exposed tool schema is placed in the agent's context on each turn, so the default set is kept small, and tools that duplicate the result of a workflow tool are omitted \parencite{mcp_tools_spec}. Each workflow tool returns a summary of the evidence together with the next useful step, which lets the agent retrieve only the information relevant to its current decision. The low-level tools that expose raw analysis data are part of the complete server but are not used in the benchmark.

The two mandatory variants change only the third aspect. In the \emph{forced MCP} condition, the agent must first call the setup tool and generate the analysis itself, and it is then asked to use the remaining tools. In the \emph{prepared MCP} condition, the same tools are available, but the analysis has already been generated, and the agent is asked not to repeat the setup. Forced MCP therefore includes the cost of producing the analysis in the agent's work, whereas prepared MCP does not. Both variants keep the decision about individual tool calls with the agent, so that the variants differ in obligation, not in the available content.

The four design choices above are intended to isolate the effect of the delivery form. All five conditions use the same common prompt, which describes the repository, the task, and the expected verification steps. Only a short block at the end of the prompt names the condition and states the analysis that is available. The source tree, the build configuration, and the validation oracle are identical across conditions.

Two properties of this design matter for the interpretation of the results. First, the position of relevant information within a long input affects how well a model uses it \parencite{liu2024lost}, so the full output and the tool results are compared not only by size but by how early and how selectively the agent encounters them. Second, the interface through which an agent accesses its environment influences its performance \parencite{yang2024sweagent}, which is why the tool design is treated as part of the approach rather than as a technical detail. The measurement of the resulting costs is described in Section~\ref{sec:measurement-design}.
```

---

## E3. Section 5.3 (new text, Chapter 5 "Approach")

Replace the empty `\section{MCP Tool Design}` stub with the following. The table uses `tabularx` and `booktabs`, both already loaded in the preamble.

```latex
\section{MCP Tool Design}
\label{sec:mcp-tool-design}

The MCP server is the interface through which the agent accesses DiscoPoP. Its design follows from the observation that the agent cannot interpret raw profiler output efficiently. Each tool therefore answers one decision of the repair workflow and returns a bounded result. The tools are described to the agent through a name, a short description, and a JSON Schema for the input \parencite{mcp_tools_spec}. Table~\ref{tab:mcp-tools} lists the eight tools of the default configuration.

\begin{table}[H]
    \centering
    \caption{Workflow tools of the default MCP configuration.}
    \label{tab:mcp-tools}
    \begin{tabularx}{\textwidth}{>{\ttfamily}l X}
        \toprule
        \textbf{Tool} & \textbf{Decision supported} \\
        \midrule
        prepare\_project\_analysis & Creates the DiscoPoP build and run configuration of a project. \\
        gather\_data & Collects runtime dependencies and identifies parallelization opportunities. \\
        triage\_parallel\_failure & Diagnoses failures that depend on the number of OpenMP workers and ranks likely shared-state causes. \\
        assess\_parallel\_region & Judges whether one OpenMP region is safe and names the data-sharing action it needs. \\
        validate\_parallel\_behavior & Checks a repair against a one-worker baseline over repeated multi-worker runs. \\
        evaluate\_parallel\_performance & Measures the scaling of a representative workload. \\
        run\_auto\_tuning & Measures generated parallelization candidates and returns the fastest valid combination. \\
        manage\_patches & Lists, applies, rolls back, or clears generated patches. \\
        \bottomrule
    \end{tabularx}
\end{table}

Three design decisions shape these tools. The first concerns the granularity of the output. The assessment tool returns a verdict, a ranked list of hazards, and candidate actions instead of the dependencies from which they were derived. The validation tool returns a pass or fail result with compact divergence evidence instead of the complete output of each run. This restricts what enters the agent's context to what supports the next decision.

The second decision concerns the order of the workflow. Some tools depend on the results of others: \texttt{gather\_data} requires the setup tool, and \texttt{run\_auto\_tuning} and \texttt{manage\_patches} require the data collected by \texttt{gather\_data}. These dependencies are stated in the tool descriptions, so that the agent can select the next step from the description alone. The descriptions also name the intended position of a tool in the workflow; for example, the failure triage tool is to be used first when a parallel task is wrong or unstable, and the tuning tool only after correctness has been established. Tools that change source files are marked as such, and the read-only tools carry a corresponding annotation.

The third decision concerns the size of the tool set. Every tool schema is placed in the agent's context on each turn, so tools that expose the same information as a workflow tool at a lower level are left out of the default configuration. The low-level tools for comparing threaded executions, diagnosing correctness, and tracing symbol slices are available only when the server is started with the complete tool set. The benchmark uses the default set.

The schemas also reflect the way models produce tool calls. Models frequently emit every argument as a string, for example \texttt{"true"} for a boolean or \texttt{"130"} for an integer. The MCP SDK rejects such calls before the handler runs, and the agent receives an error that does not distinguish a type mismatch from an unavailable tool. The server therefore coerces arguments towards the declared schema before validation. A string \texttt{"true"} in a boolean field has exactly one meaning, so the coercion removes an error without changing the semantics of the call. In one measured benchmark run, every call of the tuning tool with \texttt{apply=true} was rejected this way, so no result was applied. This is why the coercion is part of the design rather than an implementation detail.

The hidden test suite of the benchmark is available only to the evaluator. The validation tool is a repair aid available to the agent, and it does not replace the oracle described in Section~\ref{sec:approach-overview}. The agent cannot access the hidden tests, so a repair that passes the agent's own validation can still fail the evaluation. This separation keeps the measured correctness independent of the tool design.

The server runs as a local daemon, and the client connects to it through a proxy. The benchmark selects the tool set with a command-line option, so that the same daemon implementation serves both the default and the complete configuration.
```

---

## E4. Section 5.4 (new text, Chapter 5 "Approach")

Replace the empty `\section{Agent Interaction Workflow}` stub with the following.

```latex
\section{Agent Interaction Workflow}
\label{sec:agent-workflow}

Each run follows the same sequence of stages, independent of the experimental condition. The sequence starts with the preparation of the workspace. The agent receives a copy of the task's source tree in which the build directory, the hidden tests, the DiscoPoP output, and the version-control metadata are excluded. The copy is the only location the agent can modify.

In the two conditions that use precomputed analysis, the DiscoPoP stage runs before the agent starts. In the full DiscoPoP condition, the analysis is generated in the workspace and its path is given to the agent. In the prepared MCP condition, the output of the corresponding full DiscoPoP run is copied into the workspace, and the analysis is not generated again. In the direct condition and in the MCP conditions, no analysis is generated in advance. The MCP server is enabled only in the three MCP conditions, so that the other conditions cannot access it.

The agent is then invoked once with the prompt of its condition. The benchmark supports two agent harnesses, OpenCode and Claude Code. Both run the agent in non-interactive mode and write a structured event stream, from which the tokens consumed and the tool calls made are extracted. The MCP availability reported by the harness is recorded for each invocation, including whether the server was advertised and which tools it offered. This distinguishes a server that was not reachable from an agent that chose not to call its tools.

After the agent finishes, the modified workspace is evaluated. The evaluator copies the workspace into a separate location, restores the hidden tests there, and runs the build, the correctness checks, and the race detectors described in Section~\ref{sec:approach-overview}. The agent's workspace is not touched by the evaluation. If the evaluation fails, the benchmark starts one continuation turn in the same agent session. The agent receives the complete diagnostic output of the evaluator and is asked to repair the existing code rather than to restart the task. The number of turns is limited to two, so that an unsuccessful run has at most one remediation step. This feedback is the same for all conditions, which keeps the remediation step comparable across them. The tokens and latency of all turns are summed, and the event streams of all turns are retained.

The result of a run is the difference between the original source tree and the final workspace, stored as a unified diff. The performance of the repair is measured only after the correctness checks have passed, so that a faster but incorrect version cannot be recorded as a result.

This workflow is a standard interaction loop in which the agent plans, acts, observes the result of its action, and revises its solution \parencite{yao2023react}. The benchmark differs from an open-ended interaction in two respects. The evaluator, rather than the agent, decides when the task is complete. The observations that the agent receives after its first attempt are limited to the evaluator's captured output and do not include the workspace of the evaluator. The measurement of the costs of this loop is described in Section~\ref{sec:measurement-design}.
```

---

## E5. Section 5.5 (new text, Chapter 5 "Approach")

Replace the empty `\section{Benchmark and Measurement Design}` stub with the following. Uses the citation `efron1993bootstrap`, whose bib entry is given in F3.

```latex
\section{Benchmark and Measurement Design}
\label{sec:measurement-design}

The benchmark consists of 49 OpenMP tasks, which are divided into two groups. The first group contains 15 data-race repair tasks, taken from DataRaceBench and one OmpSCR dependency-loop program. Each of these tasks contains a known race that the agent must remove while preserving the parallel work. The second group contains 34 parallelization tasks, which provide a serial program as the starting point. These consist of 30 PolyBench/C kernels, the miniMD molecular dynamics proxy application, the Mantevo HPCCG conjugate-gradient mini-application, and two Rodinia benchmarks: the hotspot and the LU decomposition programs. For these tasks, the agent must introduce OpenMP parallelism, and the validation checks that the output is preserved and that a parallel directive is present. Each task is run once in each of the five conditions described in Section~\ref{sec:information-provision}.

The measurements answer the research questions as follows. Solution correctness is the outcome of the evaluator described in Section~\ref{sec:agent-workflow}, that is, whether the repair passes the race detectors and the output comparison at one, two, and four workers. The token consumption of a run is recorded in several components: the uncached input, the total input including cache reads and writes, the output, and any reasoning tokens. The total of all components is reported as the principal measure of consumption, because the cache components reflect how the provider charges for repeated context. The execution time of the agent is the sum of the durations of all agent invocations, measured from the submission of the prompt until the invocation returns, including the execution of tools. The evaluator and the DiscoPoP stages are excluded from this value, so that it reflects the cost of the agent's work. Tool usage is counted from the event stream, separately for each MCP tool and for the number of invocations in which the server was advertised.

The runtime of the generated parallel code is measured separately from the correctness checks. Each candidate and its reference are compiled with the same compiler and optimization flags, independently of the candidate's build configuration. Before any timing, the output of the candidate is compared with that of the reference at each measured workload. Timing is then performed in paired rounds. Within each round, the candidate and the reference run in randomized order, and each round averages several process invocations. Two untimed warmup invocations precede the measured rounds. The speedup is the median of the per-round ratios, and its uncertainty is expressed by a 95\% percentile bootstrap interval over the paired rounds \parencite{efron1993bootstrap}, as defined in Section~\ref{sec:confidence-intervals}. The interval determines the verdict: the speedup is reported as above one or below one only if the interval lies entirely on one side of one; otherwise it is reported as inconclusive. For the repair tasks, the same ratio is additionally converted into a binary performance point against a threshold of 0.9.

Two workloads are used for each parallelization task. The first is the original small configuration of the program. The second is a larger configuration, calibrated so that the reference reaches approximately 100\,ms. Calibration uses a bounded list of candidate sizes, and a calibration that does not reach the target is flagged explicitly rather than accepted silently. The calibrated workload is recorded in a plan file and reused by all conditions for the same task, so that the four conditions are compared on identical input. End-to-end wall time is reported for every task, which includes process launch and runtime startup. For the PolyBench kernels, the time of the kernel region alone is additionally reported, using a timer placed inside the benchmark program.

The design has several limitations, which are discussed in Chapter~\ref{chap:evaluation}. Each condition is run once per task, so the variation between runs of the same agent is not captured by the design. The measurements are made on a single machine, so the absolute timings are not comparable across machines. The bootstrap interval describes the sampling uncertainty within one measurement session, not the variation between sessions or the bias introduced by the environment.
```

---

## E6. Chapter 6: Evaluation (new text)

Replace the chapter stub `\chapter{Evaluation}` and its empty sections with the following. Keep the existing `\label{chap:evaluation}`, which Section 5.5 references.

Numbers come from the most recent complete run (all four conditions) of each of the 47 tasks that have been executed. The two tasks added later (`mantevo_hpccg`, `rodinia_lud`) have not been run and are not included. The `prepared_mcp` condition has only two runs, so it is reported separately and not in Table~\ref{tab:main-results}.

```latex
\chapter{Evaluation}
\label{chap:evaluation}

This chapter reports the evaluation of the approach described in Chapter~5. It first describes the experimental setup and the tasks, then the metrics, the results, their interpretation, and the limitations of the design.

\section{Experimental Setup}
\label{sec:exp-setup}

The experiments use the workflow of Section~\ref{sec:agent-workflow}. Each task is run in the direct condition, in the full DiscoPoP condition, in the optional MCP condition, and in the forced MCP condition. The prepared MCP condition was run for two tasks only. The MCP server uses the default tool set described in Section~\ref{sec:mcp-tool-design}. Each run starts from a clean copy of the task's source tree. Correctness is judged by the evaluator, and parallel performance is measured with the paired-round procedure of Section~\ref{sec:measurement-design}. The machine, compiler versions, and agent configuration used for each run are recorded in the run directory. % TODO: state the agent harness and model used for the runs

\section{Benchmark Dataset}
\label{sec:dataset}

The benchmark has 49 tasks in two groups. The repair group contains 15 tasks: 14 DataRaceBench programs with a known data race and one OmpSCR dependency loop (\texttt{loopb\_bad2}). The parallelization group contains 34 tasks: 30 PolyBench/C kernels, the miniMD and HPCCG Mantevo applications, and the Rodinia hotspot and LU decomposition programs. Of these, 47 tasks have been executed under all conditions. The tasks \texttt{mantevo\_hpccg} and \texttt{rodinia\_lud} were added after the experiments and are not yet part of the results.

\section{Metrics and Methodology}
\label{sec:metrics}

The metrics follow Section~\ref{sec:measurement-design}. Correctness is the pass rate of the evaluator. Resource use is the total number of tokens, including cached input, and the agent latency. Tool usage is the number of tasks in which the agent called an MCP tool, and the number and kind of calls. Parallel performance is the speedup of the candidate with four workers relative to the serial reference. It is reported as a point estimate with its 95\% confidence interval, written as \emph{estimate [lower, upper]}, and the verdict above one, below one, or inconclusive is derived from that interval (Section~\ref{sec:confidence-intervals}). For repair tasks, the binary performance point is also reported.

Each condition is compared with the direct condition on the same tasks. The results are descriptive: each task was run once per condition. Across tasks, paired Wilcoxon signed-rank tests compare each condition with the direct condition, and they are reported together with the results. Medians are reported because the token totals are highly skewed; the miniMD task alone uses between 1.8 and 8.5 million tokens under the four conditions.

\section{Main Results}
\label{sec:main-results}

Table~\ref{tab:main-results} summarizes the four conditions.

\begin{table}[H]
    \centering
    \caption{Main results over the 47 executed tasks. Speedups are the four-worker candidate relative to the serial reference, for the 30 tasks where the comparison is available.}
    \label{tab:main-results}
    \begin{tabularx}{\textwidth}{Xccccc}
        \toprule
        \textbf{Condition} & \textbf{Passed} & \textbf{Median tokens} & \textbf{Median latency} & \textbf{Tasks using MCP} & \textbf{Median speedup (above / below / inconclusive)} \\
        \midrule
        Direct & 46/47 & 194\,k & 44\,s & 0 & 2.28 (25 / 4 / 1) \\
        Full DiscoPoP & 46/47 & 308\,k & 55\,s & 0 & 1.95 (23 / 7 / 0) \\
        Optional MCP & 46/47 & 285\,k & 53\,s & 0 & 2.14 (25 / 5 / 0) \\
        Forced MCP & 46/47 & 547\,k & 89\,s & 47/47 & 2.37 (26 / 4 / 0) \\
        \bottomrule
    \end{tabularx}
\end{table}

\paragraph{Correctness.} All four conditions pass the same 46 of 47 tasks. The single failure, \texttt{loopb\_bad2}, is not repaired in any condition. Among the repair tasks, the performance point is awarded in 12 of 14 direct runs, 7 of 14 full DiscoPoP runs, 9 of 14 optional MCP runs, and 10 of 14 forced MCP runs, for the runs where a point is reported. These counts are small and are not tested.

\paragraph{Resource use.} The per-task token ratio against the direct condition has a median of 1.40 for the full DiscoPoP condition, 1.39 for the optional MCP condition, and 2.26 for the forced MCP condition (Figure~\ref{fig:token-ratio}). The full DiscoPoP total is higher than the direct total in 33 of 47 tasks (Wilcoxon signed-rank test, $p=0.004$). The forced MCP total is higher in 44 of 47 tasks ($p<0.001$). The median latency increases in the same order.

\paragraph{Tool usage.} In the optional MCP condition, the agent called no MCP tool in any of the 47 tasks, even though the server was connected and its tools were advertised in every invocation. Its per-task token ratio against the direct condition has a median of 1.39, and it is higher in 35 of 47 tasks ($p=0.011$). Because no tool was called, this difference is attributable to the advertised tool schemas and the changed prompt, not to the analysis itself. In the forced condition, the agent called 299 tools in total, with a mean of 6.4 calls per task. The most frequent tools were \texttt{gather\_data} (73 calls), \texttt{assess\_parallel\_region} (66), \texttt{prepare\_project\_analysis} (62), and \texttt{validate\_parallel\_behavior} (49) (Figure~\ref{fig:tool-usage}). The tools \texttt{run\_auto\_tuning} (4 calls) and \texttt{manage\_patches} (14) were rarely used.

\paragraph{Parallel performance.} Across the 30 tasks where the four-worker comparison is available, the median speedup is 2.28 in the direct condition, 1.95 in the full DiscoPoP condition, 2.14 in the optional MCP condition, and 2.37 in the forced MCP condition. The confidence intervals classify most tasks as above one in every condition. The tasks that are slower than the serial reference, \texttt{polybench\_durbin}, \texttt{polybench\_jacobi\_1d\_imper}, and \texttt{polybench\_reg\_detect}, are slower in all conditions. Some tasks differ strongly between conditions. In the full DiscoPoP condition, \texttt{polybench\_floyd\_warshall} and \texttt{polybench\_lu} are below one, while they are above one in the other conditions. In the optional MCP condition, \texttt{polybench\_trmm} has a ratio of 0.14, which is an outlier that the other three conditions do not show. The miniMD and \texttt{polybench\_bicg} tasks have no four-worker comparison in the data.

\section{Result Analysis}
\label{sec:analysis}

\begin{figure}[htbp]
    \centering
    \includegraphics[width=0.8\textwidth]{figures/fig_tokens_per_condition}
    \caption{Total tokens per task under each condition. Each point is one task; the boxes show the quartiles. The vertical axis is logarithmic.}
    \label{fig:tokens-per-condition}
\end{figure}

\begin{figure}[htbp]
    \centering
    \includegraphics[width=0.8\textwidth]{figures/fig_token_ratio_vs_direct}
    \caption{Token consumption of each condition relative to the direct condition, per task (log scale, $n=47$). The line at 1 marks equal consumption.}
    \label{fig:token-ratio}
\end{figure}

\begin{figure}[htbp]
    \centering
    \includegraphics[width=0.65\textwidth]{figures/fig_speedup_heatmap}
    \caption{Four-worker speedup of each candidate over the serial reference, for the 30 tasks with a comparison in all conditions. Blue cells are faster than the reference, red cells slower.}
    \label{fig:speedup-heatmap}
\end{figure}

\begin{figure}[htbp]
    \centering
    \includegraphics[width=0.8\textwidth]{figures/fig_tool_usage_forced}
    \caption{MCP tool usage in the forced condition: total calls (bars) and number of tasks in which each tool was used (hatched).}
    \label{fig:tool-usage}
\end{figure}

The results do not show a benefit of analysis access on correctness. All conditions solve the same tasks, and the one unsolved task is unsolved in all of them. The analysis is therefore not the limiting factor for these tasks in the form it was provided. Because all conditions are at the ceiling (46 of 47 tasks), the design cannot detect a correctness benefit of analysis access; the correctness comparison is limited to the one unsolved task and to the performance points.

The results do show a cost. Providing the full analysis output increases token use (per-task median ratio 1.40), and the forced MCP protocol increases it more strongly (median ratio 2.26; Figure~\ref{fig:token-ratio}). The forced protocol also increases latency, from a median of 44\,s to 89\,s. A plausible source of this cost is the setup and analysis calls that the agent makes before it edits the code, together with the context added by their results. The present data do not separate these components, so this explanation remains a hypothesis.

The optional MCP condition is the most informative negative result. The agent never called the tools when the choice was its own, and the token overhead, which is significant across tasks, appears without any use of the analysis. This indicates that, in this setting, the tools are not adopted without an explicit instruction, and that their presence alone increases consumption. Whether a different prompt or a different tool description would change this behavior is not tested here.

For parallel performance, no condition changes the four-worker speedup in a statistically detectable way. The paired differences from the direct condition, on the log2 scale, have medians of $-0.02$ (full DiscoPoP), $-0.01$ (optional MCP), and $+0.01$ (forced MCP), with Wilcoxon signed-rank $p$ values of 0.25, 0.56, and 0.78. The spread across tasks (Figure~\ref{fig:speedup-heatmap}) is much larger than these differences. Individual candidates show large differences that are precise within their own measurement. The optional MCP candidate of \texttt{polybench\_trmm} runs at $0.141$ [$0.138$, $0.155$]. Its interval is narrow, so this is a reliable measurement of a slowdown in that candidate, not measurement noise. The uncertainty that matters for comparing conditions lies between candidates: for \texttt{polybench\_lu}, the forced MCP candidate gives $4.714$ [$4.293$, $5.593$], while the full DiscoPoP candidate gives $0.708$ [$0.685$, $0.781$]. Each condition contributes one candidate per task, so these intervals cannot establish that one condition generally produces faster code (Section~\ref{sec:confidence-intervals}).

Research question RQ4 is answered only partially. The data show which tools the agent selects when it is required to use them, but the benchmark does not vary the level of detail of the tools, and no run used the complete tool set.

\section{Threats to Validity}
\label{sec:threats}

Several limitations affect the interpretation of the results. Each task is run once per condition, so the variation between runs of the same agent is not measured. The conclusions about individual tasks, especially the performance outliers, are therefore tentative. The machine used for timing is a single environment, so absolute speedups are not comparable with other systems. The prepared MCP condition has two runs only and is not part of the comparison. The optional MCP result depends on the wording of the prompt and the tool descriptions, which were fixed for all runs. The forced protocol is an obligation imposed by the benchmark, so its results describe the cost of required use rather than the value of voluntary use. Finally, the study covers a single benchmark of OpenMP tasks and one class of coding agent configuration, and the results may not transfer to other languages, tasks, or models.
```

---

## E7. Chapter 4: Confidence intervals and the bootstrap (new subsection)

Insert at the end of Chapter 4 (after the `\section{Model Context Protocol}` block, before `\chapter{Approach}`). Uses `efron1993bootstrap` from F3.

```latex
\section{Confidence Intervals and the Bootstrap}
\label{sec:confidence-intervals}

A confidence interval (CI) gives a range of plausible values for a quantity at a stated confidence level. A 95\% CI comes from a procedure that contains the true value in about 95\% of repeated samples. It describes precision, not the probability that the true value lies in this particular interval. Here, estimates are written as \emph{estimate [lower, upper]}, for example $1.322$ [$1.311$, $1.328$].

The bootstrap approximates an estimate's distribution by resampling the data with replacement \parencite{efron1993bootstrap}. The percentile bootstrap takes the 2.5th and 97.5th percentiles of 2000 resampled estimates as the limits.

Speedups are paired: within each round, candidate and reference run alternately, so drift in machine state affects both. The reported speedup is the median of the per-round ratios, and the bootstrap resamples rounds, which preserves the pairing.

A speedup is above one if the interval's lower limit exceeds one, below one if its upper limit is below one, and inconclusive otherwise.

The interval covers only the sampling uncertainty of timing one candidate on one machine in one session. It does not cover variation between the programs an agent produces, or between sessions. Comparing conditions therefore requires repeated agent runs per condition. Non-overlapping intervals indicate a difference; overlapping intervals do not establish equality.
```

---

## F. Bibliography

**F1.** Remove one of the two identical `@misc{cppconcurrency, ...}` entries.

**F2.** Bantel et al. (`bantel2026prompts`): the entry gives Springer DOI 10.1007/978-3-032-27676-6_2. The arXiv version is 2602.22240, same authors and title. Check the DOI and cite the version you read.

---

**F3.** Add this entry to `references.bib` (used by Section 5.5). It is a book; verify the publisher and year against your library before submission.

```bibtex
@book{efron1993bootstrap,
  author    = {Efron, Bradley and Tibshirani, Robert J.},
  title     = {An Introduction to the Bootstrap},
  publisher = {Chapman and Hall/CRC},
  year      = {1993}
}
```

---

## G. Still open (not changed by this file)

- Chapter 3 (Contribution) is still a placeholder; it must match the three access conditions and two variants.
- Chapter 4 DiscoPoP details not verified: the line format of `static_dependencies.txt`, the path `.discopop/explorer/patterns.json`, and `discopop_patch_generator`.
- Chen et al. 2023 (data race detection with LLMs): not re-checked.
- The labels `sec:mcp-tool-design`, `sec:agent-workflow`, `sec:measurement-design` in Section 5.1 point to sections not yet written; LaTeX will show "??" until they exist.
