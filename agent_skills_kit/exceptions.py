"""
Comprehensive error handling for Agent Skills Kit.

This module defines custom exception classes and error handling utilities
for different types of errors that can occur in the skills kit.
"""

import logging
from typing import Optional, Dict, Any, List
from enum import Enum


class ErrorCategory(Enum):
    """Categories of errors in the skills kit."""
    SKILLS_REF_INTEGRATION = "skills_ref_integration"
    PATH_SECURITY = "path_security"
    RESOURCE_LIMITS = "resource_limits"
    SCRIPT_EXECUTION = "script_execution"
    LOOP_CONTROL = "loop_control"
    SKILL_DISCOVERY = "skill_discovery"
    CONFIGURATION = "configuration"


class SkillsKitError(Exception):
    """Base exception class for all Skills Kit errors."""
    
    def __init__(self, message: str, category: ErrorCategory, 
                 details: Optional[Dict[str, Any]] = None,
                 cause: Optional[Exception] = None):
        super().__init__(message)
        self.message = message
        self.category = category
        self.details = details or {}
        self.cause = cause
    
    def __str__(self) -> str:
        return f"[{self.category.value}] {self.message}"


class SkillsRefIntegrationError(SkillsKitError):
    """Errors related to skills-ref integration."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None,
                 cause: Optional[Exception] = None):
        super().__init__(message, ErrorCategory.SKILLS_REF_INTEGRATION, details, cause)


class PathSecurityError(SkillsKitError):
    """Errors related to path security violations."""
    
    def __init__(self, message: str, path: str, skill_root: str,
                 details: Optional[Dict[str, Any]] = None):
        details = details or {}
        details.update({"path": path, "skill_root": skill_root})
        super().__init__(message, ErrorCategory.PATH_SECURITY, details)


class ResourceLimitError(SkillsKitError):
    """Errors related to resource limit violations."""
    
    def __init__(self, message: str, resource_path: str, limit_type: str,
                 limit_value: Any, actual_value: Any,
                 details: Optional[Dict[str, Any]] = None):
        details = details or {}
        details.update({
            "resource_path": resource_path,
            "limit_type": limit_type,
            "limit_value": limit_value,
            "actual_value": actual_value
        })
        super().__init__(message, ErrorCategory.RESOURCE_LIMITS, details)


class ScriptExecutionError(SkillsKitError):
    """Errors related to script execution."""
    
    def __init__(self, message: str, script_path: str, script_type: str,
                 exit_code: Optional[int] = None,
                 details: Optional[Dict[str, Any]] = None):
        details = details or {}
        details.update({
            "script_path": script_path,
            "script_type": script_type,
            "exit_code": exit_code
        })
        super().__init__(message, ErrorCategory.SCRIPT_EXECUTION, details)


class LoopControlError(SkillsKitError):
    """Errors related to loop control and orchestration."""
    
    def __init__(self, message: str, termination_reason: str,
                 steps_executed: int, tool_calls_made: int,
                 details: Optional[Dict[str, Any]] = None):
        details = details or {}
        details.update({
            "termination_reason": termination_reason,
            "steps_executed": steps_executed,
            "tool_calls_made": tool_calls_made
        })
        super().__init__(message, ErrorCategory.LOOP_CONTROL, details)


class SkillDiscoveryError(SkillsKitError):
    """Errors related to skill discovery and registration."""
    
    def __init__(self, message: str, skill_path: Optional[str] = None,
                 details: Optional[Dict[str, Any]] = None):
        details = details or {}
        if skill_path:
            details["skill_path"] = skill_path
        super().__init__(message, ErrorCategory.SKILL_DISCOVERY, details)


class ConfigurationError(SkillsKitError):
    """Errors related to configuration validation and loading."""
    
    def __init__(self, message: str, config_field: Optional[str] = None,
                 config_value: Optional[Any] = None,
                 details: Optional[Dict[str, Any]] = None):
        details = details or {}
        if config_field:
            details["config_field"] = config_field
        if config_value is not None:
            details["config_value"] = config_value
        super().__init__(message, ErrorCategory.CONFIGURATION, details)


class ErrorHandler:
    """Centralized error handling and logging utility."""
    
    def __init__(self, logger_name: str = "agent_skills_kit"):
        self.logger = logging.getLogger(logger_name)
        self._error_counts: Dict[ErrorCategory, int] = {}
    
    def handle_error(self, error: SkillsKitError, 
                    context: Optional[Dict[str, Any]] = None) -> None:
        """
        Handle and log a SkillsKit error.
        
        Args:
            error: The error to handle
            context: Additional context information
        """
        # Update error counts
        self._error_counts[error.category] = self._error_counts.get(error.category, 0) + 1
        
        # Prepare log message
        log_data = {
            "category": error.category.value,
            "error_message": error.message,  # Changed from "message" to "error_message"
            "details": error.details,
            "context": context or {}
        }
        
        if error.cause:
            log_data["cause"] = str(error.cause)
        
        # Log based on error category
        if error.category in [ErrorCategory.PATH_SECURITY, ErrorCategory.SCRIPT_EXECUTION]:
            # Security-related errors are warnings
            self.logger.warning(f"Security error: {error}", extra=log_data)
        elif error.category == ErrorCategory.SKILLS_REF_INTEGRATION:
            # Integration errors are info (expected fallback behavior)
            self.logger.info(f"Integration fallback: {error}", extra=log_data)
        else:
            # Other errors are errors
            self.logger.error(f"Skills kit error: {error}", extra=log_data)
    
    def handle_skills_ref_error(self, operation: str, error: Exception,
                               fallback_available: bool = True) -> SkillsRefIntegrationError:
        """
        Handle skills-ref integration errors with appropriate fallback messaging.
        
        Args:
            operation: The operation that failed (e.g., "parse_frontmatter")
            error: The underlying error
            fallback_available: Whether fallback implementation is available
            
        Returns:
            SkillsRefIntegrationError with appropriate message
        """
        if fallback_available:
            message = f"Skills-ref {operation} failed, using fallback implementation: {error}"
        else:
            message = f"Skills-ref {operation} failed and no fallback available: {error}"
        
        skills_ref_error = SkillsRefIntegrationError(
            message=message,
            details={"operation": operation, "fallback_available": fallback_available},
            cause=error
        )
        
        self.handle_error(skills_ref_error)
        return skills_ref_error
    
    def handle_path_security_error(self, path: str, skill_root: str,
                                  violation_type: str = "path_traversal") -> PathSecurityError:
        """
        Handle path security violations.
        
        Args:
            path: The problematic path
            skill_root: The skill root directory
            violation_type: Type of security violation
            
        Returns:
            PathSecurityError
        """
        message = f"Path security violation ({violation_type}): '{path}' resolves outside skill root '{skill_root}'"
        
        security_error = PathSecurityError(
            message=message,
            path=path,
            skill_root=skill_root,
            details={"violation_type": violation_type}
        )
        
        self.handle_error(security_error)
        return security_error
    
    def handle_resource_limit_error(self, resource_path: str, limit_type: str,
                                   limit_value: Any, actual_value: Any) -> ResourceLimitError:
        """
        Handle resource limit violations.
        
        Args:
            resource_path: Path to the resource
            limit_type: Type of limit (e.g., "file_size", "line_count")
            limit_value: The configured limit
            actual_value: The actual value that exceeded the limit
            
        Returns:
            ResourceLimitError
        """
        message = f"Resource limit exceeded for '{resource_path}': {limit_type} {actual_value} > {limit_value}"
        
        limit_error = ResourceLimitError(
            message=message,
            resource_path=resource_path,
            limit_type=limit_type,
            limit_value=limit_value,
            actual_value=actual_value
        )
        
        self.handle_error(limit_error)
        return limit_error
    
    def handle_script_execution_error(self, script_path: str, script_type: str,
                                     error_type: str, error_message: str,
                                     exit_code: Optional[int] = None) -> ScriptExecutionError:
        """
        Handle script execution errors.
        
        Args:
            script_path: Path to the script
            script_type: Type of script (node, python, bash)
            error_type: Type of error (timeout, permission, not_found, etc.)
            error_message: Detailed error message
            exit_code: Script exit code if available
            
        Returns:
            ScriptExecutionError
        """
        message = f"Script execution failed ({error_type}): {error_message}"
        
        script_error = ScriptExecutionError(
            message=message,
            script_path=script_path,
            script_type=script_type,
            exit_code=exit_code,
            details={"error_type": error_type}
        )
        
        self.handle_error(script_error)
        return script_error
    
    def handle_loop_control_error(self, termination_reason: str, steps_executed: int,
                                 tool_calls_made: int, max_steps: int,
                                 max_tool_calls: int) -> LoopControlError:
        """
        Handle loop control errors.
        
        Args:
            termination_reason: Why the loop was terminated
            steps_executed: Number of steps executed
            tool_calls_made: Number of tool calls made
            max_steps: Maximum allowed steps
            max_tool_calls: Maximum allowed tool calls
            
        Returns:
            LoopControlError
        """
        message = f"Loop terminated due to {termination_reason}: {steps_executed}/{max_steps} steps, {tool_calls_made}/{max_tool_calls} tool calls"
        
        loop_error = LoopControlError(
            message=message,
            termination_reason=termination_reason,
            steps_executed=steps_executed,
            tool_calls_made=tool_calls_made,
            details={
                "max_steps": max_steps,
                "max_tool_calls": max_tool_calls
            }
        )
        
        self.handle_error(loop_error)
        return loop_error
    
    def get_error_summary(self) -> Dict[str, int]:
        """Get summary of error counts by category."""
        return {category.value: count for category, count in self._error_counts.items()}
    
    def reset_error_counts(self) -> None:
        """Reset error count statistics."""
        self._error_counts.clear()


# Global error handler instance
_global_error_handler = ErrorHandler()


def get_error_handler() -> ErrorHandler:
    """Get the global error handler instance."""
    return _global_error_handler


def set_error_handler(handler: ErrorHandler) -> None:
    """Set a custom global error handler."""
    global _global_error_handler
    _global_error_handler = handler