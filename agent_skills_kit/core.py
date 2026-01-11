"""
Core SkillsKit class - main public API.

This module provides the main SkillsKit class that serves as the primary
interface for all Agent Skills Kit functionality.
"""

import os
import logging
from typing import List, Optional
from .config import SkillsKitConfig
from .models import SkillRecord, ResourceContent, ScriptResult, ValidationReport
from .skills_ref import SkillsRefAdapter
from .discovery import SkillDiscovery, SkillRegistry
from .script_runner import ScriptRunner
from .loop_orchestrator import LoopOrchestrator
from .exceptions import (
    get_error_handler, PathSecurityError, ResourceLimitError, 
    SkillDiscoveryError, ConfigurationError
)


class SkillsKit:
    """
    Main API class for Agent Skills Kit.
    
    Provides unified interface for skill discovery, validation, activation,
    resource loading, script execution, and loop control.
    """
    
    def __init__(self, config: SkillsKitConfig):
        """Initialize SkillsKit instance."""
        self.config = config
        self.error_handler = get_error_handler()
        self.logger = logging.getLogger(__name__)
        
        # Validate configuration
        self._validate_configuration()
        
        self._adapter = SkillsRefAdapter(config.skills_ref_mode)
        self._discovery = SkillDiscovery(config.skill_roots)
        self._registry = SkillRegistry(self._adapter)
        self._script_runner = ScriptRunner(config.script_config)
        self._loop_orchestrator = LoopOrchestrator(config.loop_config)
        
        # Initialize skill discovery
        self._initialize_skills()
    
    def _validate_configuration(self):
        """Validate configuration parameters."""
        # Use the enhanced validation from SkillsKitConfig
        errors = self.config.validate()
        if errors:
            raise ConfigurationError(
                f"Configuration validation failed: {'; '.join(errors)}",
                config_field="multiple",
                config_value=errors
            )
        
        # Additional runtime validations
        for root in self.config.skill_roots:
            if not os.path.exists(root):
                self.logger.warning(f"Skill root directory does not exist: {root}")
            elif not os.path.isdir(root):
                raise ConfigurationError(
                    f"Skill root is not a directory: {root}",
                    config_field="skill_roots",
                    config_value=root
                )
    
    def _initialize_skills(self):
        """Initialize skill discovery and registration."""
        try:
            skill_paths = self._discovery.scan()
            self._registry.register_skills(skill_paths)
            self.logger.info(f"Initialized {len(skill_paths)} skills from {len(self.config.skill_roots)} roots")
        except Exception as e:
            error = SkillDiscoveryError(
                f"Failed to initialize skills: {e}",
                details={"skill_roots": self.config.skill_roots}
            )
            self.error_handler.handle_error(error)
            raise error
    
    def discover(self) -> List[SkillRecord]:
        """Discover and return metadata for all available skills."""
        return self._registry.list_skills()
    
    def validate(self, paths: List[str]) -> ValidationReport:
        """Validate skill directories and content."""
        report = ValidationReport()
        
        for path in paths:
            result = self._adapter.validate_skill(path)
            report.results[path] = result
            
        return report
    
    def to_prompt(self, skill_dirs: List[str], mode: str = "filesystem") -> str:
        """Generate <available_skills> XML prompt."""
        include_location = (mode == "filesystem")
        return self._adapter.to_prompt_xml(skill_dirs, include_location)
    
    def activate(self, skill_name: str) -> str:
        """Activate skill and load SKILL.md body content."""
        if not skill_name or not isinstance(skill_name, str):
            raise ValueError("skill_name must be a non-empty string")
        
        skill = self._registry.get_skill(skill_name)
        if not skill:
            error = SkillDiscoveryError(
                f"Skill '{skill_name}' not found",
                details={"requested_skill": skill_name, "available_skills": [s.name for s in self._registry.list_skills()]}
            )
            self.error_handler.handle_error(error)
            raise ValueError(str(error))
        
        if not skill.is_activated:
            try:
                # Load body content from SKILL.md
                body_content = self._load_skill_body(skill.path)
                skill.is_activated = True
                skill.body_content = body_content
                self.logger.info(f"Activated skill: {skill_name}")
            except Exception as e:
                error = SkillDiscoveryError(
                    f"Failed to activate skill '{skill_name}': {e}",
                    skill_path=skill.path
                )
                self.error_handler.handle_error(error)
                raise ValueError(str(error))
        
        return skill.body_content or ""
    
    def read_resource(self, skill_name: str, relpath: str) -> ResourceContent:
        """Read skill resource file."""
        if not skill_name or not isinstance(skill_name, str):
            raise ValueError("skill_name must be a non-empty string")
        if not relpath or not isinstance(relpath, str):
            raise ValueError("relpath must be a non-empty string")
        
        skill = self._registry.get_skill(skill_name)
        if not skill:
            error = SkillDiscoveryError(
                f"Skill '{skill_name}' not found",
                details={"requested_skill": skill_name, "available_skills": [s.name for s in self._registry.list_skills()]}
            )
            self.error_handler.handle_error(error)
            raise ValueError(str(error))
        
        try:
            # Load resource content with security checks and limits
            return self._load_resource(skill.path, relpath)
        except (PathSecurityError, ResourceLimitError) as e:
            # Re-raise security and limit errors as-is
            raise ValueError(str(e))
        except Exception as e:
            error = SkillDiscoveryError(
                f"Failed to read resource '{relpath}' from skill '{skill_name}': {e}",
                skill_path=skill.path,
                details={"resource_path": relpath}
            )
            self.error_handler.handle_error(error)
            raise ValueError(str(error))
    
    def run_script(self, skill_name: str, relpath: str, 
                   args: Optional[List[str]] = None, 
                   stdin: Optional[str] = None) -> ScriptResult:
        """Execute skill script."""
        if not skill_name or not isinstance(skill_name, str):
            raise ValueError("skill_name must be a non-empty string")
        if not relpath or not isinstance(relpath, str):
            raise ValueError("relpath must be a non-empty string")
        if args is not None and not isinstance(args, list):
            raise ValueError("args must be a list of strings or None")
        if stdin is not None and not isinstance(stdin, str):
            raise ValueError("stdin must be a string or None")
        
        skill = self._registry.get_skill(skill_name)
        if not skill:
            error = SkillDiscoveryError(
                f"Skill '{skill_name}' not found",
                details={"requested_skill": skill_name, "available_skills": [s.name for s in self._registry.list_skills()]}
            )
            self.error_handler.handle_error(error)
            raise ValueError(str(error))
        
        try:
            result = self._script_runner.run(skill.path, relpath, args, stdin)
            
            # Log script execution result
            if result.exit_code != 0:
                self.logger.warning(f"Script '{relpath}' in skill '{skill_name}' exited with code {result.exit_code}")
            else:
                self.logger.info(f"Successfully executed script '{relpath}' in skill '{skill_name}'")
            
            return result
        except Exception as e:
            error = SkillDiscoveryError(
                f"Failed to execute script '{relpath}' in skill '{skill_name}': {e}",
                skill_path=skill.path,
                details={"script_path": relpath, "args": args}
            )
            self.error_handler.handle_error(error)
            raise ValueError(str(error))
    
    @property
    def loop(self) -> LoopOrchestrator:
        """Get loop orchestrator instance."""
        return self._loop_orchestrator
    
    def _validate_path_security(self, skill_root: str, relpath: str) -> str:
        """
        Validate path security and return absolute path.
        
        Prevents path traversal attacks by ensuring the resolved path
        stays within the skill root directory.
        
        Args:
            skill_root: The skill's root directory
            relpath: Relative path within the skill
            
        Returns:
            Absolute path if valid
            
        Raises:
            PathSecurityError: If path traversal is detected
        """
        # Normalize paths to handle .. and . components
        skill_root = os.path.abspath(skill_root)
        
        # Join and normalize the full path
        full_path = os.path.abspath(os.path.join(skill_root, relpath))
        
        # Check if the resolved path is within the skill root
        if not full_path.startswith(skill_root + os.sep) and full_path != skill_root:
            error = self.error_handler.handle_path_security_error(relpath, skill_root)
            raise error
        
        return full_path
    
    def _load_skill_body(self, skill_path: str) -> str:
        """
        Load SKILL.md body content from skill directory.
        
        Args:
            skill_path: Path to the skill directory
            
        Returns:
            Body content from SKILL.md (content after frontmatter)
            
        Raises:
            ValueError: If SKILL.md is not found or cannot be read
        """
        try:
            # Validate skill path security
            skill_md_path = self._validate_path_security(skill_path, "SKILL.md")
            
            if not os.path.exists(skill_md_path):
                raise ValueError(f"SKILL.md not found in skill directory: {skill_path}")
            
            with open(skill_md_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Extract body content (everything after frontmatter)
            if content.startswith('---\n'):
                # Find the end of frontmatter
                end_marker = content.find('\n---\n', 4)
                if end_marker != -1:
                    # Return content after the closing ---
                    body_content = content[end_marker + 5:].strip()
                    return body_content
            
            # If no frontmatter found, return entire content
            return content.strip()
            
        except PathSecurityError:
            # Re-raise path security errors
            raise
        except Exception as e:
            raise ValueError(f"Failed to read SKILL.md from {skill_path}: {e}")
    
    def _load_resource(self, skill_path: str, relpath: str) -> ResourceContent:
        """
        Load resource file from skill directory.
        
        Applies security checks and resource limits according to configuration.
        
        Args:
            skill_path: Path to the skill directory
            relpath: Relative path to the resource file
            
        Returns:
            ResourceContent with file content and metadata
            
        Raises:
            PathSecurityError: If path security is violated
            ResourceLimitError: If resource violates limits
            ValueError: If resource cannot be loaded
        """
        # Validate path security
        resource_path = self._validate_path_security(skill_path, relpath)
        
        if not os.path.exists(resource_path):
            raise ValueError(f"Resource not found: {relpath}")
        
        if not os.path.isfile(resource_path):
            raise ValueError(f"Resource is not a file: {relpath}")
        
        # Check file extension against allowed extensions
        _, ext = os.path.splitext(resource_path)
        if ext.lower() not in self.config.resource_limits.allowed_extensions:
            error = ResourceLimitError(
                f"File extension '{ext}' not allowed",
                resource_path=relpath,
                limit_type="allowed_extensions",
                limit_value=self.config.resource_limits.allowed_extensions,
                actual_value=ext.lower()
            )
            self.error_handler.handle_error(error)
            raise error
        
        # Check file size
        file_size = os.path.getsize(resource_path)
        if file_size > self.config.resource_limits.max_file_size_bytes:
            error = self.error_handler.handle_resource_limit_error(
                relpath, "file_size", 
                self.config.resource_limits.max_file_size_bytes, 
                file_size
            )
            raise error
        
        try:
            # Read file content
            with open(resource_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check line count
            lines = content.split('\n')
            if len(lines) > self.config.resource_limits.max_lines:
                # Log the limit violation but continue with truncated content
                self.error_handler.handle_resource_limit_error(
                    relpath, "line_count",
                    self.config.resource_limits.max_lines,
                    len(lines)
                )
                
                # Truncate to max lines and add warning
                content = '\n'.join(lines[:self.config.resource_limits.max_lines])
                content += f"\n\n[TRUNCATED: File exceeded {self.config.resource_limits.max_lines} line limit]"
            
            # Determine MIME type
            mime_type = self._get_mime_type(resource_path)
            
            return ResourceContent(
                content=content,
                mime_type=mime_type,
                size_bytes=len(content.encode('utf-8')),
                path=relpath
            )
            
        except UnicodeDecodeError:
            # Handle binary files
            raise ValueError(f"Cannot read binary file as text: {relpath}")
        except (PathSecurityError, ResourceLimitError):
            # Re-raise these specific errors
            raise
        except Exception as e:
            raise ValueError(f"Failed to read resource {relpath}: {e}")
    
    def _get_mime_type(self, file_path: str) -> str:
        """
        Determine MIME type based on file extension.
        
        Args:
            file_path: Path to the file
            
        Returns:
            MIME type string
        """
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()
        
        mime_types = {
            '.md': 'text/markdown',
            '.txt': 'text/plain',
            '.json': 'application/json',
            '.yaml': 'application/x-yaml',
            '.yml': 'application/x-yaml',
            '.html': 'text/html',
            '.xml': 'application/xml',
            '.csv': 'text/csv',
            '.py': 'text/x-python',
            '.js': 'text/javascript',
            '.ts': 'text/typescript',
            '.sh': 'text/x-shellscript',
        }
        
        return mime_types.get(ext, 'text/plain')