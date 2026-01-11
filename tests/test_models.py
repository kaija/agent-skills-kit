"""
Unit tests for data models.
"""

import pytest
from agent_skills_kit.models import (
    SkillRecord, ResourceContent, ScriptResult, 
    ValidationResult, ValidationReport, LoopResult
)


class TestSkillRecord:
    """Test SkillRecord data model."""
    
    def test_skill_record_creation(self):
        """Test creating a SkillRecord with required fields."""
        skill = SkillRecord(
            name="test-skill",
            description="A test skill",
            path="/path/to/skill"
        )
        
        assert skill.name == "test-skill"
        assert skill.description == "A test skill"
        assert skill.path == "/path/to/skill"
        assert skill.is_activated is False
        assert skill.body_content is None
    
    def test_skill_record_with_optional_fields(self):
        """Test SkillRecord with all optional fields."""
        skill = SkillRecord(
            name="test-skill",
            description="A test skill",
            path="/path/to/skill",
            license="MIT",
            compatibility=["python", "node"],
            metadata={"version": "1.0"},
            allowed_tools=["file_read"],
            is_activated=True,
            body_content="# Skill content"
        )
        
        assert skill.license == "MIT"
        assert skill.compatibility == ["python", "node"]
        assert skill.metadata == {"version": "1.0"}
        assert skill.allowed_tools == ["file_read"]
        assert skill.is_activated is True
        assert skill.body_content == "# Skill content"


class TestResourceContent:
    """Test ResourceContent data model."""
    
    def test_resource_content_creation(self):
        """Test creating ResourceContent."""
        resource = ResourceContent(
            content="Test content",
            mime_type="text/plain",
            size_bytes=12,
            path="test.txt"
        )
        
        assert resource.content == "Test content"
        assert resource.mime_type == "text/plain"
        assert resource.size_bytes == 12
        assert resource.path == "test.txt"


class TestScriptResult:
    """Test ScriptResult data model."""
    
    def test_script_result_creation(self):
        """Test creating ScriptResult."""
        result = ScriptResult(
            exit_code=0,
            stdout="Success output",
            stderr="",
            execution_time=1.5,
            script_type="bash"
        )
        
        assert result.exit_code == 0
        assert result.stdout == "Success output"
        assert result.stderr == ""
        assert result.execution_time == 1.5
        assert result.script_type == "bash"


class TestValidationResult:
    """Test ValidationResult data model."""
    
    def test_validation_result_valid(self):
        """Test valid ValidationResult."""
        result = ValidationResult(is_valid=True)
        
        assert result.is_valid is True
        assert result.errors == []
        assert result.warnings == []
    
    def test_validation_result_invalid(self):
        """Test invalid ValidationResult with errors."""
        result = ValidationResult(
            is_valid=False,
            errors=["Missing SKILL.md"],
            warnings=["No scripts directory"]
        )
        
        assert result.is_valid is False
        assert result.errors == ["Missing SKILL.md"]
        assert result.warnings == ["No scripts directory"]


class TestValidationReport:
    """Test ValidationReport data model."""
    
    def test_validation_report_empty(self):
        """Test empty ValidationReport."""
        report = ValidationReport()
        
        assert report.results == {}
        assert report.is_valid is True  # Empty report is considered valid
    
    def test_validation_report_all_valid(self):
        """Test ValidationReport with all valid results."""
        report = ValidationReport()
        report.results["skill1"] = ValidationResult(is_valid=True)
        report.results["skill2"] = ValidationResult(is_valid=True)
        
        assert report.is_valid is True
    
    def test_validation_report_some_invalid(self):
        """Test ValidationReport with some invalid results."""
        report = ValidationReport()
        report.results["skill1"] = ValidationResult(is_valid=True)
        report.results["skill2"] = ValidationResult(is_valid=False)
        
        assert report.is_valid is False


class TestLoopResult:
    """Test LoopResult data model."""
    
    def test_loop_result_creation(self):
        """Test creating LoopResult."""
        result = LoopResult(
            final_state={"completed": True},
            steps_executed=10,
            tool_calls_made=25,
            termination_reason="completed",
            execution_time=5.2
        )
        
        assert result.final_state == {"completed": True}
        assert result.steps_executed == 10
        assert result.tool_calls_made == 25
        assert result.termination_reason == "completed"
        assert result.execution_time == 5.2