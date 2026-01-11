"""
Multi-step loop control orchestrator.

This module provides the LoopOrchestrator class for controlling
multi-step execution loops with limits and guards.
"""

import time
import logging
from typing import Any, Callable, Dict, List
from .config import LoopConfig
from .models import LoopResult
from .exceptions import get_error_handler, LoopControlError


class LoopOrchestrator:
    """
    Orchestrator for controlled multi-step execution loops.
    
    Implements hard limits (max_steps, max_tool_calls) and guards
    (repetition_guard, no_progress_guard) to prevent infinite loops
    and resource exhaustion.
    """
    
    def __init__(self, config: LoopConfig):
        """Initialize loop orchestrator with configuration."""
        self.config = config
        self.error_handler = get_error_handler()
        self.logger = logging.getLogger(__name__)
        self._reset_state()
    
    def _reset_state(self):
        """Reset internal state for new loop execution."""
        self._steps_executed = 0
        self._tool_calls_made = 0
        self._action_history: List[str] = []
        self._progress_history: List[Any] = []
        self._start_time = None
    
    def run(self, initial_state: Any, step_function: Callable) -> LoopResult:
        """Execute controlled loop with step function."""
        self._reset_state()
        self._start_time = time.time()
        
        current_state = initial_state
        termination_reason = "completed"
        
        self.logger.info(f"Starting loop execution with max_steps={self.config.max_steps}, max_tool_calls={self.config.max_tool_calls}")
        
        while True:
            # Check hard limits
            if self._steps_executed >= self.config.max_steps:
                termination_reason = "max_steps"
                self.error_handler.handle_loop_control_error(
                    termination_reason, self._steps_executed, self._tool_calls_made,
                    self.config.max_steps, self.config.max_tool_calls
                )
                break
            
            if self._tool_calls_made >= self.config.max_tool_calls:
                termination_reason = "max_tool_calls"
                self.error_handler.handle_loop_control_error(
                    termination_reason, self._steps_executed, self._tool_calls_made,
                    self.config.max_steps, self.config.max_tool_calls
                )
                break
            
            # Execute step
            try:
                step_result = step_function(current_state)
                
                # Update state and counters
                current_state = step_result
                self._steps_executed += 1
                
                # Track action for repetition guard
                action_signature = self._get_action_signature(step_result)
                self._action_history.append(action_signature)
                
                # Track progress for no-progress guard
                self._progress_history.append(step_result)
                
                # Check guards
                if self._check_repetition_guard(action_signature):
                    termination_reason = "repetition_detected"
                    self.logger.warning(f"Loop terminated due to repetition detection at step {self._steps_executed}")
                    break
                
                if self._check_no_progress_guard():
                    termination_reason = "no_progress"
                    self.logger.warning(f"Loop terminated due to no progress detection at step {self._steps_executed}")
                    break
                
                # Check for explicit completion
                if self._is_completed(step_result):
                    termination_reason = "completed"
                    self.logger.info(f"Loop completed successfully after {self._steps_executed} steps")
                    break
                    
            except KeyboardInterrupt:
                termination_reason = "user_cancel"
                self.logger.info("Loop terminated by user cancellation")
                break
                
            except Exception as e:
                termination_reason = f"error: {str(e)}"
                self.logger.error(f"Loop terminated due to error: {e}")
                
                # Handle the error through error handler
                loop_error = LoopControlError(
                    f"Loop execution failed: {e}",
                    termination_reason=termination_reason,
                    steps_executed=self._steps_executed,
                    tool_calls_made=self._tool_calls_made,
                    details={"error": str(e)}
                )
                self.error_handler.handle_error(loop_error)
                break
        
        execution_time = time.time() - (self._start_time or time.time())
        
        result = LoopResult(
            final_state=current_state,
            steps_executed=self._steps_executed,
            tool_calls_made=self._tool_calls_made,
            termination_reason=termination_reason,
            execution_time=execution_time
        )
        
        self.logger.info(f"Loop execution completed: {termination_reason}, {self._steps_executed} steps, {execution_time:.2f}s")
        return result
    
    def _get_action_signature(self, step_result: Any) -> str:
        """Get signature for action to track repetitions."""
        # Simple implementation - can be enhanced based on step_result structure
        return str(hash(str(step_result)))
    
    def _check_repetition_guard(self, action: str) -> bool:
        """Check if action is being repeated too frequently."""
        if len(self._action_history) < self.config.repetition_threshold:
            return False
        
        # Check last N actions for repetition
        recent_actions = self._action_history[-self.config.repetition_threshold:]
        return all(a == action for a in recent_actions)
    
    def _check_no_progress_guard(self) -> bool:
        """Check if no progress is being made."""
        if len(self._progress_history) < self.config.no_progress_threshold:
            return False
        
        # Simple progress check - compare recent states
        recent_states = self._progress_history[-self.config.no_progress_threshold:]
        
        # If all recent states are identical, consider it no progress
        first_state = str(recent_states[0])
        return all(str(state) == first_state for state in recent_states)
    
    def _is_completed(self, step_result: Any) -> bool:
        """Check if step result indicates completion."""
        # Simple implementation - can be enhanced based on step_result structure
        if hasattr(step_result, 'completed'):
            return step_result.completed
        
        if isinstance(step_result, dict) and 'completed' in step_result:
            return step_result['completed']
        
        return False
    
    def increment_tool_calls(self, count: int = 1):
        """Increment tool call counter."""
        self._tool_calls_made += count