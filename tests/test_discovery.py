"""
Unit tests for SkillDiscovery and SkillRegistry components.
"""

import os
import tempfile
import pytest
from agent_skills_kit.discovery import SkillDiscovery, SkillRegistry
from agent_skills_kit.skills_ref import SkillsRefAdapter
from agent_skills_kit.models import SkillRecord


class TestSkillDiscovery:
    """Test SkillDiscovery functionality."""
    
    def test_discovery_initialization(self):
        """Test SkillDiscovery initializes with skill roots."""
        roots = ["/path/to/skills1", "/path/to/skills2"]
        discovery = SkillDiscovery(roots)
        
        assert discovery.roots == roots
    
    def test_scan_empty_roots(self):
        """Test scanning with empty or nonexistent roots."""
        discovery = SkillDiscovery(["/nonexistent/path"])
        skill_paths = discovery.scan()
        
        assert skill_paths == []
    
    def test_scan_single_skill(self):
        """Test scanning directory with single skill."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create skill directory with SKILL.md
            skill_dir = os.path.join(temp_dir, "test-skill")
            os.makedirs(skill_dir)
            
            skill_md_content = """---
name: test-skill
description: A test skill
---

# Test Skill
"""
            
            with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                f.write(skill_md_content)
            
            discovery = SkillDiscovery([temp_dir])
            skill_paths = discovery.scan()
            
            assert len(skill_paths) == 1
            assert skill_paths[0] == skill_dir
    
    def test_scan_multiple_skills(self):
        """Test scanning directory with multiple skills."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create first skill
            skill1_dir = os.path.join(temp_dir, "skill1")
            os.makedirs(skill1_dir)
            with open(os.path.join(skill1_dir, "SKILL.md"), "w") as f:
                f.write("---\nname: skill1\n---\n# Skill 1")
            
            # Create second skill
            skill2_dir = os.path.join(temp_dir, "skill2")
            os.makedirs(skill2_dir)
            with open(os.path.join(skill2_dir, "SKILL.md"), "w") as f:
                f.write("---\nname: skill2\n---\n# Skill 2")
            
            # Create directory without SKILL.md (should be ignored)
            not_skill_dir = os.path.join(temp_dir, "not-a-skill")
            os.makedirs(not_skill_dir)
            
            discovery = SkillDiscovery([temp_dir])
            skill_paths = discovery.scan()
            
            assert len(skill_paths) == 2
            assert skill1_dir in skill_paths
            assert skill2_dir in skill_paths
            assert not_skill_dir not in skill_paths
    
    def test_scan_multiple_roots(self):
        """Test scanning multiple skill root directories."""
        with tempfile.TemporaryDirectory() as temp_dir1:
            with tempfile.TemporaryDirectory() as temp_dir2:
                # Create skill in first root
                skill1_dir = os.path.join(temp_dir1, "skill1")
                os.makedirs(skill1_dir)
                with open(os.path.join(skill1_dir, "SKILL.md"), "w") as f:
                    f.write("---\nname: skill1\n---\n# Skill 1")
                
                # Create skill in second root
                skill2_dir = os.path.join(temp_dir2, "skill2")
                os.makedirs(skill2_dir)
                with open(os.path.join(skill2_dir, "SKILL.md"), "w") as f:
                    f.write("---\nname: skill2\n---\n# Skill 2")
                
                discovery = SkillDiscovery([temp_dir1, temp_dir2])
                skill_paths = discovery.scan()
                
                assert len(skill_paths) == 2
                assert skill1_dir in skill_paths
                assert skill2_dir in skill_paths
    
    def test_scan_ignores_files(self):
        """Test that scan ignores files in skill roots."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create a file (not directory) in root
            file_path = os.path.join(temp_dir, "not-a-directory.txt")
            with open(file_path, "w") as f:
                f.write("This is a file")
            
            # Create valid skill directory
            skill_dir = os.path.join(temp_dir, "valid-skill")
            os.makedirs(skill_dir)
            with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                f.write("---\nname: valid-skill\n---\n# Valid Skill")
            
            discovery = SkillDiscovery([temp_dir])
            skill_paths = discovery.scan()
            
            assert len(skill_paths) == 1
            assert skill_paths[0] == skill_dir


class TestSkillRegistry:
    """Test SkillRegistry functionality."""
    
    def test_registry_initialization(self):
        """Test SkillRegistry initializes with adapter."""
        adapter = SkillsRefAdapter()
        registry = SkillRegistry(adapter)
        
        assert registry.adapter == adapter
        assert registry._skills == {}
    
    def test_register_single_skill(self):
        """Test registering a single skill."""
        with tempfile.TemporaryDirectory() as temp_dir:
            skill_dir = os.path.join(temp_dir, "test-skill")
            os.makedirs(skill_dir)
            
            skill_md_content = """---
name: test-skill
description: A test skill for registration
license: MIT
compatibility: ["python"]
allowed_tools: ["file_read"]
---

# Test Skill

This is a test skill.
"""
            
            with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                f.write(skill_md_content)
            
            adapter = SkillsRefAdapter()
            registry = SkillRegistry(adapter)
            registry.register_skills([skill_dir])
            
            # Check skill was registered
            skills = registry.list_skills()
            assert len(skills) == 1
            
            skill = skills[0]
            assert skill.name == "test-skill"
            assert skill.description == "A test skill for registration"
            assert skill.path == skill_dir
            assert skill.license == "MIT"
            assert skill.compatibility == ["python"]
            assert skill.allowed_tools == ["file_read"]
            assert skill.is_activated is False
            assert skill.body_content is None
    
    def test_register_multiple_skills(self):
        """Test registering multiple skills."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create first skill
            skill1_dir = os.path.join(temp_dir, "skill1")
            os.makedirs(skill1_dir)
            with open(os.path.join(skill1_dir, "SKILL.md"), "w") as f:
                f.write("---\nname: skill1\ndescription: First skill\n---\n# Skill 1")
            
            # Create second skill
            skill2_dir = os.path.join(temp_dir, "skill2")
            os.makedirs(skill2_dir)
            with open(os.path.join(skill2_dir, "SKILL.md"), "w") as f:
                f.write("---\nname: skill2\ndescription: Second skill\n---\n# Skill 2")
            
            adapter = SkillsRefAdapter()
            registry = SkillRegistry(adapter)
            registry.register_skills([skill1_dir, skill2_dir])
            
            # Check both skills were registered
            skills = registry.list_skills()
            assert len(skills) == 2
            
            skill_names = [skill.name for skill in skills]
            assert "skill1" in skill_names
            assert "skill2" in skill_names
    
    def test_get_skill_by_name(self):
        """Test getting skill by name."""
        with tempfile.TemporaryDirectory() as temp_dir:
            skill_dir = os.path.join(temp_dir, "test-skill")
            os.makedirs(skill_dir)
            
            with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                f.write("---\nname: test-skill\ndescription: A test skill\n---\n# Test")
            
            adapter = SkillsRefAdapter()
            registry = SkillRegistry(adapter)
            registry.register_skills([skill_dir])
            
            # Test getting existing skill
            skill = registry.get_skill("test-skill")
            assert skill is not None
            assert skill.name == "test-skill"
            
            # Test getting non-existent skill
            non_existent = registry.get_skill("non-existent")
            assert non_existent is None
    
    def test_register_skill_without_name(self):
        """Test registering skill without name in frontmatter."""
        with tempfile.TemporaryDirectory() as temp_dir:
            skill_dir = os.path.join(temp_dir, "unnamed-skill")
            os.makedirs(skill_dir)
            
            # SKILL.md without name field
            with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                f.write("---\ndescription: A skill without name\n---\n# Unnamed")
            
            adapter = SkillsRefAdapter()
            registry = SkillRegistry(adapter)
            registry.register_skills([skill_dir])
            
            skills = registry.list_skills()
            assert len(skills) == 1
            
            skill = skills[0]
            # Should use directory name as fallback
            assert skill.name == "unnamed-skill"
            assert skill.description == "A skill without name"
    
    def test_register_skill_with_invalid_frontmatter(self):
        """Test registering skill with invalid frontmatter."""
        with tempfile.TemporaryDirectory() as temp_dir:
            skill_dir = os.path.join(temp_dir, "invalid-skill")
            os.makedirs(skill_dir)
            
            # SKILL.md with invalid YAML
            with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                f.write("---\ninvalid: yaml: content:\n---\n# Invalid")
            
            adapter = SkillsRefAdapter()
            registry = SkillRegistry(adapter)
            
            # Should not raise exception, but handle gracefully
            registry.register_skills([skill_dir])
            
            # Should still register with fallback metadata
            skills = registry.list_skills()
            assert len(skills) == 1
            
            skill = skills[0]
            assert skill.name == "invalid-skill"
    
    def test_register_skill_without_skill_md(self):
        """Test registering skill directory without SKILL.md."""
        with tempfile.TemporaryDirectory() as temp_dir:
            skill_dir = os.path.join(temp_dir, "no-skill-md")
            os.makedirs(skill_dir)
            
            adapter = SkillsRefAdapter()
            registry = SkillRegistry(adapter)
            registry.register_skills([skill_dir])
            
            # Should still register with fallback metadata
            skills = registry.list_skills()
            assert len(skills) == 1
            
            skill = skills[0]
            assert skill.name == "no-skill-md"
            assert "Skill without SKILL.md" in skill.description
    
    def test_progressive_disclosure_metadata_only(self):
        """Test that registry only loads metadata, not body content."""
        with tempfile.TemporaryDirectory() as temp_dir:
            skill_dir = os.path.join(temp_dir, "test-skill")
            os.makedirs(skill_dir)
            
            skill_md_content = """---
name: test-skill
description: A test skill
---

# Test Skill

This is the body content that should not be loaded during registration.

## Instructions

Do something useful.
"""
            
            with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                f.write(skill_md_content)
            
            adapter = SkillsRefAdapter()
            registry = SkillRegistry(adapter)
            registry.register_skills([skill_dir])
            
            skill = registry.get_skill("test-skill")
            assert skill is not None
            assert skill.name == "test-skill"
            assert skill.description == "A test skill"
            # Body content should not be loaded
            assert skill.body_content is None
            assert skill.is_activated is False