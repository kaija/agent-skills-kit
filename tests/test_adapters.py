"""
Unit tests for Framework Adapters.

Tests tool completeness and functionality for both ToolBasedAdapter
and FilesystemBasedAdapter implementations.
"""

import os
import tempfile
import pytest
from agent_skills_kit.core import SkillsKit
from agent_skills_kit.config import SkillsKitConfig
from agent_skills_kit.adapters import ToolBasedAdapter, FilesystemBasedAdapter, Tool


class TestToolBasedAdapter:
    """Test ToolBasedAdapter functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.skill_dir = os.path.join(self.temp_dir, "test-skill")
        os.makedirs(self.skill_dir)
        
        # Create a basic SKILL.md
        skill_md_content = """---
name: test-skill
description: A test skill for adapter testing
license: MIT
compatibility: ["python", "node"]
allowed_tools: ["file_read", "web_search"]
---

# Test Skill

This is a test skill for verifying adapter functionality.

## Usage

Use this skill to test adapter implementations.
"""
        with open(os.path.join(self.skill_dir, "SKILL.md"), "w") as f:
            f.write(skill_md_content)
        
        # Create references directory with a test file
        refs_dir = os.path.join(self.skill_dir, "references")
        os.makedirs(refs_dir)
        with open(os.path.join(refs_dir, "test_doc.md"), "w") as f:
            f.write("# Test Documentation\n\nThis is a test reference document.")
        
        # Create scripts directory with a test script
        scripts_dir = os.path.join(self.skill_dir, "scripts")
        os.makedirs(scripts_dir)
        with open(os.path.join(scripts_dir, "test_script.py"), "w") as f:
            f.write("#!/usr/bin/env python3\nprint('Hello from test script')\n")
        
        # Initialize SkillsKit and adapter
        config = SkillsKitConfig(skill_roots=[self.temp_dir])
        self.skills_kit = SkillsKit(config)
        self.adapter = ToolBasedAdapter(self.skills_kit)
    
    def teardown_method(self):
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_adapter_initialization(self):
        """Test adapter initializes correctly."""
        assert self.adapter.skills_kit == self.skills_kit
    
    def test_get_tools_completeness(self):
        """Test all required tools are available."""
        tools = self.adapter.get_tools()
        
        # Should have exactly 4 tools
        assert len(tools) == 4
        
        # Check all required tools are present
        tool_names = [tool.name for tool in tools]
        expected_tools = [
            "skills.list_metadata",
            "skills.activate",
            "skills.read_resource", 
            "skills.run_script"
        ]
        
        for expected_tool in expected_tools:
            assert expected_tool in tool_names, f"Missing required tool: {expected_tool}"
    
    def test_tool_objects_structure(self):
        """Test tool objects have correct structure."""
        tools = self.adapter.get_tools()
        
        for tool in tools:
            assert isinstance(tool, Tool)
            assert hasattr(tool, 'name')
            assert hasattr(tool, 'description')
            assert hasattr(tool, 'func')
            assert hasattr(tool, 'parameters')
            
            assert isinstance(tool.name, str)
            assert isinstance(tool.description, str)
            assert callable(tool.func)
            assert isinstance(tool.parameters, dict)
    
    def test_list_metadata_tool_functionality(self):
        """Test list_metadata tool works correctly."""
        tools = self.adapter.get_tools()
        list_metadata_tool = next(tool for tool in tools if tool.name == "skills.list_metadata")
        
        # Test tool execution
        metadata = list_metadata_tool.func()
        
        assert isinstance(metadata, list)
        assert len(metadata) == 1
        
        skill_metadata = metadata[0]
        assert skill_metadata["name"] == "test-skill"
        assert skill_metadata["description"] == "A test skill for adapter testing"
        assert skill_metadata["license"] == "MIT"
        assert skill_metadata["compatibility"] == ["python", "node"]
        assert skill_metadata["allowed_tools"] == ["file_read", "web_search"]
        assert skill_metadata["is_activated"] is False
    
    def test_activate_tool_functionality(self):
        """Test activate tool works correctly."""
        tools = self.adapter.get_tools()
        activate_tool = next(tool for tool in tools if tool.name == "skills.activate")
        
        # Test successful activation
        instructions = activate_tool.func("test-skill")
        
        assert isinstance(instructions, str)
        assert "Test Skill" in instructions
        assert "This is a test skill" in instructions
        assert "Usage" in instructions
    
    def test_activate_tool_error_handling(self):
        """Test activate tool error handling."""
        tools = self.adapter.get_tools()
        activate_tool = next(tool for tool in tools if tool.name == "skills.activate")
        
        # Test with nonexistent skill
        with pytest.raises(ValueError) as exc_info:
            activate_tool.func("nonexistent-skill")
        assert "Skill activation failed" in str(exc_info.value)
        
        # Test with empty skill name
        with pytest.raises(ValueError) as exc_info:
            activate_tool.func("")
        assert "skill_name must be a non-empty string" in str(exc_info.value)
        
        # Test with non-string skill name
        with pytest.raises(ValueError) as exc_info:
            activate_tool.func(None)
        assert "skill_name must be a non-empty string" in str(exc_info.value)
    
    def test_read_resource_tool_functionality(self):
        """Test read_resource tool works correctly."""
        tools = self.adapter.get_tools()
        read_resource_tool = next(tool for tool in tools if tool.name == "skills.read_resource")
        
        # Test successful resource reading
        resource = read_resource_tool.func("test-skill", "references/test_doc.md")
        
        assert isinstance(resource, dict)
        assert "content" in resource
        assert "mime_type" in resource
        assert "size_bytes" in resource
        assert "path" in resource
        
        assert "Test Documentation" in resource["content"]
        assert resource["mime_type"] == "text/markdown"
        assert resource["path"] == "references/test_doc.md"
        assert isinstance(resource["size_bytes"], int)
    
    def test_read_resource_tool_error_handling(self):
        """Test read_resource tool error handling."""
        tools = self.adapter.get_tools()
        read_resource_tool = next(tool for tool in tools if tool.name == "skills.read_resource")
        
        # Test with nonexistent skill
        with pytest.raises(ValueError) as exc_info:
            read_resource_tool.func("nonexistent-skill", "test.md")
        assert "Resource reading failed" in str(exc_info.value)
        
        # Test with empty skill name
        with pytest.raises(ValueError) as exc_info:
            read_resource_tool.func("", "test.md")
        assert "skill_name must be a non-empty string" in str(exc_info.value)
        
        # Test with empty relpath
        with pytest.raises(ValueError) as exc_info:
            read_resource_tool.func("test-skill", "")
        assert "relpath must be a non-empty string" in str(exc_info.value)
    
    def test_run_script_tool_functionality(self):
        """Test run_script tool works correctly."""
        tools = self.adapter.get_tools()
        run_script_tool = next(tool for tool in tools if tool.name == "skills.run_script")
        
        # Test successful script execution
        result = run_script_tool.func("test-skill", "scripts/test_script.py")
        
        assert isinstance(result, dict)
        assert "exit_code" in result
        assert "stdout" in result
        assert "stderr" in result
        assert "execution_time" in result
        assert "script_type" in result
        
        assert result["exit_code"] == 0
        assert "Hello from test script" in result["stdout"]
        assert result["script_type"] == "python"
        assert isinstance(result["execution_time"], float)
    
    def test_run_script_tool_with_args(self):
        """Test run_script tool with arguments."""
        tools = self.adapter.get_tools()
        run_script_tool = next(tool for tool in tools if tool.name == "skills.run_script")
        
        # Create a script that uses arguments
        script_path = os.path.join(self.skill_dir, "scripts", "args_script.py")
        with open(script_path, "w") as f:
            f.write("#!/usr/bin/env python3\nimport sys\nprint(f'Args: {sys.argv[1:]}')\n")
        
        # Test with arguments
        result = run_script_tool.func("test-skill", "scripts/args_script.py", ["arg1", "arg2"])
        
        assert result["exit_code"] == 0
        assert "Args: ['arg1', 'arg2']" in result["stdout"]
    
    def test_run_script_tool_error_handling(self):
        """Test run_script tool error handling."""
        tools = self.adapter.get_tools()
        run_script_tool = next(tool for tool in tools if tool.name == "skills.run_script")
        
        # Test with nonexistent skill
        with pytest.raises(ValueError) as exc_info:
            run_script_tool.func("nonexistent-skill", "test.py")
        assert "Script execution failed" in str(exc_info.value)
        
        # Test with empty skill name
        with pytest.raises(ValueError) as exc_info:
            run_script_tool.func("", "test.py")
        assert "skill_name must be a non-empty string" in str(exc_info.value)
        
        # Test with invalid args type
        with pytest.raises(ValueError) as exc_info:
            run_script_tool.func("test-skill", "scripts/test_script.py", "not-a-list")
        assert "args must be a list of strings or None" in str(exc_info.value)


class TestFilesystemBasedAdapter:
    """Test FilesystemBasedAdapter functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.skill_dir = os.path.join(self.temp_dir, "test-skill")
        os.makedirs(self.skill_dir)
        
        # Create a basic SKILL.md
        skill_md_content = """---
name: test-skill
description: A test skill for filesystem adapter testing
license: Apache-2.0
---

# Test Skill

This is a test skill for verifying filesystem adapter functionality.
"""
        with open(os.path.join(self.skill_dir, "SKILL.md"), "w") as f:
            f.write(skill_md_content)
        
        # Initialize SkillsKit and adapter
        config = SkillsKitConfig(skill_roots=[self.temp_dir])
        self.skills_kit = SkillsKit(config)
        self.adapter = FilesystemBasedAdapter(self.skills_kit)
    
    def teardown_method(self):
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_adapter_initialization(self):
        """Test adapter initializes correctly."""
        assert self.adapter.skills_kit == self.skills_kit
    
    def test_generate_prompt_with_locations(self):
        """Test generate_prompt_with_locations functionality."""
        prompt_xml = self.adapter.generate_prompt_with_locations()
        
        assert isinstance(prompt_xml, str)
        assert "<available_skills>" in prompt_xml
        assert "test-skill" in prompt_xml
    
    def test_generate_prompt_with_specific_dirs(self):
        """Test generate_prompt_with_locations with specific directories."""
        prompt_xml = self.adapter.generate_prompt_with_locations([self.skill_dir])
        
        assert isinstance(prompt_xml, str)
        assert "<available_skills>" in prompt_xml
        assert "test-skill" in prompt_xml
    
    def test_get_skill_locations(self):
        """Test get_skill_locations functionality."""
        locations = self.adapter.get_skill_locations()
        
        assert isinstance(locations, dict)
        assert "test-skill" in locations
        assert locations["test-skill"] == self.skill_dir
    
    def test_get_skill_file_path(self):
        """Test get_skill_file_path functionality."""
        skill_md_path = self.adapter.get_skill_file_path("test-skill", "SKILL.md")
        
        expected_path = os.path.join(self.skill_dir, "SKILL.md")
        assert skill_md_path == expected_path
        assert os.path.exists(skill_md_path)
    
    def test_get_skill_file_path_error_handling(self):
        """Test get_skill_file_path error handling."""
        # Test with nonexistent skill
        with pytest.raises(ValueError) as exc_info:
            self.adapter.get_skill_file_path("nonexistent-skill", "SKILL.md")
        assert "not found" in str(exc_info.value)
        
        # Test with empty skill name
        with pytest.raises(ValueError) as exc_info:
            self.adapter.get_skill_file_path("", "SKILL.md")
        assert "skill_name must be a non-empty string" in str(exc_info.value)
        
        # Test with empty relpath
        with pytest.raises(ValueError) as exc_info:
            self.adapter.get_skill_file_path("test-skill", "")
        assert "relpath must be a non-empty string" in str(exc_info.value)
        
        # Test path traversal protection
        with pytest.raises(ValueError) as exc_info:
            self.adapter.get_skill_file_path("test-skill", "../../../etc/passwd")
        assert "Path traversal detected" in str(exc_info.value)
    
    def test_generate_system_prompt(self):
        """Test generate_system_prompt functionality."""
        system_prompt = self.adapter.generate_system_prompt()
        
        assert isinstance(system_prompt, str)
        assert "You have access to the following skills" in system_prompt
        assert "<available_skills>" in system_prompt
        assert "test-skill" in system_prompt
        assert "Reading skill instructions directly" in system_prompt
        assert "references/" in system_prompt
        assert "assets/" in system_prompt
        assert "scripts/" in system_prompt
    
    def test_generate_system_prompt_with_specific_dirs(self):
        """Test generate_system_prompt with specific directories."""
        system_prompt = self.adapter.generate_system_prompt([self.skill_dir])
        
        assert isinstance(system_prompt, str)
        assert "You have access to the following skills" in system_prompt
        assert "test-skill" in system_prompt


class TestAdapterIntegration:
    """Test integration between adapters and SkillsKit."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        
        # Create multiple skills for integration testing
        for i in range(2):
            skill_dir = os.path.join(self.temp_dir, f"skill-{i}")
            os.makedirs(skill_dir)
            
            skill_md_content = f"""---
name: skill-{i}
description: Test skill number {i}
license: MIT
---

# Skill {i}

This is test skill number {i}.
"""
            with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                f.write(skill_md_content)
        
        # Initialize SkillsKit and adapters
        config = SkillsKitConfig(skill_roots=[self.temp_dir])
        self.skills_kit = SkillsKit(config)
        self.tool_adapter = ToolBasedAdapter(self.skills_kit)
        self.fs_adapter = FilesystemBasedAdapter(self.skills_kit)
    
    def teardown_method(self):
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_multiple_skills_discovery(self):
        """Test both adapters work with multiple skills."""
        # Test ToolBasedAdapter
        tools = self.tool_adapter.get_tools()
        list_metadata_tool = next(tool for tool in tools if tool.name == "skills.list_metadata")
        metadata = list_metadata_tool.func()
        
        assert len(metadata) == 2
        skill_names = [skill["name"] for skill in metadata]
        assert "skill-0" in skill_names
        assert "skill-1" in skill_names
        
        # Test FilesystemBasedAdapter
        locations = self.fs_adapter.get_skill_locations()
        assert len(locations) == 2
        assert "skill-0" in locations
        assert "skill-1" in locations
    
    def test_adapter_consistency(self):
        """Test both adapters provide consistent skill information."""
        # Get skills from ToolBasedAdapter
        tools = self.tool_adapter.get_tools()
        list_metadata_tool = next(tool for tool in tools if tool.name == "skills.list_metadata")
        tool_metadata = list_metadata_tool.func()
        
        # Get skills from FilesystemBasedAdapter
        fs_locations = self.fs_adapter.get_skill_locations()
        
        # Should have same number of skills
        assert len(tool_metadata) == len(fs_locations)
        
        # Should have same skill names
        tool_skill_names = {skill["name"] for skill in tool_metadata}
        fs_skill_names = set(fs_locations.keys())
        assert tool_skill_names == fs_skill_names