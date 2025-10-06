# MCP Tools Reference

This document provides detailed reference for the MCP tools exposed by myfav-coworker.

## Tool: `analyze_diff`

Analyzes git diff between branches and generates a comprehensive AI-powered test plan.

### Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `base_branch` | string | No | `"main"` | The base branch to compare against |
| `target_branch` | string | No | `"HEAD"` | The target branch containing changes |
| `repo_path` | string | No | Current directory | Path to the git repository |
| `programming_language` | string | No | All languages | Filter to specific language (e.g., "python", "javascript") |

### Returns

```typescript
{
  test_plan_id: string;           // Unique identifier (e.g., "tp_abc123")
  summary: string;                 // Human-readable summary
  diff_summary: {
    files_changed: number;
    lines_added: number;
    lines_removed: number;
  };
  test_cases: Array<{
    id: string;                    // e.g., "tc_001"
    type: "ui" | "api" | "unit" | "integration" | "e2e";
    priority: "high" | "medium" | "low";
    description: string;
    framework: "playwright" | "pytest" | "jest" | "httpx";
    test_script: string;           // Executable test code
    expected_result: string;
    test_data: Array<object>;
    file_path: string;
    affected_components: Array<string>;
  }>;
  coverage_analysis: string;
  risk_assessment: string;
  estimated_duration_minutes: number;
}
```

### Example Usage

**In Claude Desktop:**

```
Analyze the diff between main and my-feature branch and generate a test plan.
```

**Programmatically:**

```python
result = await mcp.call_tool("analyze_diff", {
    "base_branch": "main",
    "target_branch": "feature/authentication",
    "programming_language": "python"
})
```

### Notes

- The tool uses Pydantic AI with Claude to generate intelligent test cases
- Generated test scripts are executable code in the appropriate framework
- Test cases are prioritized based on risk and impact
- Supports multiple programming languages: Python, JavaScript, TypeScript, Java, Go, Rust, Ruby, PHP

---

## Tool: `execute_tests`

Executes test cases from a generated test plan.

### Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `test_plan_json` | string | Yes | - | JSON string of test plan from `analyze_diff` |
| `parallel` | boolean | No | `false` | Whether to run tests in parallel |
| `base_url` | string | No | `null` | Base URL for API/UI tests |

### Returns

```typescript
{
  test_plan_id: string;
  start_time: string;              // ISO 8601 format
  end_time: string;                // ISO 8601 format
  total_tests: number;
  passed_tests: number;
  failed_tests: number;
  skipped_tests: number;
  success_rate: number;            // Percentage (0-100)
  total_execution_time_ms: number;
  test_results: Array<{
    test_id: string;
    passed: boolean;
    execution_time_ms: number;
    output: string;
    error: string | null;
    coverage_data: object | null;
  }>;
  execution_logs: Array<string>;
  coverage_summary: object | null;
}
```

### Example Usage

**In Claude Desktop:**

```
Execute the tests from the plan you just generated, running them in parallel.
```

**Programmatically:**

```python
# First get the test plan
test_plan = await mcp.call_tool("analyze_diff", {...})

# Then execute it
result = await mcp.call_tool("execute_tests", {
    "test_plan_json": json.dumps(test_plan),
    "parallel": True,
    "base_url": "http://localhost:8000"
})
```

### Notes

- Requires the full test plan JSON from `analyze_diff`
- Parallel execution can significantly reduce total time but uses more resources
- Different frameworks are used based on test type:
  - **UI tests**: Playwright (headless Chromium)
  - **Unit tests**: pytest with temporary test files
  - **API tests**: httpx async client
- Timeout is 30 seconds per test by default
- Failed tests include detailed error messages

---

## Tool: `get_diff_content`

Retrieves raw diff content between branches.

### Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `base_branch` | string | No | `"main"` | Base branch to compare against |
| `target_branch` | string | No | `"HEAD"` | Target branch with changes |
| `repo_path` | string | No | Current directory | Path to git repository |

### Returns

```typescript
{
  diff_content: string;    // Raw git diff output
  base_branch: string;
  target_branch: string;
}
```

### Example Usage

**In Claude Desktop:**

```
Show me the raw diff between main and my feature branch.
```

**Programmatically:**

```python
result = await mcp.call_tool("get_diff_content", {
    "base_branch": "main",
    "target_branch": "feature/new-feature"
})
print(result["diff_content"])
```

### Notes

- Returns standard git diff format
- Useful for understanding changes before generating tests
- Does not perform any analysis or test generation
- Faster than `analyze_diff` if you just need to see the changes

---

## Error Handling

All tools return an `error` field if something goes wrong:

```typescript
{
  error: string;
  // ... other fields with default/empty values
}
```

Common errors:

- `"Not a valid git repository"`: The `repo_path` is not a git repository
- `"Invalid branch name"`: One of the branch names doesn't exist
- `"Invalid JSON in test_plan_json"`: The test plan JSON is malformed
- `"Unsupported framework"`: The test framework is not supported
- API key errors: Missing or invalid `ANTHROPIC_API_KEY`

---

## Workflow Examples

### Complete Code Review Workflow

```
1. "Show me the diff between main and feature/auth"
   → Uses: get_diff_content

2. "Analyze this diff and generate a test plan"
   → Uses: analyze_diff

3. "Execute all high priority tests from that plan"
   → Uses: execute_tests (filtered)

4. "Run all the tests in parallel"
   → Uses: execute_tests with parallel=true
```

### Quick Test Generation

```
1. "Generate tests for my current branch compared to main"
   → Uses: analyze_diff with defaults

2. "Show me only the UI tests"
   → Filter the test_cases where type === "ui"
```

### Language-Specific Analysis

```
"Analyze only the Python changes and generate unit tests"
→ Uses: analyze_diff with programming_language="python"
```

---

## Performance Tips

1. **Use `programming_language` filter**: Analyzing only relevant files is faster
2. **Parallel execution**: Set `parallel=true` for faster test execution
3. **Incremental testing**: Test high-priority cases first before running all tests
4. **Smaller diffs**: Analyze feature branches frequently rather than large accumulated changes

---

## Integration with CI/CD

The MCP tools can be integrated into CI/CD pipelines:

```yaml
# Example GitHub Actions workflow
- name: Generate and Run Tests
  run: |
    python -c "
    import asyncio
    from myfav_coworker import DiffAnalyzer, TestPlanGenerator, TestExecutor

    async def run():
        analyzer = DiffAnalyzer()
        diff = analyzer.analyze_diff('main', 'HEAD')
        generator = TestPlanGenerator()
        plan = await generator.generate_test_plan(diff)
        executor = TestExecutor()
        results = await executor.execute_test_plan(plan)
        assert results.success_rate >= 80, 'Tests failed'

    asyncio.run(run())
    "
```

---

## Limits and Constraints

- **Diff size**: Very large diffs (1000+ files) may take longer to analyze
- **Test execution**: Tests run with 30-second timeout per test
- **Concurrent tests**: Parallel execution limited by system resources
- **Model limits**: Subject to Anthropic API rate limits and token limits
- **Language support**: Currently optimized for Python, JavaScript/TypeScript, with basic support for others

---

## Future Enhancements

Planned features for the MCP tools:

- **Streaming results**: Stream test execution results as they complete
- **Test filtering**: Filter tests by priority, type, or affected files
- **Coverage integration**: Real code coverage metrics
- **Visual results**: HTML reports for test results
- **Caching**: Cache test plans for unchanged diffs
- **Async execution**: Background test execution with webhooks

---

## Support

For questions or issues with these tools:

1. Check the [GETTING_STARTED.md](GETTING_STARTED.md) guide
2. Review the [README.md](README.md)
3. Examine example usage in [example_usage.py](example_usage.py)
4. Check error messages for specific guidance
