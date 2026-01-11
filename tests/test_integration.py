"""
Integration tests for SkillsKit main functionality.
"""

import pytest
from agent_skills_kit import SkillsKit


class TestSkillsKitIntegration:
    """Test SkillsKit integration with sample skill."""
    
    def test_skills_kit_initialization(self, skills_kit):
        """Test SkillsKit initializes correctly."""
        assert skills_kit is not None
        assert skills_kit.config is not None
    
    def test_discover_skills(self, skills_kit, sample_skill_dir):
        """Test skill discovery functionality."""
        skills = skills_kit.discover()
        
        assert len(skills) == 1
        skill = skills[0]
        assert skill.name == "test-skill"
        assert skill.description == "A test skill for unit testing"
        assert skill.license == "MIT"
        assert skill.is_activated is False
    
    def test_activate_skill(self, skills_kit, sample_skill_dir):
        """Test skill activation functionality."""
        # First discover skills
        skills = skills_kit.discover()
        assert len(skills) == 1
        
        # Activate the skill
        body_content = skills_kit.activate("test-skill")
        
        assert body_content is not None
        assert len(body_content) > 0
        
        # Check that skill is marked as activated
        updated_skills = skills_kit.discover()
        skill = updated_skills[0]
        assert skill.is_activated is True
    
    def test_validate_skills(self, skills_kit, sample_skill_dir):
        """Test skill validation functionality."""
        report = skills_kit.validate([sample_skill_dir])
        
        assert report is not None
        assert sample_skill_dir in report.results
        assert report.results[sample_skill_dir].is_valid is True
    
    def test_to_prompt_generation(self, skills_kit, sample_skill_dir):
        """Test XML prompt generation."""
        xml_prompt = skills_kit.to_prompt([sample_skill_dir])
        
        assert xml_prompt is not None
        assert "<available_skills>" in xml_prompt
        assert "</available_skills>" in xml_prompt
        assert "skill" in xml_prompt.lower()
    
    def test_read_resource_placeholder(self, skills_kit, sample_skill_dir):
        """Test resource reading (placeholder implementation)."""
        # First activate the skill
        skills_kit.activate("test-skill")
        
        # Try to read a resource
        resource = skills_kit.read_resource("test-skill", "references/guide.md")
        
        assert resource is not None
        assert resource.path == "references/guide.md"
        assert resource.mime_type == "text/markdown"
    
    def test_run_script_placeholder(self, skills_kit, sample_skill_dir):
        """Test script execution (placeholder implementation)."""
        # First activate the skill
        skills_kit.activate("test-skill")
        
        # Try to run a script
        result = skills_kit.run_script("test-skill", "scripts/test.sh", ["arg1"])
        
        assert result is not None
        assert isinstance(result.exit_code, int)
        assert isinstance(result.stdout, str)
        assert isinstance(result.stderr, str)
        assert isinstance(result.execution_time, float)
        assert result.script_type in ["bash", "unknown"]
    
    def test_loop_orchestrator_access(self, skills_kit):
        """Test loop orchestrator is accessible."""
        loop_orchestrator = skills_kit.loop
        
        assert loop_orchestrator is not None
        assert hasattr(loop_orchestrator, 'run')
        assert hasattr(loop_orchestrator, 'config')
    
    def test_nonexistent_skill_error(self, skills_kit):
        """Test error handling for nonexistent skills."""
        with pytest.raises(ValueError, match="Skill 'nonexistent' not found"):
            skills_kit.activate("nonexistent")
        
        with pytest.raises(ValueError, match="Skill 'nonexistent' not found"):
            skills_kit.read_resource("nonexistent", "some/path")
        
        with pytest.raises(ValueError, match="Skill 'nonexistent' not found"):
            skills_kit.run_script("nonexistent", "some/script")