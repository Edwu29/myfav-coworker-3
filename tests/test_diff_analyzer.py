"""Tests for the diff analyzer module."""

import pytest
from myfav_coworker.diff_analyzer import DiffAnalyzer, ChangeType, ComponentType


class TestDiffAnalyzer:
    """Test cases for DiffAnalyzer."""

    def test_language_detection(self):
        """Test language detection from file extensions."""
        analyzer = DiffAnalyzer()

        assert analyzer.LANGUAGE_EXTENSIONS[".py"] == "python"
        assert analyzer.LANGUAGE_EXTENSIONS[".js"] == "javascript"
        assert analyzer.LANGUAGE_EXTENSIONS[".ts"] == "typescript"

    def test_component_type_detection_ui(self):
        """Test UI component detection."""
        analyzer = DiffAnalyzer()

        # Test with UI component path
        components = analyzer._detect_component_types(
            "src/components/Button.tsx",
            "export const Button = () => <button>Click</button>"
        )

        assert ComponentType.UI_COMPONENT in components

    def test_component_type_detection_api(self):
        """Test API endpoint detection."""
        analyzer = DiffAnalyzer()

        # Test with API route
        components = analyzer._detect_component_types(
            "src/routes/api/users.py",
            "@app.route('/users', methods=['GET'])\ndef get_users():\n    pass"
        )

        assert ComponentType.API_ENDPOINT in components

    def test_component_type_detection_database(self):
        """Test database schema detection."""
        analyzer = DiffAnalyzer()

        # Test with migration file
        components = analyzer._detect_component_types(
            "migrations/001_create_users.sql",
            "CREATE TABLE users (id INT PRIMARY KEY);"
        )

        assert ComponentType.DATABASE_SCHEMA in components

    def test_component_type_detection_function(self):
        """Test function detection."""
        analyzer = DiffAnalyzer()

        components = analyzer._detect_component_types(
            "src/utils.py",
            "def calculate_total(items):\n    return sum(items)"
        )

        assert ComponentType.FUNCTION in components

    def test_component_type_detection_class(self):
        """Test class detection."""
        analyzer = DiffAnalyzer()

        components = analyzer._detect_component_types(
            "src/models.py",
            "class User:\n    def __init__(self, name):\n        self.name = name"
        )

        assert ComponentType.CLASS in components
