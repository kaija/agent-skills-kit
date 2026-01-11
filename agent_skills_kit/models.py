"""
Core data models for Agent Skills Kit.

This module defines the data structures used throughout the system,
including skill records, resource content, script results, and validation reports.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any


@dataclass
class SkillRecord:
    """Represents a skill with its metadata and runtime state."""
    
    name: str
    description: str
    path: str
    license: Optional[str] = None
    compatibility: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None
    allowed_tools: Optional[List[str]] = None
    
    # Runtime state
    is_activated: bool = False
    body_content: Optional[str] = None


@dataclass
class ResourceContent:
    """Represents content loaded from a skill resource file."""
    
    content: str
    mime_type: str
    size_bytes: int
    path: str


@dataclass
class ScriptResult:
    """Represents the result of script execution."""
    
    exit_code: int
    stdout: str
    stderr: str
    execution_time: float
    script_type: str


@dataclass
class ValidationResult:
    """Represents the result of skill validation."""
    
    is_valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


@dataclass
class ValidationReport:
    """Represents validation results for multiple skills."""
    
    results: Dict[str, ValidationResult] = field(default_factory=dict)
    
    @property
    def is_valid(self) -> bool:
        """Returns True if all skills are valid."""
        return all(result.is_valid for result in self.results.values())


@dataclass
class LoopResult:
    """Represents the result of a controlled loop execution."""
    
    final_state: Any
    steps_executed: int
    tool_calls_made: int
    termination_reason: str  # "completed", "max_steps", "max_tool_calls", "user_cancel"
    execution_time: float