"""
Configuration models for Agent Skills Kit.

This module defines configuration classes for various components
of the skills kit, including resource limits, script execution,
and loop control parameters.
"""

import os
import json
import yaml
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional, Union
from pathlib import Path


@dataclass
class ResourceLimits:
    """Configuration for resource loading limits."""
    
    max_file_size_bytes: int = 1024 * 1024  # 1MB
    max_lines: int = 10000
    allowed_extensions: List[str] = field(
        default_factory=lambda: ['.md', '.txt', '.json', '.yaml', '.yml']
    )


@dataclass
class ScriptRunnerConfig:
    """Configuration for script execution."""
    
    timeout_seconds: int = 30
    max_output_bytes: int = 1024 * 1024  # 1MB
    allowed_interpreters: List[str] = field(
        default_factory=lambda: ['node', 'python', 'bash']
    )
    sandbox_enabled: bool = True
    require_confirmation: bool = False
    enable_logging: bool = True
    allowed_script_patterns: List[str] = field(
        default_factory=lambda: ['*.js', '*.py', '*.sh', '*.bash']
    )


@dataclass
class LoopConfig:
    """Configuration for loop control."""
    
    max_steps: int = 100
    max_tool_calls: int = 500
    repetition_threshold: int = 3
    no_progress_threshold: int = 5


@dataclass
class SkillsKitConfig:
    """Main configuration for SkillsKit."""
    
    skill_roots: List[str]
    skills_ref_mode: str = "library"  # "library" or "cli"
    resource_limits: ResourceLimits = field(default_factory=ResourceLimits)
    script_config: ScriptRunnerConfig = field(default_factory=ScriptRunnerConfig)
    loop_config: LoopConfig = field(default_factory=LoopConfig)
    
    def validate(self) -> List[str]:
        """
        Validate configuration parameters.
        
        Returns:
            List of validation error messages. Empty list if valid.
        """
        errors = []
        
        # Validate skill_roots
        if not self.skill_roots:
            errors.append("At least one skill root must be configured")
        
        for root in self.skill_roots:
            if not isinstance(root, str) or not root.strip():
                errors.append(f"Invalid skill root: {root}")
        
        # Validate skills_ref_mode
        if self.skills_ref_mode not in ["library", "cli"]:
            errors.append(f"Invalid skills_ref_mode: {self.skills_ref_mode}. Must be 'library' or 'cli'")
        
        # Validate resource limits
        if self.resource_limits.max_file_size_bytes <= 0:
            errors.append("resource_limits.max_file_size_bytes must be positive")
        
        if self.resource_limits.max_lines <= 0:
            errors.append("resource_limits.max_lines must be positive")
        
        if not self.resource_limits.allowed_extensions:
            errors.append("resource_limits.allowed_extensions cannot be empty")
        
        # Validate script config
        if self.script_config.timeout_seconds <= 0:
            errors.append("script_config.timeout_seconds must be positive")
        
        if self.script_config.max_output_bytes <= 0:
            errors.append("script_config.max_output_bytes must be positive")
        
        if not self.script_config.allowed_interpreters:
            errors.append("script_config.allowed_interpreters cannot be empty")
        
        # Validate loop config
        if self.loop_config.max_steps <= 0:
            errors.append("loop_config.max_steps must be positive")
        
        if self.loop_config.max_tool_calls <= 0:
            errors.append("loop_config.max_tool_calls must be positive")
        
        if self.loop_config.repetition_threshold <= 0:
            errors.append("loop_config.repetition_threshold must be positive")
        
        if self.loop_config.no_progress_threshold <= 0:
            errors.append("loop_config.no_progress_threshold must be positive")
        
        return errors
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SkillsKitConfig':
        """Create configuration from dictionary."""
        # Handle nested configurations
        if 'resource_limits' in data and isinstance(data['resource_limits'], dict):
            data['resource_limits'] = ResourceLimits(**data['resource_limits'])
        
        if 'script_config' in data and isinstance(data['script_config'], dict):
            data['script_config'] = ScriptRunnerConfig(**data['script_config'])
        
        if 'loop_config' in data and isinstance(data['loop_config'], dict):
            data['loop_config'] = LoopConfig(**data['loop_config'])
        
        return cls(**data)
    
    @classmethod
    def from_file(cls, file_path: Union[str, Path]) -> 'SkillsKitConfig':
        """
        Load configuration from file.
        
        Supports JSON and YAML formats based on file extension.
        
        Args:
            file_path: Path to configuration file
            
        Returns:
            SkillsKitConfig instance
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file format is unsupported or invalid
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {file_path}")
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                if file_path.suffix.lower() in ['.yaml', '.yml']:
                    data = yaml.safe_load(f)
                elif file_path.suffix.lower() == '.json':
                    data = json.load(f)
                else:
                    raise ValueError(f"Unsupported file format: {file_path.suffix}")
            
            if not isinstance(data, dict):
                raise ValueError("Configuration file must contain a dictionary")
            
            return cls.from_dict(data)
            
        except (yaml.YAMLError, json.JSONDecodeError) as e:
            raise ValueError(f"Invalid configuration file format: {e}")
        except Exception as e:
            raise ValueError(f"Failed to load configuration: {e}")
    
    def to_file(self, file_path: Union[str, Path], format: Optional[str] = None) -> None:
        """
        Save configuration to file.
        
        Args:
            file_path: Path to save configuration file
            format: File format ('json' or 'yaml'). If None, inferred from extension.
            
        Raises:
            ValueError: If format is unsupported
        """
        file_path = Path(file_path)
        
        if format is None:
            if file_path.suffix.lower() in ['.yaml', '.yml']:
                format = 'yaml'
            elif file_path.suffix.lower() == '.json':
                format = 'json'
            else:
                raise ValueError(f"Cannot infer format from extension: {file_path.suffix}")
        
        # Ensure parent directory exists
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        data = self.to_dict()
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                if format == 'yaml':
                    yaml.safe_dump(data, f, default_flow_style=False, indent=2)
                elif format == 'json':
                    json.dump(data, f, indent=2)
                else:
                    raise ValueError(f"Unsupported format: {format}")
        except Exception as e:
            raise ValueError(f"Failed to save configuration: {e}")


class ConfigurationManager:
    """
    Configuration management utility for SkillsKit.
    
    Provides methods for loading, validating, and managing configurations
    from various sources including files, environment variables, and defaults.
    """
    
    DEFAULT_CONFIG_LOCATIONS = [
        "skills_kit.yaml",
        "skills_kit.yml", 
        "skills_kit.json",
        ".skills_kit.yaml",
        ".skills_kit.yml",
        ".skills_kit.json",
        os.path.expanduser("~/.skills_kit.yaml"),
        os.path.expanduser("~/.skills_kit.yml"),
        os.path.expanduser("~/.skills_kit.json"),
    ]
    
    @classmethod
    def load_config(cls, config_path: Optional[Union[str, Path]] = None) -> SkillsKitConfig:
        """
        Load configuration from file or default locations.
        
        Args:
            config_path: Specific path to configuration file. If None, searches default locations.
            
        Returns:
            SkillsKitConfig instance
            
        Raises:
            FileNotFoundError: If no configuration file is found
            ValueError: If configuration is invalid
        """
        if config_path:
            return SkillsKitConfig.from_file(config_path)
        
        # Search default locations
        for location in cls.DEFAULT_CONFIG_LOCATIONS:
            if os.path.exists(location):
                return SkillsKitConfig.from_file(location)
        
        raise FileNotFoundError(
            f"No configuration file found in default locations: {cls.DEFAULT_CONFIG_LOCATIONS}"
        )
    
    @classmethod
    def create_default_config(cls, skill_roots: List[str]) -> SkillsKitConfig:
        """
        Create a default configuration with specified skill roots.
        
        Args:
            skill_roots: List of skill root directories
            
        Returns:
            SkillsKitConfig with default settings
        """
        return SkillsKitConfig(skill_roots=skill_roots)
    
    @classmethod
    def merge_configs(cls, base: SkillsKitConfig, override: Dict[str, Any]) -> SkillsKitConfig:
        """
        Merge configuration with override values.
        
        Args:
            base: Base configuration
            override: Dictionary of values to override
            
        Returns:
            New SkillsKitConfig with merged values
        """
        base_dict = base.to_dict()
        
        # Deep merge override values
        def deep_merge(base_dict: Dict[str, Any], override_dict: Dict[str, Any]) -> Dict[str, Any]:
            result = base_dict.copy()
            for key, value in override_dict.items():
                if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                    result[key] = deep_merge(result[key], value)
                else:
                    result[key] = value
            return result
        
        merged_dict = deep_merge(base_dict, override)
        return SkillsKitConfig.from_dict(merged_dict)
    
    @classmethod
    def validate_config(cls, config: SkillsKitConfig) -> None:
        """
        Validate configuration and raise exception if invalid.
        
        Args:
            config: Configuration to validate
            
        Raises:
            ValueError: If configuration is invalid
        """
        errors = config.validate()
        if errors:
            raise ValueError(f"Configuration validation failed: {'; '.join(errors)}")
    
    @classmethod
    def load_from_env(cls, prefix: str = "SKILLS_KIT_") -> Dict[str, Any]:
        """
        Load configuration values from environment variables.
        
        Args:
            prefix: Environment variable prefix
            
        Returns:
            Dictionary of configuration values from environment
        """
        config_dict = {}
        
        # Map environment variables to config structure
        env_mappings = {
            f"{prefix}SKILL_ROOTS": ("skill_roots", lambda x: x.split(",")),
            f"{prefix}SKILLS_REF_MODE": ("skills_ref_mode", str),
            f"{prefix}MAX_FILE_SIZE": ("resource_limits.max_file_size_bytes", int),
            f"{prefix}MAX_LINES": ("resource_limits.max_lines", int),
            f"{prefix}SCRIPT_TIMEOUT": ("script_config.timeout_seconds", int),
            f"{prefix}MAX_OUTPUT_BYTES": ("script_config.max_output_bytes", int),
            f"{prefix}MAX_STEPS": ("loop_config.max_steps", int),
            f"{prefix}MAX_TOOL_CALLS": ("loop_config.max_tool_calls", int),
        }
        
        for env_var, (config_path, converter) in env_mappings.items():
            value = os.environ.get(env_var)
            if value is not None:
                try:
                    converted_value = converter(value)
                    
                    # Handle nested paths like "resource_limits.max_file_size_bytes"
                    keys = config_path.split(".")
                    current = config_dict
                    for key in keys[:-1]:
                        if key not in current:
                            current[key] = {}
                        current = current[key]
                    current[keys[-1]] = converted_value
                    
                except (ValueError, TypeError) as e:
                    raise ValueError(f"Invalid environment variable {env_var}: {e}")
        
        return config_dict