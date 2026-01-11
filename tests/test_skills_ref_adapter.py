"""
Unit tests for SkillsRefAdapter.
"""

import os
import tempfile
import pytest
from agent_skills_kit.skills_ref import SkillsRefAdapter


class TestSkillsRefAdapter:
    """Test SkillsRefAdapter functionality."""
    
    def test_adapter_initialization_library_mode(self):
        """Test adapter initializes in library mode."""
        adapter = SkillsRefAdapter(mode="library")
        
        # Should fall back to CLI mode since skills-ref library is not available
        assert adapter.mode == "cli"
    
    def test_adapter_initialization_cli_mode(self):
        """Test adapter initializes in CLI mode."""
        adapter = SkillsRefAdapter(mode="cli")
        
        assert adapter.mode == "cli"
    
    def test_adapter_initialization_invalid_mode(self):
        """Test adapter raises error for invalid mode."""
        with pytest.raises(ValueError, match="Mode must be 'library' or 'cli'"):
            SkillsRefAdapter(mode="invalid")
    
    def test_parse_frontmatter_with_valid_skill(self):
        """Test frontmatter parsing with valid skill."""
        with tempfile.TemporaryDirectory() as temp_dir:
            skill_dir = os.path.join(temp_dir, "test-skill")
            os.makedirs(skill_dir)
            
            # Create SKILL.md with frontmatter
            skill_md_content = """---
name: test-skill
description: A test skill
license: MIT
compatibility: ["python", "node"]
allowed_tools: ["file_read"]
---

# Test Skill

This is a test skill.
"""
            
            with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                f.write(skill_md_content)
            
            adapter = SkillsRefAdapter()
            metadata = adapter.parse_frontmatter(skill_dir)
            
            assert metadata["name"] == "test-skill"
            assert metadata["description"] == "A test skill"
            assert metadata["license"] == "MIT"
            assert metadata["compatibility"] == ["python", "node"]
            assert metadata["allowed_tools"] == ["file_read"]
    
    def test_parse_frontmatter_no_skill_md(self):
        """Test frontmatter parsing when SKILL.md doesn't exist."""
        with tempfile.TemporaryDirectory() as temp_dir:
            skill_dir = os.path.join(temp_dir, "test-skill")
            os.makedirs(skill_dir)
            
            adapter = SkillsRefAdapter()
            metadata = adapter.parse_frontmatter(skill_dir)
            
            assert metadata["name"] == "test-skill"
            assert "Skill without SKILL.md" in metadata["description"]
    
    def test_parse_frontmatter_no_frontmatter(self):
        """Test frontmatter parsing when SKILL.md has no frontmatter."""
        with tempfile.TemporaryDirectory() as temp_dir:
            skill_dir = os.path.join(temp_dir, "test-skill")
            os.makedirs(skill_dir)
            
            # Create SKILL.md without frontmatter
            skill_md_content = """# Test Skill

This is a test skill without frontmatter.
"""
            
            with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                f.write(skill_md_content)
            
            adapter = SkillsRefAdapter()
            metadata = adapter.parse_frontmatter(skill_dir)
            
            assert metadata["name"] == "test-skill"
            assert "Skill without frontmatter" in metadata["description"]
    
    def test_validate_skill_valid(self):
        """Test skill validation with valid skill."""
        with tempfile.TemporaryDirectory() as temp_dir:
            skill_dir = os.path.join(temp_dir, "test-skill")
            os.makedirs(skill_dir)
            
            # Create SKILL.md
            skill_md_content = """---
name: test-skill
description: A test skill
---

# Test Skill
"""
            
            with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                f.write(skill_md_content)
            
            # Create scripts directory
            os.makedirs(os.path.join(skill_dir, "scripts"))
            
            adapter = SkillsRefAdapter()
            result = adapter.validate_skill(skill_dir)
            
            assert result.is_valid is True
            assert len(result.errors) == 0
    
    def test_validate_skill_missing_skill_md(self):
        """Test skill validation when SKILL.md is missing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            skill_dir = os.path.join(temp_dir, "test-skill")
            os.makedirs(skill_dir)
            
            adapter = SkillsRefAdapter()
            result = adapter.validate_skill(skill_dir)
            
            assert result.is_valid is False
            assert "Missing required SKILL.md file" in result.errors
    
    def test_validate_skill_nonexistent_directory(self):
        """Test skill validation with nonexistent directory."""
        adapter = SkillsRefAdapter()
        result = adapter.validate_skill("/nonexistent/path")
        
        assert result.is_valid is False
        assert "does not exist" in result.errors[0]
    
    def test_to_prompt_xml_basic(self):
        """Test XML prompt generation without location."""
        with tempfile.TemporaryDirectory() as temp_dir:
            skill_dir = os.path.join(temp_dir, "test-skill")
            os.makedirs(skill_dir)
            
            # Create SKILL.md
            skill_md_content = """---
name: test-skill
description: A test skill
compatibility: ["python"]
---

# Test Skill
"""
            
            with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                f.write(skill_md_content)
            
            adapter = SkillsRefAdapter()
            xml = adapter.to_prompt_xml([skill_dir], include_location=False)
            
            assert "<available_skills>" in xml
            assert "</available_skills>" in xml
            assert 'name="test-skill"' in xml
            assert "A test skill" in xml
            assert "python" in xml
            assert f'location="{skill_dir}"' not in xml
    
    def test_to_prompt_xml_with_location(self):
        """Test XML prompt generation with location."""
        with tempfile.TemporaryDirectory() as temp_dir:
            skill_dir = os.path.join(temp_dir, "test-skill")
            os.makedirs(skill_dir)
            
            # Create SKILL.md
            skill_md_content = """---
name: test-skill
description: A test skill
---

# Test Skill
"""
            
            with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                f.write(skill_md_content)
            
            adapter = SkillsRefAdapter()
            xml = adapter.to_prompt_xml([skill_dir], include_location=True)
            
            assert "<available_skills>" in xml
            assert "</available_skills>" in xml
            assert 'name="test-skill"' in xml
            assert f'location="{skill_dir}"' in xml
    
    def test_to_prompt_xml_multiple_skills(self):
        """Test XML prompt generation with multiple skills."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create first skill
            skill1_dir = os.path.join(temp_dir, "skill1")
            os.makedirs(skill1_dir)
            
            skill1_content = """---
name: skill1
description: First skill
---

# Skill 1
"""
            
            with open(os.path.join(skill1_dir, "SKILL.md"), "w") as f:
                f.write(skill1_content)
            
            # Create second skill
            skill2_dir = os.path.join(temp_dir, "skill2")
            os.makedirs(skill2_dir)
            
            skill2_content = """---
name: skill2
description: Second skill
---

# Skill 2
"""
            
            with open(os.path.join(skill2_dir, "SKILL.md"), "w") as f:
                f.write(skill2_content)
            
            adapter = SkillsRefAdapter()
            xml = adapter.to_prompt_xml([skill1_dir, skill2_dir])
            
            assert "<available_skills>" in xml
            assert "</available_skills>" in xml
            assert 'name="skill1"' in xml
            assert 'name="skill2"' in xml
            assert "First skill" in xml
            assert "Second skill" in xml