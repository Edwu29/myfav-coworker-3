"""Test plan generation using Pydantic AI."""

import os
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field
from pydantic_ai import Agent

from ..diff_analyzer import DiffAnalysisResult


class TestType(str, Enum):
    """Type of test to generate."""

    UI = "ui"
    API = "api"
    UNIT = "unit"
    INTEGRATION = "integration"
    E2E = "e2e"


class TestPriority(str, Enum):
    """Priority level for test execution."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TestFramework(str, Enum):
    """Test framework to use."""

    PLAYWRIGHT = "playwright"
    PYTEST = "pytest"
    JEST = "jest"
    HTTPX = "httpx"


class TestCase(BaseModel):
    """Individual test case."""

    id: str = Field(description="Unique identifier for the test case")
    type: TestType = Field(description="Type of test")
    priority: TestPriority = Field(description="Priority level")
    description: str = Field(description="Clear description of what the test validates")
    framework: TestFramework = Field(description="Testing framework to use")
    test_script: str = Field(description="Generated test script code")
    expected_result: str = Field(description="Expected outcome of the test")
    test_data: list[dict[str, Any]] = Field(
        default_factory=list, description="Test data needed for execution"
    )
    file_path: str = Field(description="File path where this test should be created")
    affected_components: list[str] = Field(
        default_factory=list, description="Components affected by the change being tested"
    )


class TestPlan(BaseModel):
    """Complete test plan for code changes."""

    test_plan_id: str = Field(description="Unique identifier for the test plan")
    summary: str = Field(description="Summary of the changes being tested")
    files_changed: int = Field(description="Number of files changed")
    lines_added: int = Field(description="Total lines added")
    lines_removed: int = Field(description="Total lines removed")
    test_cases: list[TestCase] = Field(description="List of test cases to execute")
    coverage_analysis: str = Field(
        description="Analysis of test coverage for the changes"
    )
    risk_assessment: str = Field(
        description="Assessment of risks associated with the changes"
    )
    estimated_duration_minutes: int = Field(
        description="Estimated time to execute all tests in minutes"
    )


class TestPlanGenerator:
    """Generates comprehensive test plans using Pydantic AI agent."""

    def __init__(self, model: str | None = None):
        """
        Initialize the test plan generator.

        Args:
            model: The AI model to use for generation.
                   If None, defaults to gemini-2.0-flash-exp if GOOGLE_API_KEY is set,
                   otherwise uses anthropic:claude-3-5-sonnet-latest
        """
        # Determine which model to use
        if model is None:
            google_api_key = os.getenv("GOOGLE_API_KEY")
            if google_api_key:
                # Use Gemini if Google API key is available
                self.model = "google-gla:gemini-2.0-flash"
            else:
                # Fall back to Anthropic Claude
                self.model = "anthropic:claude-3-5-sonnet-latest"
        else:
            self.model = model

        # Create the Pydantic AI agent for test plan generation
        self.agent = Agent(
            model=self.model,
            deps_type=DiffAnalysisResult,
            output_type=TestPlan,
            system_prompt="""You are an expert software testing engineer specializing in
            automated test generation. Your role is to analyze code changes and generate
            comprehensive, actionable test plans.

            Your test plans should:
            1. Cover all modified code paths with appropriate test types
            2. Prioritize tests based on risk and impact
            3. Generate both positive and negative test scenarios
            4. Include edge cases and boundary conditions
            5. Provide realistic test data
            6. Use appropriate testing frameworks for each test type
            7. Create executable test scripts in PYTHON (not JavaScript/TypeScript)

            CRITICAL LANGUAGE REQUIREMENTS:
            - Playwright tests: Use Python Playwright syntax with async/await
            - pytest tests: Use Python pytest syntax
            - API tests: Use Python httpx syntax
            - All test scripts MUST be valid Python code
            - Do NOT use JavaScript, TypeScript, or any other language

            Example Playwright test in Python:
            ```python
            async def test_example(page):
                await page.goto("/")
                element = page.locator("selector")
                await expect(element).to_be_visible()
            ```

            Focus on practical, executable PYTHON tests that can be run immediately.
            """,
        )

    async def generate_test_plan(
        self, diff_analysis: DiffAnalysisResult, context: str = ""
    ) -> TestPlan:
        """
        Generate a comprehensive test plan from diff analysis.

        Args:
            diff_analysis: Analysis of the code changes
            context: Additional context about the changes

        Returns:
            Complete TestPlan with test cases
        """
        # Build the prompt for the agent
        prompt = self._build_prompt(diff_analysis, context)

        # Run the agent to generate the test plan
        result = await self.agent.run(prompt, deps=diff_analysis)

        return result.output

    def generate_test_plan_sync(
        self, diff_analysis: DiffAnalysisResult, context: str = ""
    ) -> TestPlan:
        """
        Synchronous version of generate_test_plan.

        Args:
            diff_analysis: Analysis of the code changes
            context: Additional context about the changes

        Returns:
            Complete TestPlan with test cases
        """
        prompt = self._build_prompt(diff_analysis, context)
        result = self.agent.run_sync(prompt, deps=diff_analysis)
        return result.output

    def _build_prompt(self, diff_analysis: DiffAnalysisResult, context: str) -> str:
        """
        Build the prompt for the AI agent.

        Args:
            diff_analysis: Analysis results
            context: Additional context

        Returns:
            Formatted prompt string
        """
        # Summarize the changes
        summary_lines = [
            f"Code Changes Analysis:",
            f"- Files changed: {len(diff_analysis.files_changed)}",
            f"- Lines added: {diff_analysis.total_lines_added}",
            f"- Lines removed: {diff_analysis.total_lines_removed}",
            f"- Languages: {', '.join(diff_analysis.languages)}",
            f"- Has UI changes: {diff_analysis.has_ui_changes}",
            f"- Has API changes: {diff_analysis.has_api_changes}",
            f"- Has schema changes: {diff_analysis.has_schema_changes}",
            "",
            "Files Changed:",
        ]

        for file_change in diff_analysis.files_changed:
            summary_lines.append(
                f"  - {file_change.file_path} ({file_change.change_type.value}): "
                f"+{file_change.lines_added} -{file_change.lines_removed} lines"
            )
            if file_change.component_types:
                types = ", ".join(ct.value for ct in file_change.component_types)
                summary_lines.append(f"    Component types: {types}")

        summary = "\n".join(summary_lines)

        prompt = f"""{summary}

{f'Additional Context: {context}' if context else ''}

Based on these code changes, generate a comprehensive test plan that includes:
1. UI tests (using Playwright) for any UI component changes
2. API tests (using httpx) for any API endpoint changes
3. Unit tests (using pytest) for function and class changes
4. Integration tests where multiple components interact
5. Edge cases and boundary conditions

For each test case:
- Provide executable test script code in the appropriate language/framework
- Include realistic test data
- Specify expected results
- Prioritize based on risk and impact

Generate test IDs in format: tc_001, tc_002, etc.
Generate a test plan ID in format: tp_<timestamp_hash>
"""

        return prompt
