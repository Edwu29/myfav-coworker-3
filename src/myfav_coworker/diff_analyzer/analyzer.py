"""Core diff analysis functionality."""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional

import git


class ChangeType(str, Enum):
    """Type of code change detected."""

    ADDED = "added"
    MODIFIED = "modified"
    DELETED = "deleted"
    RENAMED = "renamed"


class ComponentType(str, Enum):
    """Type of code component."""

    FUNCTION = "function"
    CLASS = "class"
    MODULE = "module"
    UI_COMPONENT = "ui_component"
    API_ENDPOINT = "api_endpoint"
    DATABASE_SCHEMA = "database_schema"


@dataclass
class FileChange:
    """Represents a change to a single file."""

    file_path: str
    change_type: ChangeType
    language: str
    lines_added: int
    lines_removed: int
    diff_content: str
    modified_components: list[str] = field(default_factory=list)
    component_types: list[ComponentType] = field(default_factory=list)


@dataclass
class DiffAnalysisResult:
    """Result of analyzing a git diff."""

    files_changed: list[FileChange]
    total_lines_added: int
    total_lines_removed: int
    languages: set[str]
    component_types: set[ComponentType]
    has_ui_changes: bool
    has_api_changes: bool
    has_schema_changes: bool


class DiffAnalyzer:
    """Analyzes git diffs to understand code changes."""

    LANGUAGE_EXTENSIONS = {
        ".py": "python",
        ".js": "javascript",
        ".ts": "typescript",
        ".tsx": "typescript",
        ".jsx": "javascript",
        ".java": "java",
        ".go": "go",
        ".rs": "rust",
        ".rb": "ruby",
        ".php": "php",
    }

    def __init__(self, repo_path: Optional[str] = None):
        """
        Initialize the diff analyzer.

        Args:
            repo_path: Path to the git repository. If None, uses current directory.
        """
        self.repo_path = Path(repo_path) if repo_path else Path.cwd()
        try:
            self.repo = git.Repo(self.repo_path, search_parent_directories=True)
        except git.InvalidGitRepositoryError:
            raise ValueError(f"Not a valid git repository: {self.repo_path}")

    def analyze_diff(
        self, base_branch: str = "main", target_branch: str = "HEAD"
    ) -> DiffAnalysisResult:
        """
        Analyze the diff between two branches.

        Args:
            base_branch: The base branch to compare against (default: "main")
            target_branch: The target branch to compare (default: "HEAD")

        Returns:
            DiffAnalysisResult containing detailed analysis of changes
        """
        # Get the diff between branches
        diff_index = self.repo.commit(base_branch).diff(target_branch)

        files_changed: list[FileChange] = []
        total_added = 0
        total_removed = 0
        languages: set[str] = set()
        component_types: set[ComponentType] = set()

        for diff_item in diff_index:
            file_path = diff_item.b_path or diff_item.a_path
            if not file_path:
                continue

            # Determine change type
            if diff_item.new_file:
                change_type = ChangeType.ADDED
            elif diff_item.deleted_file:
                change_type = ChangeType.DELETED
            elif diff_item.renamed:
                change_type = ChangeType.RENAMED
            else:
                change_type = ChangeType.MODIFIED

            # Get language from extension
            ext = Path(file_path).suffix.lower()
            language = self.LANGUAGE_EXTENSIONS.get(ext, "unknown")
            languages.add(language)

            # Get diff content
            diff_content = diff_item.diff.decode("utf-8", errors="ignore") if diff_item.diff else ""

            # Count lines changed
            lines_added = 0
            lines_removed = 0
            for line in diff_content.split("\n"):
                if line.startswith("+") and not line.startswith("+++"):
                    lines_added += 1
                elif line.startswith("-") and not line.startswith("---"):
                    lines_removed += 1

            total_added += lines_added
            total_removed += lines_removed

            # Detect component types (basic detection, can be enhanced with AST)
            detected_components = self._detect_component_types(file_path, diff_content)
            component_types.update(detected_components)

            file_change = FileChange(
                file_path=file_path,
                change_type=change_type,
                language=language,
                lines_added=lines_added,
                lines_removed=lines_removed,
                diff_content=diff_content,
                component_types=list(detected_components),
            )
            files_changed.append(file_change)

        has_ui = ComponentType.UI_COMPONENT in component_types
        has_api = ComponentType.API_ENDPOINT in component_types
        has_schema = ComponentType.DATABASE_SCHEMA in component_types

        return DiffAnalysisResult(
            files_changed=files_changed,
            total_lines_added=total_added,
            total_lines_removed=total_removed,
            languages=languages,
            component_types=component_types,
            has_ui_changes=has_ui,
            has_api_changes=has_api,
            has_schema_changes=has_schema,
        )

    def _detect_component_types(
        self, file_path: str, diff_content: str
    ) -> set[ComponentType]:
        """
        Detect types of components changed based on file path and content.

        Args:
            file_path: Path to the file
            diff_content: Diff content

        Returns:
            Set of detected component types
        """
        components: set[ComponentType] = set()
        lower_path = file_path.lower()
        lower_diff = diff_content.lower()

        # UI component detection
        if any(
            pattern in lower_path
            for pattern in ["component", "view", "page", ".tsx", ".jsx"]
        ):
            components.add(ComponentType.UI_COMPONENT)

        # API endpoint detection
        if any(
            pattern in lower_path
            for pattern in ["route", "endpoint", "api", "controller"]
        ):
            components.add(ComponentType.API_ENDPOINT)

        # Check diff content for API patterns
        if any(
            pattern in lower_diff
            for pattern in ["@app.route", "@router.", "app.get", "app.post", "fastapi"]
        ):
            components.add(ComponentType.API_ENDPOINT)

        # Database schema detection
        if any(
            pattern in lower_path
            for pattern in ["migration", "schema", "model", "models.py"]
        ):
            components.add(ComponentType.DATABASE_SCHEMA)

        # Check for SQL/ORM patterns
        if any(
            pattern in lower_diff
            for pattern in ["create table", "alter table", "sqlalchemy", "prisma"]
        ):
            components.add(ComponentType.DATABASE_SCHEMA)

        # Function/Class detection from diff patterns
        if "def " in diff_content or "async def " in diff_content:
            components.add(ComponentType.FUNCTION)

        if "class " in diff_content:
            components.add(ComponentType.CLASS)

        return components

    def get_diff_content(self, base_branch: str = "main", target_branch: str = "HEAD") -> str:
        """
        Get the raw diff content between branches.

        Args:
            base_branch: The base branch to compare against
            target_branch: The target branch to compare

        Returns:
            Raw diff content as string
        """
        diff = self.repo.git.diff(base_branch, target_branch)
        return diff
