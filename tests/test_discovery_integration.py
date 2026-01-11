"""
Integration tests for SkillDiscovery and SkillRegistry working together.
"""

import os
import tempfile
import pytest
from agent_skills_kit.discovery import SkillDiscovery, SkillRegistry
from agent_skills_kit.skills_ref import SkillsRefAdapter


class TestDiscoveryIntegration:
    """Test SkillDiscovery and SkillRegistry integration."""
    
    def test_discovery_and_registry_integration(self):
        """Test full discovery and registration workflow."""
        with tempfile.TemporaryDirectory() as temp_dir1:
            with tempfile.TemporaryDirectory() as temp_dir2:
                # Create skills in first root
                skill1_dir = os.path.join(temp_dir1, "skill1")
                os.makedirs(skill1_dir)
                with open(os.path.join(skill1_dir, "SKILL.md"), "w") as f:
                    f.write("""---
name: skill1
description: First skill
license: MIT
compatibility: ["python"]
---

# Skill 1

This is the first skill.
""")
                
                skill2_dir = os.path.join(temp_dir1, "skill2")
                os.makedirs(skill2_dir)
                with open(os.path.join(skill2_dir, "SKILL.md"), "w") as f:
                    f.write("""---
name: skill2
description: Second skill
allowed_tools: ["file_read", "web_search"]
---

# Skill 2

This is the second skill.
""")
                
                # Create skill in second root
                skill3_dir = os.path.join(temp_dir2, "skill3")
                os.makedirs(skill3_dir)
                with open(os.path.join(skill3_dir, "SKILL.md"), "w") as f:
                    f.write("""---
name: skill3
description: Third skill
---

# Skill 3

This is the third skill.
""")
                
                # Create non-skill directory (should be ignored)
                non_skill_dir = os.path.join(temp_dir1, "not-a-skill")
                os.makedirs(non_skill_dir)
                with open(os.path.join(non_skill_dir, "README.md"), "w") as f:
                    f.write("This is not a skill")
                
                # Test discovery
                discovery = SkillDiscovery([temp_dir1, temp_dir2])
                skill_paths = discovery.scan()
                
                assert len(skill_paths) == 3
                assert skill1_dir in skill_paths
                assert skill2_dir in skill_paths
                assert skill3_dir in skill_paths
                assert non_skill_dir not in skill_paths
                
                # Test registration
                adapter = SkillsRefAdapter()
                registry = SkillRegistry(adapter)
                registry.register_skills(skill_paths)
                
                # Verify all skills were registered
                skills = registry.list_skills()
                assert len(skills) == 3
                
                skill_names = [skill.name for skill in skills]
                assert "skill1" in skill_names
                assert "skill2" in skill_names
                assert "skill3" in skill_names
                
                # Verify metadata was loaded correctly
                skill1 = registry.get_skill("skill1")
                assert skill1.description == "First skill"
                assert skill1.license == "MIT"
                assert skill1.compatibility == ["python"]
                assert skill1.is_activated is False
                assert skill1.body_content is None  # Progressive disclosure
                
                skill2 = registry.get_skill("skill2")
                assert skill2.description == "Second skill"
                assert skill2.allowed_tools == ["file_read", "web_search"]
                assert skill2.is_activated is False
                assert skill2.body_content is None  # Progressive disclosure
                
                skill3 = registry.get_skill("skill3")
                assert skill3.description == "Third skill"
                assert skill3.is_activated is False
                assert skill3.body_content is None  # Progressive disclosure
    
    def test_empty_skill_roots(self):
        """Test discovery and registration with empty skill roots."""
        discovery = SkillDiscovery(["/nonexistent/path1", "/nonexistent/path2"])
        skill_paths = discovery.scan()
        
        assert skill_paths == []
        
        adapter = SkillsRefAdapter()
        registry = SkillRegistry(adapter)
        registry.register_skills(skill_paths)
        
        skills = registry.list_skills()
        assert skills == []
    
    def test_mixed_valid_invalid_skills(self):
        """Test discovery and registration with mix of valid and invalid skills."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create valid skill
            valid_skill_dir = os.path.join(temp_dir, "valid-skill")
            os.makedirs(valid_skill_dir)
            with open(os.path.join(valid_skill_dir, "SKILL.md"), "w") as f:
                f.write("""---
name: valid-skill
description: A valid skill
---

# Valid Skill
""")
            
            # Create skill with invalid frontmatter
            invalid_skill_dir = os.path.join(temp_dir, "invalid-skill")
            os.makedirs(invalid_skill_dir)
            with open(os.path.join(invalid_skill_dir, "SKILL.md"), "w") as f:
                f.write("""---
invalid: yaml: content: [
---

# Invalid Skill
""")
            
            # Create skill without SKILL.md
            no_skill_md_dir = os.path.join(temp_dir, "no-skill-md")
            os.makedirs(no_skill_md_dir)
            with open(os.path.join(no_skill_md_dir, "README.md"), "w") as f:
                f.write("This directory has no SKILL.md")
            
            # Discovery should only find directories with SKILL.md
            discovery = SkillDiscovery([temp_dir])
            skill_paths = discovery.scan()
            
            assert len(skill_paths) == 2  # valid-skill and invalid-skill
            assert valid_skill_dir in skill_paths
            assert invalid_skill_dir in skill_paths
            assert no_skill_md_dir not in skill_paths
            
            # Registry should handle all discovered skills gracefully
            adapter = SkillsRefAdapter()
            registry = SkillRegistry(adapter)
            registry.register_skills(skill_paths)
            
            skills = registry.list_skills()
            assert len(skills) == 2
            
            # Valid skill should be registered correctly
            valid_skill = registry.get_skill("valid-skill")
            assert valid_skill is not None
            assert valid_skill.description == "A valid skill"
            
            # Invalid skill should still be registered with fallback metadata
            invalid_skill = registry.get_skill("invalid-skill")
            assert invalid_skill is not None
            assert invalid_skill.name == "invalid-skill"