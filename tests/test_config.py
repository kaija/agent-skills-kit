"""
Unit tests for configuration models.
"""

import pytest
from agent_skills_kit.config import (
    ResourceLimits, ScriptRunnerConfig, LoopConfig, SkillsKitConfig
)


class TestResourceLimits:
    """Test ResourceLimits configuration."""
    
    def test_resource_limits_defaults(self):
        """Test ResourceLimits with default values."""
        limits = ResourceLimits()
        
        assert limits.max_file_size_bytes == 1024 * 1024  # 1MB
        assert limits.max_lines == 10000
        assert '.md' in limits.allowed_extensions
        assert '.txt' in limits.allowed_extensions
        assert '.json' in limits.allowed_extensions
        assert '.yaml' in limits.allowed_extensions
        assert '.yml' in limits.allowed_extensions
    
    def test_resource_limits_custom(self):
        """Test ResourceLimits with custom values."""
        limits = ResourceLimits(
            max_file_size_bytes=512 * 1024,  # 512KB
            max_lines=5000,
            allowed_extensions=['.md', '.txt']
        )
        
        assert limits.max_file_size_bytes == 512 * 1024
        assert limits.max_lines == 5000
        assert limits.allowed_extensions == ['.md', '.txt']


class TestScriptRunnerConfig:
    """Test ScriptRunnerConfig configuration."""
    
    def test_script_runner_config_defaults(self):
        """Test ScriptRunnerConfig with default values."""
        config = ScriptRunnerConfig()
        
        assert config.timeout_seconds == 30
        assert config.max_output_bytes == 1024 * 1024  # 1MB
        assert 'node' in config.allowed_interpreters
        assert 'python' in config.allowed_interpreters
        assert 'bash' in config.allowed_interpreters
        assert config.sandbox_enabled is True
        assert config.require_confirmation is False
        assert config.enable_logging is True
        assert '*.js' in config.allowed_script_patterns
        assert '*.py' in config.allowed_script_patterns
        assert '*.sh' in config.allowed_script_patterns
    
    def test_script_runner_config_custom(self):
        """Test ScriptRunnerConfig with custom values."""
        config = ScriptRunnerConfig(
            timeout_seconds=60,
            max_output_bytes=2 * 1024 * 1024,  # 2MB
            allowed_interpreters=['python'],
            sandbox_enabled=False,
            require_confirmation=True,
            enable_logging=False,
            allowed_script_patterns=['*.py']
        )
        
        assert config.timeout_seconds == 60
        assert config.max_output_bytes == 2 * 1024 * 1024
        assert config.allowed_interpreters == ['python']
        assert config.sandbox_enabled is False
        assert config.require_confirmation is True
        assert config.enable_logging is False
        assert config.allowed_script_patterns == ['*.py']


class TestLoopConfig:
    """Test LoopConfig configuration."""
    
    def test_loop_config_defaults(self):
        """Test LoopConfig with default values."""
        config = LoopConfig()
        
        assert config.max_steps == 100
        assert config.max_tool_calls == 500
        assert config.repetition_threshold == 3
        assert config.no_progress_threshold == 5
    
    def test_loop_config_custom(self):
        """Test LoopConfig with custom values."""
        config = LoopConfig(
            max_steps=50,
            max_tool_calls=200,
            repetition_threshold=5,
            no_progress_threshold=10
        )
        
        assert config.max_steps == 50
        assert config.max_tool_calls == 200
        assert config.repetition_threshold == 5
        assert config.no_progress_threshold == 10


class TestSkillsKitConfig:
    """Test SkillsKitConfig configuration."""
    
    def test_skills_kit_config_minimal(self):
        """Test SkillsKitConfig with minimal required fields."""
        config = SkillsKitConfig(
            skill_roots=["/path/to/skills"]
        )
        
        assert config.skill_roots == ["/path/to/skills"]
        assert config.skills_ref_mode == "library"
        assert isinstance(config.resource_limits, ResourceLimits)
        assert isinstance(config.script_config, ScriptRunnerConfig)
        assert isinstance(config.loop_config, LoopConfig)
    
    def test_skills_kit_config_full(self):
        """Test SkillsKitConfig with all fields customized."""
        resource_limits = ResourceLimits(max_file_size_bytes=512 * 1024)
        script_config = ScriptRunnerConfig(timeout_seconds=60)
        loop_config = LoopConfig(max_steps=50)
        
        config = SkillsKitConfig(
            skill_roots=["/path/to/skills", "/another/path"],
            skills_ref_mode="cli",
            resource_limits=resource_limits,
            script_config=script_config,
            loop_config=loop_config
        )
        
        assert config.skill_roots == ["/path/to/skills", "/another/path"]
        assert config.skills_ref_mode == "cli"
        assert config.resource_limits is resource_limits
        assert config.script_config is script_config
        assert config.loop_config is loop_config