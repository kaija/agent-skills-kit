"""
End-to-end integration tests for Agent Skills Kit.

Tests the complete integration of all components working together
to ensure the system functions correctly as a whole.
"""

import os
import tempfile
import pytest
from pathlib import Path
from agent_skills_kit import (
    SkillsKit, SkillsKitConfig, ConfigurationManager,
    ToolBasedAdapter, FilesystemBasedAdapter
)


class TestEndToEndIntegration:
    """Test complete end-to-end integration of all components."""
    
    @pytest.fixture
    def temp_skill_root(self):
        """Create temporary skill directory structure for testing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            skill_root = Path(temp_dir) / "skills"
            skill_root.mkdir()
            
            # Create a test skill
            test_skill = skill_root / "test-skill"
            test_skill.mkdir()
            
            # Create SKILL.md
            skill_md = test_skill / "SKILL.md"
            skill_md.write_text("""---
name: test-skill
description: A test skill for integration testing
license: MIT
compatibility: ["python", "javascript"]
allowed_tools: ["file_operations", "web_requests"]
---

# Test Skill

This is a test skill for integration testing.

## Usage

Use this skill to test the integration of all components.
""")
            
            # Create scripts directory
            scripts_dir = test_skill / "scripts"
            scripts_dir.mkdir()
            
            # Create a test script
            test_script = scripts_dir / "test.py"
            test_script.write_text("""#!/usr/bin/env python3
import sys
print("Hello from test script!")
print(f"Arguments: {sys.argv[1:]}")
""")
            test_script.chmod(0o755)
            
            # Create references directory
            refs_dir = test_skill / "references"
            refs_dir.mkdir()
            
            # Create a test reference
            test_ref = refs_dir / "api_docs.md"
            test_ref.write_text("""# API Documentation

This is test API documentation.

## Endpoints

- GET /test - Returns test data
- POST /test - Creates test data
""")
            
            # Create assets directory
            assets_dir = test_skill / "assets"
            assets_dir.mkdir()
            
            # Create a test asset
            test_asset = assets_dir / "config.json"
            test_asset.write_text('{"test": true, "value": 42}')
            
            yield str(skill_root)
    
    def test_complete_workflow(self, temp_skill_root):
        """Test complete workflow from configuration to execution."""
        # 1. Create configuration
        config = SkillsKitConfig(
            skill_roots=[temp_skill_root],
            skills_ref_mode="cli"  # Use CLI mode for testing
        )
        
        # Validate configuration
        errors = config.validate()
        assert not errors, f"Configuration validation failed: {errors}"
        
        # 2. Initialize SkillsKit
        skills_kit = SkillsKit(config)
        
        # 3. Discover skills
        skills = skills_kit.discover()
        assert len(skills) == 1
        assert skills[0].name == "test-skill"
        assert skills[0].description == "A test skill for integration testing"
        assert not skills[0].is_activated
        
        # 4. Validate skills
        skill_paths = [skill.path for skill in skills]
        validation_report = skills_kit.validate(skill_paths)
        assert validation_report.is_valid
        
        # 5. Generate prompt XML
        prompt_xml = skills_kit.to_prompt(skill_paths, mode="filesystem")
        assert "<available_skills>" in prompt_xml
        assert "test-skill" in prompt_xml
        assert "A test skill for integration testing" in prompt_xml
        
        # 6. Activate skill
        instructions = skills_kit.activate("test-skill")
        assert "# Test Skill" in instructions
        assert "This is a test skill for integration testing" in instructions
        
        # Verify skill is now activated
        activated_skills = skills_kit.discover()
        assert activated_skills[0].is_activated
        
        # 7. Read resource
        resource = skills_kit.read_resource("test-skill", "references/api_docs.md")
        assert resource.content.startswith("# API Documentation")
        assert resource.mime_type == "text/markdown"
        assert resource.path == "references/api_docs.md"
        
        # 8. Read asset
        asset = skills_kit.read_resource("test-skill", "assets/config.json")
        assert '"test": true' in asset.content
        assert asset.mime_type == "application/json"
        
        # 9. Execute script
        script_result = skills_kit.run_script("test-skill", "scripts/test.py", ["arg1", "arg2"])
        assert script_result.exit_code == 0
        assert "Hello from test script!" in script_result.stdout
        assert "Arguments: ['arg1', 'arg2']" in script_result.stdout
        assert script_result.script_type == "python"
    
    def test_tool_based_adapter_integration(self, temp_skill_root):
        """Test tool-based adapter integration."""
        config = SkillsKitConfig(skill_roots=[temp_skill_root])
        skills_kit = SkillsKit(config)
        
        # Create tool adapter
        tool_adapter = ToolBasedAdapter(skills_kit)
        tools = tool_adapter.get_tools()
        
        # Verify all required tools are available
        tool_names = [tool.name for tool in tools]
        expected_tools = [
            "skills.list_metadata",
            "skills.activate", 
            "skills.read_resource",
            "skills.run_script"
        ]
        
        for expected_tool in expected_tools:
            assert expected_tool in tool_names
        
        # Test list_metadata tool
        list_tool = next(tool for tool in tools if tool.name == "skills.list_metadata")
        metadata_list = list_tool.func()
        assert len(metadata_list) == 1
        assert metadata_list[0]["name"] == "test-skill"
        assert not metadata_list[0]["is_activated"]
        
        # Test activate tool
        activate_tool = next(tool for tool in tools if tool.name == "skills.activate")
        instructions = activate_tool.func("test-skill")
        assert "# Test Skill" in instructions
        
        # Test read_resource tool
        read_tool = next(tool for tool in tools if tool.name == "skills.read_resource")
        resource_data = read_tool.func("test-skill", "references/api_docs.md")
        assert resource_data["content"].startswith("# API Documentation")
        assert resource_data["mime_type"] == "text/markdown"
        
        # Test run_script tool
        script_tool = next(tool for tool in tools if tool.name == "skills.run_script")
        script_data = script_tool.func("test-skill", "scripts/test.py", ["test_arg"])
        assert script_data["exit_code"] == 0
        assert "Hello from test script!" in script_data["stdout"]
    
    def test_filesystem_based_adapter_integration(self, temp_skill_root):
        """Test filesystem-based adapter integration."""
        config = SkillsKitConfig(skill_roots=[temp_skill_root])
        skills_kit = SkillsKit(config)
        
        # Create filesystem adapter
        fs_adapter = FilesystemBasedAdapter(skills_kit)
        
        # Test prompt generation with locations
        prompt_xml = fs_adapter.generate_prompt_with_locations()
        assert "<available_skills>" in prompt_xml
        assert "test-skill" in prompt_xml
        assert 'location=' in prompt_xml
        
        # Test skill locations
        locations = fs_adapter.get_skill_locations()
        assert "test-skill" in locations
        assert locations["test-skill"].endswith("test-skill")
        
        # Test file path generation
        file_path = fs_adapter.get_skill_file_path("test-skill", "SKILL.md")
        assert file_path.endswith("test-skill/SKILL.md")
        assert os.path.exists(file_path)
        
        # Test system prompt generation
        system_prompt = fs_adapter.generate_system_prompt()
        assert "You have access to the following skills" in system_prompt
        assert "<available_skills>" in system_prompt
        assert "test-skill" in system_prompt
    
    def test_configuration_management_integration(self, temp_skill_root):
        """Test configuration management integration."""
        # Test configuration creation and validation
        config = ConfigurationManager.create_default_config([temp_skill_root])
        assert config.skill_roots == [temp_skill_root]
        
        # Test configuration validation
        ConfigurationManager.validate_config(config)  # Should not raise
        
        # Test configuration file operations
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            config_path = f.name
        
        try:
            # Save configuration
            config.to_file(config_path)
            assert os.path.exists(config_path)
            
            # Load configuration
            loaded_config = SkillsKitConfig.from_file(config_path)
            assert loaded_config.skill_roots == config.skill_roots
            assert loaded_config.skills_ref_mode == config.skills_ref_mode
            
            # Test configuration manager loading
            loaded_config2 = ConfigurationManager.load_config(config_path)
            assert loaded_config2.skill_roots == config.skill_roots
            
        finally:
            if os.path.exists(config_path):
                os.unlink(config_path)
    
    def test_error_handling_integration(self, temp_skill_root):
        """Test error handling across all components."""
        config = SkillsKitConfig(skill_roots=[temp_skill_root])
        skills_kit = SkillsKit(config)
        
        # Test skill not found errors
        with pytest.raises(ValueError, match="Skill 'nonexistent' not found"):
            skills_kit.activate("nonexistent")
        
        with pytest.raises(ValueError, match="Skill 'nonexistent' not found"):
            skills_kit.read_resource("nonexistent", "test.md")
        
        with pytest.raises(ValueError, match="Skill 'nonexistent' not found"):
            skills_kit.run_script("nonexistent", "test.py")
        
        # Test path security errors
        with pytest.raises(ValueError, match="path_security.*Path security violation"):
            skills_kit.read_resource("test-skill", "../../../etc/passwd")
        
        # Test resource not found errors
        with pytest.raises(ValueError, match="Resource not found"):
            skills_kit.read_resource("test-skill", "nonexistent.md")
        
        # Test script not found errors - returns result with exit_code=1
        script_result = skills_kit.run_script("test-skill", "nonexistent.py")
        assert script_result.exit_code == 1
        assert "Script not found" in script_result.stderr
    
    def test_loop_orchestrator_integration(self, temp_skill_root):
        """Test loop orchestrator integration."""
        config = SkillsKitConfig(skill_roots=[temp_skill_root])
        skills_kit = SkillsKit(config)
        
        # Test simple loop execution
        def simple_step_function(state):
            state["counter"] = state.get("counter", 0) + 1
            state["completed"] = state["counter"] >= 3
            return state
        
        initial_state = {"counter": 0}
        result = skills_kit.loop.run(initial_state, simple_step_function)
        
        assert result.termination_reason == "completed"
        assert result.steps_executed == 3
        assert result.final_state["counter"] == 3
        assert result.execution_time > 0
    
    def test_multi_skill_integration(self, temp_skill_root):
        """Test integration with multiple skills."""
        # Create a second skill
        skill_root = Path(temp_skill_root)
        second_skill = skill_root / "second-skill"
        second_skill.mkdir()
        
        skill_md = second_skill / "SKILL.md"
        skill_md.write_text("""---
name: second-skill
description: A second test skill
---

# Second Skill

This is another test skill.
""")
        
        # Initialize SkillsKit
        config = SkillsKitConfig(skill_roots=[temp_skill_root])
        skills_kit = SkillsKit(config)
        
        # Discover both skills
        skills = skills_kit.discover()
        assert len(skills) == 2
        
        skill_names = [skill.name for skill in skills]
        assert "test-skill" in skill_names
        assert "second-skill" in skill_names
        
        # Activate both skills
        instructions1 = skills_kit.activate("test-skill")
        instructions2 = skills_kit.activate("second-skill")
        
        assert "# Test Skill" in instructions1
        assert "# Second Skill" in instructions2
        
        # Generate prompt with both skills
        skill_paths = [skill.path for skill in skills]
        prompt_xml = skills_kit.to_prompt(skill_paths)
        assert "test-skill" in prompt_xml
        assert "second-skill" in prompt_xml