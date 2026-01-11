"""
Agent Skills Kit - Python library for Agent Skills compatibility support.

This library provides Agent Skills compatibility for ADK, LangChain and other 
Python agent runtimes. It reuses skills-ref core functionality and adds 
runtime-specific capabilities including skill discovery, on-demand loading, 
script execution, and multi-step loop control.
"""

from .core import SkillsKit
from .models import SkillRecord, ResourceContent, ScriptResult
from .config import SkillsKitConfig, ResourceLimits, ScriptRunnerConfig, LoopConfig, ConfigurationManager
from .adapters import ToolBasedAdapter, FilesystemBasedAdapter
from .exceptions import (
    SkillsKitError, SkillsRefIntegrationError, PathSecurityError, 
    ResourceLimitError, ScriptExecutionError, LoopControlError,
    SkillDiscoveryError, ConfigurationError, ErrorHandler, get_error_handler
)

__version__ = "0.1.0"
__all__ = [
    "SkillsKit",
    "SkillRecord", 
    "ResourceContent",
    "ScriptResult",
    "SkillsKitConfig",
    "ResourceLimits", 
    "ScriptRunnerConfig",
    "LoopConfig",
    "ConfigurationManager",
    "ToolBasedAdapter",
    "FilesystemBasedAdapter",
    # Exception classes
    "SkillsKitError",
    "SkillsRefIntegrationError",
    "PathSecurityError",
    "ResourceLimitError", 
    "ScriptExecutionError",
    "LoopControlError",
    "SkillDiscoveryError",
    "ConfigurationError",
    "ErrorHandler",
    "get_error_handler",
]