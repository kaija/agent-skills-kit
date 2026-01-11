"""
Skills-Ref integration adapter.

This module provides the SkillsRefAdapter class that encapsulates
skills-ref functionality and supports both library and CLI integration modes.
"""

import os
import subprocess
import json
import yaml
import logging
from typing import Dict, List, Any, Optional
from .models import ValidationResult
from .exceptions import get_error_handler, SkillsRefIntegrationError


class SkillsRefAdapter:
    """
    Adapter for skills-ref integration.
    
    Supports both library import and CLI bridge modes for integrating
    with the official skills-ref implementation. Delegates frontmatter parsing,
    skill validation, and XML prompt generation to skills-ref.
    """
    
    def __init__(self, mode: str = "library"):
        """Initialize adapter with integration mode."""
        if mode not in ["library", "cli"]:
            raise ValueError("Mode must be 'library' or 'cli'")
        
        self.mode = mode
        self.error_handler = get_error_handler()
        self.logger = logging.getLogger(__name__)
        self._skills_ref = None
        self._cli_available = False
        
        # Try to initialize skills-ref integration
        self._initialize_skills_ref()
    
    def _initialize_skills_ref(self):
        """Initialize skills-ref integration based on mode."""
        if self.mode == "library":
            try:
                # Try to import skills-ref as Python library
                import skills_ref
                self._skills_ref = skills_ref
                self.logger.info("Successfully initialized skills-ref library integration")
                return
            except ImportError as e:
                # Fall back to CLI mode if library import fails
                self.error_handler.handle_skills_ref_error("library_import", e, fallback_available=True)
                self.mode = "cli"
        
        # Initialize CLI mode
        if self.mode == "cli":
            self._cli_available = self._check_cli_availability()
            if self._cli_available:
                self.logger.info("Successfully initialized skills-ref CLI integration")
            else:
                self.error_handler.handle_skills_ref_error(
                    "cli_initialization", 
                    Exception("CLI not available"), 
                    fallback_available=True
                )
    
    def _check_cli_availability(self) -> bool:
        """Check if skills-ref CLI is available."""
        try:
            result = subprocess.run(
                ["skills-ref", "--version"], 
                capture_output=True, 
                text=True, 
                timeout=5
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.SubprocessError):
            return False
    
    def parse_frontmatter(self, skill_path: str) -> Dict[str, Any]:
        """
        Parse SKILL.md YAML frontmatter.
        
        Delegates to skills-ref for consistent parsing behavior.
        Falls back to basic implementation if skills-ref is unavailable.
        """
        # Try to delegate to skills-ref first
        if self._skills_ref:
            try:
                # Use skills-ref library if available
                result = self._skills_ref.parse_frontmatter(skill_path)
                self.logger.debug(f"Successfully parsed frontmatter using library for {skill_path}")
                return result
            except Exception as e:
                self.error_handler.handle_skills_ref_error("parse_frontmatter", e, fallback_available=True)
        
        elif self._cli_available:
            try:
                # Use skills-ref CLI if available
                result = self._parse_frontmatter_cli(skill_path)
                self.logger.debug(f"Successfully parsed frontmatter using CLI for {skill_path}")
                return result
            except Exception as e:
                self.error_handler.handle_skills_ref_error("parse_frontmatter_cli", e, fallback_available=True)
        
        # Fallback to basic implementation
        self.logger.debug(f"Using fallback frontmatter parsing for {skill_path}")
        return self._parse_frontmatter_fallback(skill_path)
    
    def _parse_frontmatter_cli(self, skill_path: str) -> Dict[str, Any]:
        """Parse frontmatter using skills-ref CLI."""
        try:
            result = subprocess.run(
                ["skills-ref", "parse", skill_path],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                # Assume CLI returns JSON
                return json.loads(result.stdout)
            else:
                raise RuntimeError(f"CLI failed with code {result.returncode}: {result.stderr}")
                
        except (subprocess.TimeoutExpired, json.JSONDecodeError, subprocess.SubprocessError) as e:
            raise RuntimeError(f"CLI execution failed: {e}")
    
    def _parse_frontmatter_fallback(self, skill_path: str) -> Dict[str, Any]:
        """Fallback frontmatter parsing implementation."""
        skill_md_path = os.path.join(skill_path, "SKILL.md")
        
        if not os.path.exists(skill_md_path):
            return {
                "name": os.path.basename(skill_path),
                "description": "Skill without SKILL.md"
            }
        
        try:
            with open(skill_md_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Parse YAML frontmatter
            if content.startswith('---\n'):
                # Find the end of frontmatter
                end_marker = content.find('\n---\n', 4)
                if end_marker != -1:
                    frontmatter_content = content[4:end_marker]
                    
                    try:
                        # Use PyYAML for proper YAML parsing
                        metadata = yaml.safe_load(frontmatter_content) or {}
                        return metadata
                    except yaml.YAMLError:
                        # Fall back to simple parsing if YAML fails
                        return self._simple_frontmatter_parse(frontmatter_content)
            
            # If no frontmatter found, return basic metadata
            return {
                "name": os.path.basename(skill_path),
                "description": "Skill without frontmatter"
            }
            
        except Exception as e:
            self.logger.warning(f"Failed to parse frontmatter for {skill_path}: {e}")
            return {
                "name": os.path.basename(skill_path),
                "description": "Failed to parse skill metadata"
            }
    
    def _simple_frontmatter_parse(self, frontmatter_content: str) -> Dict[str, Any]:
        """Simple key-value frontmatter parsing as fallback."""
        metadata = {}
        for line in frontmatter_content.split('\n'):
            line = line.strip()
            if ':' in line and not line.startswith('#'):
                key, value = line.split(':', 1)
                key = key.strip()
                value = value.strip()
                
                # Handle quoted strings
                if value.startswith('"') and value.endswith('"'):
                    value = value[1:-1]
                elif value.startswith("'") and value.endswith("'"):
                    value = value[1:-1]
                # Handle lists (basic)
                elif value.startswith('[') and value.endswith(']'):
                    # Simple list parsing
                    list_content = value[1:-1]
                    if list_content:
                        items = [item.strip().strip('"\'') for item in list_content.split(',')]
                        value = items
                    else:
                        value = []
                
                metadata[key] = value
        
        return metadata
    
    def validate_skill(self, skill_path: str) -> ValidationResult:
        """
        Validate single skill directory.
        
        Delegates to skills-ref for consistent validation behavior.
        Falls back to basic validation if skills-ref is unavailable.
        """
        # Try to delegate to skills-ref first
        if self._skills_ref:
            try:
                # Use skills-ref library if available
                result = self._skills_ref.validate_skill(skill_path)
                validation_result = ValidationResult(
                    is_valid=result.is_valid,
                    errors=result.errors,
                    warnings=result.warnings
                )
                self.logger.debug(f"Successfully validated skill using library: {skill_path}")
                return validation_result
            except Exception as e:
                self.error_handler.handle_skills_ref_error("validate_skill", e, fallback_available=True)
        
        elif self._cli_available:
            try:
                # Use skills-ref CLI if available
                result = self._validate_skill_cli(skill_path)
                self.logger.debug(f"Successfully validated skill using CLI: {skill_path}")
                return result
            except Exception as e:
                self.error_handler.handle_skills_ref_error("validate_skill_cli", e, fallback_available=True)
        
        # Fallback to basic validation
        self.logger.debug(f"Using fallback validation for {skill_path}")
        return self._validate_skill_fallback(skill_path)
    
    def _validate_skill_cli(self, skill_path: str) -> ValidationResult:
        """Validate skill using skills-ref CLI."""
        try:
            result = subprocess.run(
                ["skills-ref", "validate", skill_path],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                # Assume CLI returns JSON with validation results
                validation_data = json.loads(result.stdout)
                return ValidationResult(
                    is_valid=validation_data.get("is_valid", True),
                    errors=validation_data.get("errors", []),
                    warnings=validation_data.get("warnings", [])
                )
            else:
                # CLI failed, treat as validation error
                return ValidationResult(
                    is_valid=False,
                    errors=[f"CLI validation failed: {result.stderr}"],
                    warnings=[]
                )
                
        except (subprocess.TimeoutExpired, json.JSONDecodeError, subprocess.SubprocessError) as e:
            return ValidationResult(
                is_valid=False,
                errors=[f"CLI execution failed: {e}"],
                warnings=[]
            )
    
    def _validate_skill_fallback(self, skill_path: str) -> ValidationResult:
        """Fallback skill validation implementation."""
        errors = []
        warnings = []
        
        # Check if skill directory exists
        if not os.path.exists(skill_path):
            errors.append(f"Skill directory does not exist: {skill_path}")
            return ValidationResult(is_valid=False, errors=errors, warnings=warnings)
        
        if not os.path.isdir(skill_path):
            errors.append(f"Skill path is not a directory: {skill_path}")
            return ValidationResult(is_valid=False, errors=errors, warnings=warnings)
        
        # Check for SKILL.md
        skill_md_path = os.path.join(skill_path, "SKILL.md")
        if not os.path.exists(skill_md_path):
            errors.append("Missing required SKILL.md file")
        else:
            # Try to parse frontmatter to validate structure
            try:
                metadata = self._parse_frontmatter_fallback(skill_path)
                if not metadata.get("name"):
                    warnings.append("SKILL.md frontmatter missing 'name' field")
                if not metadata.get("description"):
                    warnings.append("SKILL.md frontmatter missing 'description' field")
            except Exception as e:
                errors.append(f"Failed to parse SKILL.md: {e}")
        
        # Check optional directories
        scripts_dir = os.path.join(skill_path, "scripts")
        if not os.path.exists(scripts_dir):
            warnings.append("No scripts directory found")
        
        references_dir = os.path.join(skill_path, "references")
        assets_dir = os.path.join(skill_path, "assets")
        if not os.path.exists(references_dir) and not os.path.exists(assets_dir):
            warnings.append("No references or assets directories found")
        
        is_valid = len(errors) == 0
        return ValidationResult(is_valid=is_valid, errors=errors, warnings=warnings)
    
    def to_prompt_xml(self, skill_dirs: List[str], 
                      include_location: bool = False) -> str:
        """
        Generate <available_skills> XML.
        
        Delegates to skills-ref to-prompt functionality for consistent XML generation.
        Falls back to basic implementation if skills-ref is unavailable.
        """
        # Try to delegate to skills-ref first
        if self._skills_ref:
            try:
                # Use skills-ref library if available
                result = self._skills_ref.to_prompt_xml(skill_dirs, include_location)
                self.logger.debug(f"Successfully generated XML using library for {len(skill_dirs)} skills")
                return result
            except Exception as e:
                self.error_handler.handle_skills_ref_error("to_prompt_xml", e, fallback_available=True)
        
        elif self._cli_available:
            try:
                # Use skills-ref CLI if available
                result = self._to_prompt_xml_cli(skill_dirs, include_location)
                self.logger.debug(f"Successfully generated XML using CLI for {len(skill_dirs)} skills")
                return result
            except Exception as e:
                self.error_handler.handle_skills_ref_error("to_prompt_xml_cli", e, fallback_available=True)
        
        # Fallback to basic implementation
        self.logger.debug(f"Using fallback XML generation for {len(skill_dirs)} skills")
        return self._to_prompt_xml_fallback(skill_dirs, include_location)
    
    def _to_prompt_xml_cli(self, skill_dirs: List[str], include_location: bool = False) -> str:
        """Generate XML using skills-ref CLI."""
        try:
            cmd = ["skills-ref", "to-prompt"]
            if include_location:
                cmd.append("--include-location")
            cmd.extend(skill_dirs)
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=15
            )
            
            if result.returncode == 0:
                return result.stdout.strip()
            else:
                raise RuntimeError(f"CLI failed with code {result.returncode}: {result.stderr}")
                
        except (subprocess.TimeoutExpired, subprocess.SubprocessError) as e:
            raise RuntimeError(f"CLI execution failed: {e}")
    
    def _to_prompt_xml_fallback(self, skill_dirs: List[str], include_location: bool = False) -> str:
        """Fallback XML generation implementation."""
        xml_parts = ["<available_skills>"]
        
        for skill_dir in skill_dirs:
            try:
                # Parse skill metadata
                metadata = self._parse_frontmatter_fallback(skill_dir)
                skill_name = metadata.get("name", os.path.basename(skill_dir))
                skill_description = metadata.get("description", "No description available")
                
                # Build skill XML element
                if include_location:
                    xml_parts.append(f'  <skill name="{skill_name}" location="{skill_dir}">')
                else:
                    xml_parts.append(f'  <skill name="{skill_name}">')
                
                xml_parts.append(f'    <description>{skill_description}</description>')
                
                # Add compatibility info if available
                compatibility = metadata.get("compatibility")
                if compatibility:
                    if isinstance(compatibility, list):
                        compat_str = ", ".join(compatibility)
                    else:
                        compat_str = str(compatibility)
                    xml_parts.append(f'    <compatibility>{compat_str}</compatibility>')
                
                # Add allowed tools if available
                allowed_tools = metadata.get("allowed_tools")
                if allowed_tools:
                    if isinstance(allowed_tools, list):
                        tools_str = ", ".join(allowed_tools)
                    else:
                        tools_str = str(allowed_tools)
                    xml_parts.append(f'    <allowed_tools>{tools_str}</allowed_tools>')
                
                xml_parts.append("  </skill>")
                
            except Exception as e:
                # Include error skill entry
                skill_name = os.path.basename(skill_dir)
                if include_location:
                    xml_parts.append(f'  <skill name="{skill_name}" location="{skill_dir}">')
                else:
                    xml_parts.append(f'  <skill name="{skill_name}">')
                xml_parts.append(f'    <description>Error loading skill: {e}</description>')
                xml_parts.append("  </skill>")
        
        xml_parts.append("</available_skills>")
        return "\n".join(xml_parts)