"""Test execution framework supporting multiple test types."""

import asyncio
import subprocess
import tempfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import httpx
from playwright.async_api import async_playwright, Browser

from ..test_generator import TestCase, TestPlan, TestFramework


@dataclass
class TestCaseResult:
    """Result of executing a single test case."""

    test_id: str
    passed: bool
    execution_time_ms: float
    output: str
    error: Optional[str] = None
    coverage_data: Optional[dict[str, Any]] = None


@dataclass
class TestExecutionResult:
    """Result of executing a test plan."""

    test_plan_id: str
    start_time: datetime
    end_time: datetime
    total_tests: int
    passed_tests: int
    failed_tests: int
    skipped_tests: int = 0
    test_results: list[TestCaseResult] = field(default_factory=list)
    coverage_summary: Optional[dict[str, Any]] = None
    execution_logs: list[str] = field(default_factory=list)

    @property
    def success_rate(self) -> float:
        """Calculate the success rate percentage."""
        if self.total_tests == 0:
            return 0.0
        return (self.passed_tests / self.total_tests) * 100

    @property
    def total_execution_time_ms(self) -> float:
        """Calculate total execution time in milliseconds."""
        return (self.end_time - self.start_time).total_seconds() * 1000


class TestExecutor:
    """Executes test cases using appropriate frameworks."""

    def __init__(self, base_url: Optional[str] = None):
        """
        Initialize the test executor.

        Args:
            base_url: Base URL for API/UI tests
        """
        self.base_url = base_url
        self._browser: Optional[Browser] = None

    async def execute_test_plan(
        self, test_plan: TestPlan, parallel: bool = False
    ) -> TestExecutionResult:
        """
        Execute all tests in a test plan.

        Args:
            test_plan: The test plan to execute
            parallel: Whether to run tests in parallel (default: False)

        Returns:
            TestExecutionResult with detailed results
        """
        start_time = datetime.now()
        results: list[TestCaseResult] = []

        if parallel:
            # Execute tests in parallel
            tasks = [
                self._execute_single_test(test_case)
                for test_case in test_plan.test_cases
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            # Filter out exceptions and convert to proper results
            results = [
                r if isinstance(r, TestCaseResult) else self._error_result(tc, str(r))
                for r, tc in zip(results, test_plan.test_cases)
            ]
        else:
            # Execute tests sequentially
            for test_case in test_plan.test_cases:
                try:
                    result = await self._execute_single_test(test_case)
                    results.append(result)
                except Exception as e:
                    results.append(self._error_result(test_case, str(e)))

        end_time = datetime.now()

        passed = sum(1 for r in results if r.passed)
        failed = sum(1 for r in results if not r.passed)

        return TestExecutionResult(
            test_plan_id=test_plan.test_plan_id,
            start_time=start_time,
            end_time=end_time,
            total_tests=len(results),
            passed_tests=passed,
            failed_tests=failed,
            test_results=results,
        )

    async def _execute_single_test(self, test_case: TestCase) -> TestCaseResult:
        """
        Execute a single test case.

        Args:
            test_case: The test case to execute

        Returns:
            TestCaseResult
        """
        start_time = datetime.now()

        try:
            if test_case.framework == TestFramework.PLAYWRIGHT:
                output, error = await self._execute_playwright_test(test_case)
            elif test_case.framework == TestFramework.PYTEST:
                output, error = await self._execute_pytest_test(test_case)
            elif test_case.framework == TestFramework.HTTPX:
                output, error = await self._execute_httpx_test(test_case)
            else:
                output, error = "", f"Unsupported framework: {test_case.framework}"

            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            passed = error is None

            return TestCaseResult(
                test_id=test_case.id,
                passed=passed,
                execution_time_ms=execution_time,
                output=output,
                error=error,
            )

        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            return TestCaseResult(
                test_id=test_case.id,
                passed=False,
                execution_time_ms=execution_time,
                output="",
                error=str(e),
            )

    async def _execute_playwright_test(
        self, test_case: TestCase
    ) -> tuple[str, Optional[str]]:
        """Execute a Playwright UI test."""
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()

                # Create a temporary test file
                with tempfile.NamedTemporaryFile(
                    mode="w", suffix=".py", delete=False
                ) as f:
                    f.write(test_case.test_script)
                    test_file = f.name

                try:
                    # Execute the test script with page context
                    context_vars = {"page": page, "browser": browser}
                    exec(test_case.test_script, context_vars)

                    await browser.close()
                    return "Test passed", None

                except Exception as e:
                    await browser.close()
                    return "", str(e)
                finally:
                    Path(test_file).unlink(missing_ok=True)

        except Exception as e:
            return "", f"Playwright setup error: {str(e)}"

    async def _execute_pytest_test(
        self, test_case: TestCase
    ) -> tuple[str, Optional[str]]:
        """Execute a pytest unit test."""
        try:
            # Create a temporary test file
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".py", delete=False, prefix="test_"
            ) as f:
                f.write(test_case.test_script)
                test_file = f.name

            try:
                # Run pytest on the file
                result = subprocess.run(
                    ["pytest", test_file, "-v"],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )

                if result.returncode == 0:
                    return result.stdout, None
                else:
                    return result.stdout, result.stderr

            finally:
                Path(test_file).unlink(missing_ok=True)

        except subprocess.TimeoutExpired:
            return "", "Test execution timeout"
        except Exception as e:
            return "", str(e)

    async def _execute_httpx_test(
        self, test_case: TestCase
    ) -> tuple[str, Optional[str]]:
        """Execute an HTTP API test using httpx."""
        try:
            async with httpx.AsyncClient(base_url=self.base_url) as client:
                # Execute the test script with client context
                context_vars = {"client": client, "httpx": httpx}
                exec(test_case.test_script, context_vars)

                return "API test passed", None

        except Exception as e:
            return "", str(e)

    def _error_result(self, test_case: TestCase, error: str) -> TestCaseResult:
        """Create an error result for a failed test."""
        return TestCaseResult(
            test_id=test_case.id,
            passed=False,
            execution_time_ms=0.0,
            output="",
            error=error,
        )

    async def cleanup(self):
        """Cleanup resources."""
        if self._browser:
            await self._browser.close()
