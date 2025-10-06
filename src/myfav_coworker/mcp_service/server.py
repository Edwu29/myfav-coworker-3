"""FastMCP server implementation for test plan generation tools."""

import json
from typing import Any, Optional

from fastmcp import FastMCP

from ..diff_analyzer import DiffAnalyzer
from ..test_executor import TestExecutor
from ..test_generator import TestPlanGenerator, TestPlan


# Create the FastMCP server
mcp = FastMCP("myfav-coworker")


def create_mcp_server() -> FastMCP:
    """
    Create and configure the FastMCP server.

    Returns:
        Configured FastMCP server instance
    """
    return mcp


@mcp.tool()
async def analyze_diff(
    base_branch: str = "main",
    target_branch: str = "HEAD",
    repo_path: Optional[str] = None,
    programming_language: Optional[str] = None,
) -> dict[str, Any]:
    """
    Analyze git diff between branches and generate a comprehensive test plan.

    This tool performs a complete analysis of code changes and generates
    an AI-powered test plan with executable test cases.

    Args:
        base_branch: The base branch to compare against (default: "main")
        target_branch: The target branch with changes (default: "HEAD")
        repo_path: Path to the git repository (REQUIRED - must specify the repository to analyze)
        programming_language: Filter analysis to specific language (optional)

    Returns:
        Complete test plan including:
        - test_plan_id: Unique identifier for the test plan
        - summary: Summary of changes
        - diff_summary: Statistics about the diff
        - test_cases: List of generated test cases
        - coverage_analysis: Test coverage information
        - risk_assessment: Risk analysis of the changes
    """
    try:
        # Validate repo_path is provided
        if not repo_path:
            return {
                "error": "repo_path parameter is required. Please specify the path to your git repository.",
                "test_plan_id": None,
                "summary": "Error: repo_path not provided",
                "test_cases": [],
            }

        # Initialize analyzer
        analyzer = DiffAnalyzer(repo_path=repo_path)

        # Analyze the diff
        diff_analysis = analyzer.analyze_diff(base_branch, target_branch)

        # Filter by language if specified
        if programming_language:
            diff_analysis.files_changed = [
                fc
                for fc in diff_analysis.files_changed
                if fc.language.lower() == programming_language.lower()
            ]
            diff_analysis.languages = {programming_language.lower()}

        # Generate test plan using Pydantic AI
        generator = TestPlanGenerator()
        test_plan = await generator.generate_test_plan(diff_analysis)

        # Convert to dict for MCP response
        # Include both nested and flattened structure for compatibility
        result = {
            "test_plan_id": test_plan.test_plan_id,
            "summary": test_plan.summary,
            # Flattened fields (required by TestPlan model for execute_tests)
            "files_changed": test_plan.files_changed,
            "lines_added": test_plan.lines_added,
            "lines_removed": test_plan.lines_removed,
            # Nested structure (for better readability in responses)
            "diff_summary": {
                "files_changed": test_plan.files_changed,
                "lines_added": test_plan.lines_added,
                "lines_removed": test_plan.lines_removed,
            },
            "test_cases": [
                {
                    "id": tc.id,
                    "type": tc.type.value,
                    "priority": tc.priority.value,
                    "description": tc.description,
                    "framework": tc.framework.value,
                    "test_script": tc.test_script,
                    "expected_result": tc.expected_result,
                    "test_data": tc.test_data,
                    "file_path": tc.file_path,
                    "affected_components": tc.affected_components,
                }
                for tc in test_plan.test_cases
            ],
            "coverage_analysis": test_plan.coverage_analysis,
            "risk_assessment": test_plan.risk_assessment,
            "estimated_duration_minutes": test_plan.estimated_duration_minutes,
        }

        return result

    except Exception as e:
        return {
            "error": str(e),
            "test_plan_id": None,
            "summary": f"Failed to analyze diff: {str(e)}",
            "test_cases": [],
        }


@mcp.tool()
async def execute_tests(
    test_plan_json: str,
    parallel: bool = False,
    base_url: Optional[str] = None,
) -> dict[str, Any]:
    """
    Execute test cases from a test plan.

    This tool runs the generated test cases using appropriate test frameworks
    and returns detailed execution results.

    Args:
        test_plan_json: JSON string containing the test plan (from analyze_diff)
        parallel: Whether to run tests in parallel (default: False)
        base_url: Base URL for API/UI tests (optional)

    Returns:
        Test execution results including:
        - test_plan_id: ID of the executed test plan
        - total_tests: Total number of tests executed
        - passed_tests: Number of tests that passed
        - failed_tests: Number of tests that failed
        - success_rate: Success rate percentage
        - execution_time_ms: Total execution time
        - test_results: Detailed results for each test
        - execution_logs: Execution logs
    """
    try:
        # Parse the test plan from JSON
        test_plan_dict = json.loads(test_plan_json)
        test_plan = TestPlan.model_validate(test_plan_dict)

        # Initialize executor
        executor = TestExecutor(base_url=base_url)

        # Execute the test plan
        execution_result = await executor.execute_test_plan(
            test_plan, parallel=parallel
        )

        # Convert to dict for MCP response
        result = {
            "test_plan_id": execution_result.test_plan_id,
            "start_time": execution_result.start_time.isoformat(),
            "end_time": execution_result.end_time.isoformat(),
            "total_tests": execution_result.total_tests,
            "passed_tests": execution_result.passed_tests,
            "failed_tests": execution_result.failed_tests,
            "skipped_tests": execution_result.skipped_tests,
            "success_rate": execution_result.success_rate,
            "total_execution_time_ms": execution_result.total_execution_time_ms,
            "test_results": [
                {
                    "test_id": tr.test_id,
                    "passed": tr.passed,
                    "execution_time_ms": tr.execution_time_ms,
                    "output": tr.output,
                    "error": tr.error,
                    "coverage_data": tr.coverage_data,
                }
                for tr in execution_result.test_results
            ],
            "execution_logs": execution_result.execution_logs,
            "coverage_summary": execution_result.coverage_summary,
        }

        # Cleanup
        await executor.cleanup()

        return result

    except json.JSONDecodeError as e:
        return {
            "error": f"Invalid JSON in test_plan_json: {str(e)}",
            "total_tests": 0,
            "passed_tests": 0,
            "failed_tests": 0,
        }
    except Exception as e:
        return {
            "error": str(e),
            "total_tests": 0,
            "passed_tests": 0,
            "failed_tests": 0,
        }


@mcp.tool()
async def get_diff_content(
    base_branch: str = "main",
    target_branch: str = "HEAD",
    repo_path: Optional[str] = None,
) -> dict[str, Any]:
    """
    Get the raw diff content between branches.

    Useful for understanding what changed before generating tests.

    Args:
        base_branch: The base branch to compare against (default: "main")
        target_branch: The target branch with changes (default: "HEAD")
        repo_path: Path to the git repository (REQUIRED - must specify the repository)

    Returns:
        Dictionary containing:
        - diff_content: The raw diff as a string
        - base_branch: The base branch used
        - target_branch: The target branch used
    """
    try:
        # Validate repo_path is provided
        if not repo_path:
            return {
                "error": "repo_path parameter is required. Please specify the path to your git repository.",
                "diff_content": "",
                "base_branch": base_branch,
                "target_branch": target_branch,
            }

        analyzer = DiffAnalyzer(repo_path=repo_path)
        diff_content = analyzer.get_diff_content(base_branch, target_branch)

        return {
            "diff_content": diff_content,
            "base_branch": base_branch,
            "target_branch": target_branch,
        }

    except Exception as e:
        return {
            "error": str(e),
            "diff_content": "",
            "base_branch": base_branch,
            "target_branch": target_branch,
        }


if __name__ == "__main__":
    # Run the server
    mcp.run()
