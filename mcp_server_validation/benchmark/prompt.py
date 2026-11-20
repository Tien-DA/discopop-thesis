from benchmark.case import BenchmarkCase

class TaskPromptBuilder:
    # ==================================================================
    # COMMON PROMPT
    # ==================================================================

    @staticmethod
    def _build_common(
        case: BenchmarkCase,
    ) -> str:
        return f""" 
        
You are an expert software engineer. You are working on this repository:{case.workspace}
Your task is:{case.task}
You have access to the repository source code and may use the available development tools.
Your goal is to solve the task by modifying the repository.
You should:
    - Inspect the relevant source code and build configuration.
    - Use available program-analysis information when useful.
    - Identify the cause of the problem.
    - Implement the necessary fix directly in the repository.
    - Build the project when possible.
    - Use build results to verify your implementation.
    - Fix compilation failures caused by your implementation.
Keep the changes focused on the task.
Additional instructions:
    - Do not modify unrelated functionality or files.
    - Do not modify test data unless required by the task.
    - Preserve existing interfaces unless the task requires otherwise.
Do not just describe the solution.
Modify the source code directly in the repository.
Leave the repository in a working state with the task solved.
The validation suite is intentionally unavailable in this workspace. Do not try to
find, access, or modify it. You may create focused, temporary tests or standalone
test harnesses to check your own hypotheses; keep them outside `tests/`, do not
recreate the hidden suite, and remove them before you finish. If the evaluator
reports a named failed behavior after an attempt, treat that behavior as a concrete
requirement and use a small self-authored test to validate your repair.
"""

    # ==================================================================
    # DIRECT
    # ==================================================================

    def build_direct(
        self,
        case: BenchmarkCase,
    ) -> str:
        """
        Build the DIRECT baseline prompt.

        The agent has access to the repository source code but no
        DiscoPoP information.
        """

        common = self._build_common(case)

        return common + """
BENCHMARK CONDITION:
You are working in the DIRECT condition.
No DiscoPoP analysis or DiscoPoP MCP server is available in this workspace.
"""

    # ==================================================================
    # FULL DISCOPOP
    # ==================================================================

    def build_full_discopop(
        self,
        case: BenchmarkCase,
    ) -> str:
        common = self._build_common(case)

        discopop_path = case.workspace / ".discopop"

        return common + f"""
BENCHMARK CONDITION:
You are working in the FULL_DISCOPOP condition.
In addition to the repository source code, DiscoPoP analysis is available in: {discopop_path}
The DiscoPoP MCP server is not available in this workspace. Use the available
analysis when it is useful to understand, repair, or validate the task.
"""

    # ==================================================================
    # MCP
    # ==================================================================

    def build_mcp(
        self,
        case: BenchmarkCase,
    ) -> str:
        common = self._build_common(case)

        return common + """
BENCHMARK CONDITION:
You are working in the MCP condition.
The DiscoPoP MCP server is enabled. Use its tools when they are useful to
understand, repair, or validate the task. Decide independently whether to use
them, which tools to use, and how much analysis the task needs.
"""

    # ==================================================================
    # PREPARED MCP
    # ==================================================================

    def build_prepared_mcp(
        self,
        case: BenchmarkCase,
    ) -> str:
        common = self._build_common(case)

        discopop_path = case.workspace / ".discopop"

        return common + f"""
BENCHMARK CONDITION:
You are working in the PREPARED_MCP condition.
The DiscoPoP MCP server is enabled. DiscoPoP has already been set up and analyzed
for this workspace, and its prepared output is available in: {discopop_path}
You must use the MCP tools to solve this task. The DiscoPoP setup and analysis are
already prepared: do not call any MCP tool that prepares DiscoPoP or generates its
analysis again, and do not run DiscoPoP instrumentation or profiling yourself.
Use the remaining MCP tools that work on the prepared analysis, guided by their
descriptions and the evidence they return, to complete the task.
Choose the tools and subsequent steps that fit the task.
"""

    def build_force_mcp(
        self,
        case: BenchmarkCase,
    ) -> str:
        common = self._build_common(case)

        return common + """
BENCHMARK CONDITION:
You are working in the FORCE_MCP condition.
The DiscoPoP MCP server is enabled. You must use its tools to solve this task.
First, call the appropriate MCP tools to set up DiscoPoP and generate analysis
for this workspace. Then, make an effort to use the remaining MCP tools to
complete the task, guided by their descriptions and the evidence they return.
Choose the tools and subsequent steps that fit the task.
"""
