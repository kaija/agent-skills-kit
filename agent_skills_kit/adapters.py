"""
Framework adapters for Agent Skills Kit.

This module provides adapters for integrating with different agent frameworks
including tool-based and filesystem-based integration patterns.
"""

from typing import List, Dict, Any, Optional, Callable
from .core import SkillsKit


class Tool:
    """Simple tool interface for framework integration."""
    
    def __init__(self, name: str, description: str, func: Callable, parameters: Optional[Dict[str, Any]] = None):
        self.name = name
        self.description = description
        self.func = func
        self.parameters = parameters or {}


class ToolBasedAdapter:
    """
    Tool-based adapter for agent framework integration.
    
    Provides tools for list_metadata, activate, read_resource, and run_script
    that can be integrated into LangChain/ADK tool interfaces.
    
    This adapter follows the tool-based integration pattern where the agent
    interacts with skills through well-defined tool interfaces rather than
    direct file system access.
    """
    
    def __init__(self, skills_kit: SkillsKit):
        """Initialize tool adapter with SkillsKit instance."""
        self.skills_kit = skills_kit
    
    def get_tools(self) -> List[Tool]:
        """Return list of available tools for agent framework integration."""
        return [
            self._create_list_metadata_tool(),
            self._create_activate_tool(),
            self._create_read_resource_tool(),
            self._create_run_script_tool(),
        ]
    
    def _create_list_metadata_tool(self) -> Tool:
        """Create list_metadata tool for discovering available skills."""
        def list_metadata() -> List[Dict[str, Any]]:
            """
            List metadata for all available skills.
            
            Returns:
                List of skill metadata dictionaries containing name, description,
                license, compatibility, and allowed_tools information.
            """
            try:
                skills = self.skills_kit.discover()
                return [
                    {
                        "name": skill.name,
                        "description": skill.description,
                        "license": skill.license,
                        "compatibility": skill.compatibility or [],
                        "allowed_tools": skill.allowed_tools or [],
                        "is_activated": skill.is_activated,
                    }
                    for skill in skills
                ]
            except Exception as e:
                raise RuntimeError(f"Failed to list skill metadata: {e}")
        
        return Tool(
            name="skills.list_metadata",
            description="List metadata for all available skills including name, description, license, and compatibility",
            func=list_metadata,
            parameters={}
        )
    
    def _create_activate_tool(self) -> Tool:
        """Create activate tool for loading skill instructions."""
        def activate(skill_name: str) -> str:
            """
            Activate skill and return instructions.
            
            Args:
                skill_name: Name of the skill to activate
                
            Returns:
                Skill instructions (body content from SKILL.md)
                
            Raises:
                ValueError: If skill is not found
                RuntimeError: If activation fails
            """
            if not skill_name or not isinstance(skill_name, str):
                raise ValueError("skill_name must be a non-empty string")
            
            try:
                return self.skills_kit.activate(skill_name)
            except ValueError as e:
                raise ValueError(f"Skill activation failed: {e}")
            except Exception as e:
                raise RuntimeError(f"Unexpected error during skill activation: {e}")
        
        return Tool(
            name="skills.activate",
            description="Activate skill and load instructions from SKILL.md body content",
            func=activate,
            parameters={
                "skill_name": {
                    "type": "string",
                    "description": "Name of the skill to activate",
                    "required": True
                }
            }
        )
    
    def _create_read_resource_tool(self) -> Tool:
        """Create read_resource tool for loading skill resources."""
        def read_resource(skill_name: str, relpath: str) -> Dict[str, Any]:
            """
            Read resource from skill.
            
            Args:
                skill_name: Name of the skill
                relpath: Relative path to the resource within the skill
                
            Returns:
                Dictionary containing resource content, mime_type, size_bytes, and path
                
            Raises:
                ValueError: If parameters are invalid or resource not found
                RuntimeError: If resource loading fails
            """
            if not skill_name or not isinstance(skill_name, str):
                raise ValueError("skill_name must be a non-empty string")
            if not relpath or not isinstance(relpath, str):
                raise ValueError("relpath must be a non-empty string")
            
            try:
                resource = self.skills_kit.read_resource(skill_name, relpath)
                return {
                    "content": resource.content,
                    "mime_type": resource.mime_type,
                    "size_bytes": resource.size_bytes,
                    "path": resource.path,
                }
            except ValueError as e:
                raise ValueError(f"Resource reading failed: {e}")
            except Exception as e:
                raise RuntimeError(f"Unexpected error during resource reading: {e}")
        
        return Tool(
            name="skills.read_resource",
            description="Read resource file from skill (references/ or assets/ directories)",
            func=read_resource,
            parameters={
                "skill_name": {
                    "type": "string",
                    "description": "Name of the skill",
                    "required": True
                },
                "relpath": {
                    "type": "string", 
                    "description": "Relative path to the resource within the skill",
                    "required": True
                }
            }
        )
    
    def _create_run_script_tool(self) -> Tool:
        """Create run_script tool for executing skill scripts."""
        def run_script(skill_name: str, relpath: str, 
                      args: Optional[List[str]] = None, 
                      stdin: Optional[str] = None) -> Dict[str, Any]:
            """
            Execute script from skill.
            
            Args:
                skill_name: Name of the skill
                relpath: Relative path to the script within the skill
                args: Optional command line arguments for the script
                stdin: Optional stdin input for the script
                
            Returns:
                Dictionary containing exit_code, stdout, stderr, execution_time, and script_type
                
            Raises:
                ValueError: If parameters are invalid or script not found
                RuntimeError: If script execution fails
            """
            if not skill_name or not isinstance(skill_name, str):
                raise ValueError("skill_name must be a non-empty string")
            if not relpath or not isinstance(relpath, str):
                raise ValueError("relpath must be a non-empty string")
            if args is not None and not isinstance(args, list):
                raise ValueError("args must be a list of strings or None")
            if stdin is not None and not isinstance(stdin, str):
                raise ValueError("stdin must be a string or None")
            
            try:
                result = self.skills_kit.run_script(skill_name, relpath, args, stdin)
                return {
                    "exit_code": result.exit_code,
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "execution_time": result.execution_time,
                    "script_type": result.script_type,
                }
            except ValueError as e:
                raise ValueError(f"Script execution failed: {e}")
            except Exception as e:
                raise RuntimeError(f"Unexpected error during script execution: {e}")
        
        return Tool(
            name="skills.run_script",
            description="Execute script from skill (scripts/ directory) with optional arguments and stdin",
            func=run_script,
            parameters={
                "skill_name": {
                    "type": "string",
                    "description": "Name of the skill",
                    "required": True
                },
                "relpath": {
                    "type": "string",
                    "description": "Relative path to the script within the skill",
                    "required": True
                },
                "args": {
                    "type": "array",
                    "description": "Optional command line arguments for the script",
                    "items": {"type": "string"},
                    "required": False
                },
                "stdin": {
                    "type": "string",
                    "description": "Optional stdin input for the script",
                    "required": False
                }
            }
        )


class FilesystemBasedAdapter:
    """
    Filesystem-based adapter for direct file access integration.
    
    Uses skills-ref to-prompt to generate XML with location information
    for models that can read files directly. This adapter is suitable for
    agents that have file system access capabilities and can read skill
    files directly rather than through tool interfaces.
    """
    
    def __init__(self, skills_kit: SkillsKit):
        """Initialize filesystem adapter with SkillsKit instance."""
        self.skills_kit = skills_kit
    
    def generate_prompt_with_locations(self, skill_dirs: Optional[List[str]] = None) -> str:
        """
        Generate <available_skills> XML with absolute paths.
        
        Uses skills-ref to-prompt functionality to generate XML that includes
        absolute file paths, enabling models to read skill files directly.
        
        Args:
            skill_dirs: Optional list of skill directories. If None, uses all discovered skills.
            
        Returns:
            XML string containing available skills with location information
            
        Raises:
            RuntimeError: If XML generation fails
        """
        try:
            if skill_dirs is None:
                # Use all discovered skills
                skills = self.skills_kit.discover()
                skill_dirs = [skill.path for skill in skills]
            
            # Generate XML with filesystem mode to include locations
            return self.skills_kit.to_prompt(skill_dirs, mode="filesystem")
            
        except Exception as e:
            raise RuntimeError(f"Failed to generate prompt with locations: {e}")
    
    def get_skill_locations(self) -> Dict[str, str]:
        """
        Get mapping of skill names to their absolute paths.
        
        Returns:
            Dictionary mapping skill names to their absolute directory paths
        """
        try:
            skills = self.skills_kit.discover()
            return {skill.name: skill.path for skill in skills}
        except Exception as e:
            raise RuntimeError(f"Failed to get skill locations: {e}")
    
    def get_skill_file_path(self, skill_name: str, relpath: str) -> str:
        """
        Get absolute path to a specific file within a skill.
        
        This method provides the absolute path that models can use to read
        files directly from the filesystem.
        
        Args:
            skill_name: Name of the skill
            relpath: Relative path within the skill directory
            
        Returns:
            Absolute path to the requested file
            
        Raises:
            ValueError: If skill is not found or path is invalid
        """
        if not skill_name or not isinstance(skill_name, str):
            raise ValueError("skill_name must be a non-empty string")
        if not relpath or not isinstance(relpath, str):
            raise ValueError("relpath must be a non-empty string")
        
        try:
            # Get skill record to find its path
            skills = self.skills_kit.discover()
            skill = next((s for s in skills if s.name == skill_name), None)
            
            if not skill:
                raise ValueError(f"Skill '{skill_name}' not found")
            
            # Use the same path validation as SkillsKit
            import os
            skill_root = os.path.abspath(skill.path)
            full_path = os.path.abspath(os.path.join(skill_root, relpath))
            
            # Security check: ensure path is within skill root
            if not full_path.startswith(skill_root + os.sep) and full_path != skill_root:
                raise ValueError(f"Path traversal detected: '{relpath}' resolves outside skill root")
            
            return full_path
            
        except ValueError:
            raise
        except Exception as e:
            raise RuntimeError(f"Failed to get skill file path: {e}")
    
    def generate_system_prompt(self, skill_dirs: Optional[List[str]] = None) -> str:
        """
        Generate a complete system prompt for filesystem-based integration.
        
        Creates a system prompt that includes the available skills XML and
        instructions for how the model can interact with skills through
        direct file access.
        
        Args:
            skill_dirs: Optional list of skill directories. If None, uses all discovered skills.
            
        Returns:
            Complete system prompt string
        """
        try:
            skills_xml = self.generate_prompt_with_locations(skill_dirs)
            
            system_prompt = f"""You have access to the following skills through direct file system access:

{skills_xml}

You can interact with these skills by:

1. Reading skill instructions directly from the SKILL.md files at the provided locations
2. Reading additional resources from the references/ and assets/ subdirectories
3. Requesting script execution from the scripts/ subdirectories

When you need to access skill content:
- Read SKILL.md for the main skill instructions
- Read files from references/ for additional documentation and examples
- Read files from assets/ for templates, configurations, and other resources
- Request execution of scripts from scripts/ directory when needed

All file paths are absolute and can be accessed directly. Always respect the skill directory boundaries and do not attempt to access files outside the skill directories.
"""
            
            return system_prompt
            
        except Exception as e:
            raise RuntimeError(f"Failed to generate system prompt: {e}")