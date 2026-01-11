"""
Script execution component.

This module provides the ScriptRunner class for secure execution
of Node.js, Python, and Bash scripts with timeout and output limits.
"""

import os
import subprocess
import time
import logging
from typing import List, Optional, Callable, Dict, Any
from .config import ScriptRunnerConfig
from .models import ScriptResult
from .exceptions import get_error_handler, ScriptExecutionError


class SecurityHooks:
    """Security governance hooks for script execution."""
    
    def __init__(self):
        self.sandbox_hook: Optional[Callable[[str, str], bool]] = None
        self.allowlist_hook: Optional[Callable[[str, str], bool]] = None
        self.confirmation_hook: Optional[Callable[[str, str], bool]] = None
        self.logging_hook: Optional[Callable[[str, str, Dict[str, Any]], None]] = None
    
    def set_sandbox_hook(self, hook: Callable[[str, str], bool]):
        """Set sandbox validation hook. Returns True if execution is allowed."""
        self.sandbox_hook = hook
    
    def set_allowlist_hook(self, hook: Callable[[str, str], bool]):
        """Set allowlist validation hook. Returns True if script is allowed."""
        self.allowlist_hook = hook
    
    def set_confirmation_hook(self, hook: Callable[[str, str], bool]):
        """Set user confirmation hook. Returns True if user confirms execution."""
        self.confirmation_hook = hook
    
    def set_logging_hook(self, hook: Callable[[str, str, Dict[str, Any]], None]):
        """Set security event logging hook."""
        self.logging_hook = hook


class ScriptRunner:
    """
    Component for secure script execution.
    
    Supports Node.js, Python, and Bash scripts with configurable
    timeout and output limits, plus security governance hooks.
    """
    
    def __init__(self, config: ScriptRunnerConfig):
        """Initialize script runner with configuration."""
        self.config = config
        self.security_hooks = SecurityHooks()
        self.error_handler = get_error_handler()
        self.logger = logging.getLogger(__name__)
    
    def run(self, skill_root: str, script_path: str, 
            args: Optional[List[str]] = None, 
            stdin: Optional[str] = None) -> ScriptResult:
        """Execute script and return result."""
        full_script_path = os.path.join(skill_root, script_path)
        
        if not os.path.exists(full_script_path):
            error = self.error_handler.handle_script_execution_error(
                script_path, "unknown", "not_found", 
                f"Script not found: {script_path}"
            )
            return ScriptResult(
                exit_code=1,
                stdout="",
                stderr=str(error),
                execution_time=0.0,
                script_type="unknown"
            )
        
        script_type = self._detect_script_type(full_script_path)
        
        # Apply security hooks
        if not self._apply_security_hooks(skill_root, script_path):
            error = self.error_handler.handle_script_execution_error(
                script_path, script_type, "security_blocked",
                "Script execution blocked by security policy"
            )
            return ScriptResult(
                exit_code=1,
                stdout="",
                stderr=str(error),
                execution_time=0.0,
                script_type=script_type
            )
        
        try:
            command = self._build_command(script_type, full_script_path, args or [])
        except ValueError as e:
            error = self.error_handler.handle_script_execution_error(
                script_path, script_type, "unsupported_type", str(e)
            )
            return ScriptResult(
                exit_code=1,
                stdout="",
                stderr=str(error),
                execution_time=0.0,
                script_type=script_type
            )
        
        start_time = time.time()
        
        try:
            # Execute script with timeout and output limits
            process = subprocess.Popen(
                command,
                cwd=skill_root,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            stdout, stderr = process.communicate(
                input=stdin,
                timeout=self.config.timeout_seconds
            )
            
            # Apply output size limits
            if len(stdout) > self.config.max_output_bytes:
                stdout = stdout[:self.config.max_output_bytes] + "\n[Output truncated]"
            
            if len(stderr) > self.config.max_output_bytes:
                stderr = stderr[:self.config.max_output_bytes] + "\n[Error output truncated]"
            
            execution_time = time.time() - start_time
            
            result = ScriptResult(
                exit_code=process.returncode,
                stdout=stdout,
                stderr=stderr,
                execution_time=execution_time,
                script_type=script_type
            )
            
            # Log execution result
            if process.returncode != 0:
                self.logger.warning(f"Script {script_path} exited with code {process.returncode}")
            else:
                self.logger.info(f"Successfully executed script {script_path}")
            
            return result
            
        except subprocess.TimeoutExpired:
            process.kill()
            execution_time = time.time() - start_time
            
            error = self.error_handler.handle_script_execution_error(
                script_path, script_type, "timeout",
                f"Script execution timed out after {self.config.timeout_seconds} seconds",
                exit_code=124
            )
            
            return ScriptResult(
                exit_code=124,  # Standard timeout exit code
                stdout="",
                stderr=str(error),
                execution_time=execution_time,
                script_type=script_type
            )
        
        except Exception as e:
            execution_time = time.time() - start_time
            
            error = self.error_handler.handle_script_execution_error(
                script_path, script_type, "execution_failed", str(e)
            )
            
            return ScriptResult(
                exit_code=1,
                stdout="",
                stderr=str(error),
                execution_time=execution_time,
                script_type=script_type
            )
    
    def _detect_script_type(self, script_path: str) -> str:
        """Detect script type based on file extension and shebang."""
        _, ext = os.path.splitext(script_path)
        
        if ext == '.js':
            return 'node'
        elif ext == '.py':
            return 'python'
        elif ext in ['.sh', '.bash']:
            return 'bash'
        
        # Check shebang for extensionless files
        try:
            with open(script_path, 'r') as f:
                first_line = f.readline().strip()
                if first_line.startswith('#!'):
                    if 'node' in first_line:
                        return 'node'
                    elif 'python' in first_line:
                        return 'python'
                    elif 'bash' in first_line or 'sh' in first_line:
                        return 'bash'
        except:
            pass
        
        return 'unknown'
    
    def _build_command(self, script_type: str, script_path: str, args: List[str]) -> List[str]:
        """Build command array for script execution."""
        if script_type == 'node':
            return ['node', script_path] + args
        elif script_type == 'python':
            return ['python', script_path] + args
        elif script_type == 'bash':
            return ['bash', script_path] + args
        else:
            raise ValueError(f"Unsupported script type: {script_type}")
    
    def _apply_security_hooks(self, skill_root: str, script_path: str) -> bool:
        """Apply security governance hooks."""
        script_type = self._detect_script_type(os.path.join(skill_root, script_path))
        
        # Log security event
        security_event = {
            "event_type": "script_execution_request",
            "skill_root": skill_root,
            "script_path": script_path,
            "script_type": script_type,
            "timestamp": time.time()
        }
        
        if self.security_hooks.logging_hook:
            self.security_hooks.logging_hook(skill_root, script_path, security_event)
        else:
            # Default logging
            self.logger.info(f"Script execution requested: {script_path} (type: {script_type})")
        
        # Check if interpreter is allowed
        if script_type not in self.config.allowed_interpreters:
            self._log_security_violation("interpreter_not_allowed", skill_root, script_path, {
                "script_type": script_type,
                "allowed_interpreters": self.config.allowed_interpreters
            })
            return False
        
        # Apply sandbox hook
        if self.security_hooks.sandbox_hook:
            if not self.security_hooks.sandbox_hook(skill_root, script_path):
                self._log_security_violation("sandbox_rejected", skill_root, script_path, {})
                return False
        
        # Apply allowlist hook
        if self.security_hooks.allowlist_hook:
            if not self.security_hooks.allowlist_hook(skill_root, script_path):
                self._log_security_violation("allowlist_rejected", skill_root, script_path, {})
                return False
        
        # Apply confirmation hook
        if self.security_hooks.confirmation_hook:
            if not self.security_hooks.confirmation_hook(skill_root, script_path):
                self._log_security_violation("user_rejected", skill_root, script_path, {})
                return False
        
        # Log successful security check
        if self.security_hooks.logging_hook:
            success_event = security_event.copy()
            success_event["event_type"] = "script_execution_approved"
            self.security_hooks.logging_hook(skill_root, script_path, success_event)
        else:
            self.logger.info(f"Script execution approved: {script_path}")
        
        return True
    
    def _log_security_violation(self, violation_type: str, skill_root: str, script_path: str, details: Dict[str, Any]):
        """Log security violation event."""
        violation_event = {
            "event_type": "security_violation",
            "violation_type": violation_type,
            "skill_root": skill_root,
            "script_path": script_path,
            "timestamp": time.time(),
            **details
        }
        
        if self.security_hooks.logging_hook:
            self.security_hooks.logging_hook(skill_root, script_path, violation_event)
        else:
            self.logger.warning(f"Security violation: {violation_type} for {script_path}")
    
    def get_security_hooks(self) -> SecurityHooks:
        """Get the security hooks instance for configuration."""
        return self.security_hooks