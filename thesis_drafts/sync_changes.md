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
> The benchmark comprises 47 OpenMP tasks, 15 data-race repair tasks and 32 parallelization tasks. A coding agent solves these tasks under three access conditions:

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
> The evaluation examines solution correctness, token consumption, execution time, the runtime of the generated parallel code, and tool usage across the 47 OpenMP tasks.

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
> the thesis creates a benchmark with a comparison between three access conditions: generation without analysis tools, generation with precomputed DiscoPoP analyses, and optional usage of MCP tools. Two variants require MCP usage: forced usage after an explicit setup step, and a workflow on precomputed analysis. The benchmark consists of 15 OpenMP data-race repair tasks and 32 parallelization tasks. The evaluation is based on functional correctness, data-race freedom, equivalence of program output with a reference, use of OpenMP directives, runtime efficiency, token consumption, and tool usage strategies of the agent.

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

## F. Bibliography

**F1.** Remove one of the two identical `@misc{cppconcurrency, ...}` entries.

**F2.** Bantel et al. (`bantel2026prompts`): the entry gives Springer DOI 10.1007/978-3-032-27676-6_2. The arXiv version is 2602.22240, same authors and title. Check the DOI and cite the version you read.

---

## G. Still open (not changed by this file)

- Chapter 3 (Contribution) is still a placeholder; it must match the three access conditions and two variants.
- Chapter 4 DiscoPoP details not verified: the line format of `static_dependencies.txt`, the path `.discopop/explorer/patterns.json`, and `discopop_patch_generator`.
- Chen et al. 2023 (data race detection with LLMs): not re-checked.
- The labels `sec:mcp-tool-design`, `sec:agent-workflow`, `sec:measurement-design` in Section 5.1 point to sections not yet written; LaTeX will show "??" until they exist.
