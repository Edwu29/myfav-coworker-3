# myfav-coworker

**AI-Powered Test Plan Generator for Code Reviews**

An intelligent system that analyzes git diffs between feature branches and main, automatically generates comprehensive test plans with executable test cases, and exposes this functionality as MCP (Model Context Protocol) tools for seamless integration into existing workflows.

## Features

- 🔍 **Diff Analysis Engine**: Parse and understand code changes across multiple file types
- 🤖 **AI-Powered Test Generation**: Use Pydantic AI to create contextual test plans
- ⚡ **Test Execution Framework**: Execute tests using Playwright (UI), pytest (unit), and httpx (API)
- 🔌 **MCP Integration**: FastMCP tools for easy integration with AI assistants

## Quick Start

### Installation

```bash
# Using uv (recommended)
uv pip install -e .

# Or using pip
pip install -e .

# Install Playwright browsers
playwright install chromium
```

### Running the MCP Server

```bash
# Run the FastMCP server
python -m myfav_coworker

# Or using fastmcp CLI
fastmcp run src/myfav_coworker/mcp_service/server.py
```

### Using with Claude Desktop

Add to your Claude Desktop configuration (`~/Library/Application Support/Claude/claude_desktop_config.json` on macOS):

```json
{
  "mcpServers": {
    "myfav-coworker": {
      "command": "python",
      "args": ["-m", "myfav_coworker"],
      "cwd": "/path/to/myfav-coworker-3"
    }
  }
}
```

## MCP Tools

### `analyze_diff`

Analyzes git diff and generates a comprehensive test plan.

**Parameters:**
- `base_branch` (str, default: "main"): Base branch to compare against
- `target_branch` (str, default: "HEAD"): Target branch with changes
- `repo_path` (str, optional): Path to git repository
- `programming_language` (str, optional): Filter by programming language

**Returns:**
- `test_plan_id`: Unique test plan identifier
- `summary`: Summary of changes
- `diff_summary`: Statistics (files changed, lines added/removed)
- `test_cases`: Array of generated test cases
- `coverage_analysis`: Test coverage information
- `risk_assessment`: Risk analysis

### `execute_tests`

Executes test cases from a generated test plan.

**Parameters:**
- `test_plan_json` (str): JSON string of test plan from `analyze_diff`
- `parallel` (bool, default: false): Run tests in parallel
- `base_url` (str, optional): Base URL for API/UI tests

**Returns:**
- `test_plan_id`: Test plan identifier
- `total_tests`: Number of tests executed
- `passed_tests`: Number of passing tests
- `failed_tests`: Number of failing tests
- `success_rate`: Success percentage
- `execution_time_ms`: Total execution time
- `test_results`: Detailed results for each test

### `get_diff_content`

Retrieves raw diff content between branches.

**Parameters:**
- `base_branch` (str, default: "main"): Base branch
- `target_branch` (str, default: "HEAD"): Target branch
- `repo_path` (str, optional): Repository path

**Returns:**
- `diff_content`: Raw diff as string
- `base_branch`: Base branch used
- `target_branch`: Target branch used

## Architecture

```
┌─────────────────────────────────────────────────────┐
│         MCP Service Layer (FastMCP)                  │
├─────────────────────────────────────────────────────┤
│  • analyze_diff  • execute_tests  • get_diff_content │
└─────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────┐
│         Core Processing Layer                        │
├──────────────┬───────────────────┬──────────────────┤
│ Diff Analyzer│ Pydantic AI Agent │  Test Executor   │
│              │ (Test Plan Gen)    │  • Playwright    │
│              │                    │  • pytest        │
│              │                    │  • httpx         │
└──────────────┴───────────────────┴──────────────────┘
```

## Technology Stack

- **Language**: Python 3.11+
- **AI Framework**: Pydantic AI
- **MCP Framework**: FastMCP
- **Testing**: Playwright (UI), pytest (unit), httpx (API)
- **VCS**: GitPython

## Development

### Project Structure

```
myfav-coworker-3/
├── src/
│   └── myfav_coworker/
│       ├── __init__.py
│       ├── __main__.py
│       ├── diff_analyzer/
│       │   ├── __init__.py
│       │   └── analyzer.py
│       ├── test_generator/
│       │   ├── __init__.py
│       │   └── generator.py
│       ├── test_executor/
│       │   ├── __init__.py
│       │   └── executor.py
│       └── mcp_service/
│           ├── __init__.py
│           └── server.py
├── tests/
├── pyproject.toml
└── README.md
```

### Running Tests

```bash
pytest tests/
```

### Configuration

Set environment variables:

```bash
# Recommended: Google Gemini (uses gemini-2.0-flash-exp)
export GOOGLE_API_KEY="your-google-api-key"

# Alternative: Anthropic Claude (fallback if GOOGLE_API_KEY not set)
export ANTHROPIC_API_KEY="your-anthropic-key"

# Optional: OpenAI
export OPENAI_API_KEY="your-openai-key"
```

The tool automatically uses Google Gemini if `GOOGLE_API_KEY` is set, otherwise falls back to Anthropic Claude.

## Example Usage

Using the MCP tools through an AI assistant:

```
User: Analyze the diff between my feature branch and main, then generate a test plan.

AI: [Calls analyze_diff tool]
I've generated a comprehensive test plan with 12 test cases:
- 5 UI tests (Playwright)
- 4 API tests (httpx)
- 3 unit tests (pytest)

The changes affect:
- User authentication flow
- Dashboard UI components
- User API endpoints

Would you like me to execute these tests?

User: Yes, run them in parallel.

AI: [Calls execute_tests tool with parallel=true]
Test execution complete:
- Total: 12 tests
- Passed: 11 tests
- Failed: 1 test
- Success rate: 91.7%
- Execution time: 2,341ms

One test failed in the authentication flow. Would you like details?
```

## Roadmap

### Phase 1: MVP (Current)
- ✅ Basic diff analysis for Python/JavaScript
- ✅ Test plan generation using Pydantic AI
- ✅ Playwright integration for UI tests
- ✅ FastMCP service with core tools

### Phase 2: Enhanced Features
- [ ] AST-based code analysis
- [ ] Enhanced test coverage metrics
- [ ] Support for more languages (Java, Go, Ruby)
- [ ] Test result visualization
- [ ] Integration with CI/CD pipelines

### Phase 3: Advanced Features
- [ ] Machine learning for test prioritization
- [ ] Automatic test data generation
- [ ] Visual regression testing
- [ ] Performance testing capabilities

## Contributing

Contributions are welcome! Please feel free to submit issues and pull requests.

## License

MIT License - see LICENSE file for details.

## Credits

Built with:
- [Pydantic AI](https://ai.pydantic.dev/)
- [FastMCP](https://github.com/jlowin/fastmcp)
- [Playwright](https://playwright.dev/)
- [GitPython](https://gitpython.readthedocs.io/)
