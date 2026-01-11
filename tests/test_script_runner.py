"""
Tests for ScriptRunner component.

This module tests the script execution functionality including
security hooks, timeout handling, and output limits.
"""

import os
import tempfile
import pytest
from unittest.mock import Mock, patch
from agent_skills_kit.script_runner import ScriptRunner, SecurityHooks
from agent_skills_kit.config import ScriptRunnerConfig
from agent_skills_kit.models import ScriptResult


class TestScriptRunner:
    """Test ScriptRunner component."""
    
    @pytest.fixture
    def config(self):
        """Create test configuration."""
        return ScriptRunnerConfig(
            timeout_seconds=5,
            max_output_bytes=1024,
            allowed_interpreters=['python', 'bash', 'node']
        )
    
    @pytest.fixture
    def script_runner(self, config):
        """Create ScriptRunner instance."""
        return ScriptRunner(config)
    
    @pytest.fixture
    def temp_skill_dir(self):
        """Create temporary skill directory with test scripts."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create scripts directory
            scripts_dir = os.path.join(temp_dir, 'scripts')
            os.makedirs(scripts_dir)
            
            # Create Python test script
            python_script = os.path.join(scripts_dir, 'test.py')
            with open(python_script, 'w') as f:
                f.write('print("Hello from Python")\n')
            
            # Create Bash test script
            bash_script = os.path.join(scripts_dir, 'test.sh')
            with open(bash_script, 'w') as f:
                f.write('#!/bin/bash\necho "Hello from Bash"\n')
            os.chmod(bash_script, 0o755)
            
            # Create Node.js test script
            node_script = os.path.join(scripts_dir, 'test.js')
            with open(node_script, 'w') as f:
                f.write('console.log("Hello from Node.js");\n')
            
            yield temp_dir
    
    def test_python_script_execution(self, script_runner, temp_skill_dir):
        """Test Python script execution."""
        result = script_runner.run(temp_skill_dir, 'scripts/test.py')
        
        assert isinstance(result, ScriptResult)
        assert result.exit_code == 0
        assert "Hello from Python" in result.stdout
        assert result.script_type == 'python'
        assert result.execution_time > 0
    
    def test_bash_script_execution(self, script_runner, temp_skill_dir):
        """Test Bash script execution."""
        result = script_runner.run(temp_skill_dir, 'scripts/test.sh')
        
        assert isinstance(result, ScriptResult)
        assert result.exit_code == 0
        assert "Hello from Bash" in result.stdout
        assert result.script_type == 'bash'
        assert result.execution_time > 0
    
    @pytest.mark.skipif(os.system('which node') != 0, reason="Node.js not available")
    def test_node_script_execution(self, script_runner, temp_skill_dir):
        """Test Node.js script execution."""
        result = script_runner.run(temp_skill_dir, 'scripts/test.js')
        
        assert isinstance(result, ScriptResult)
        assert result.exit_code == 0
        assert "Hello from Node.js" in result.stdout
        assert result.script_type == 'node'
        assert result.execution_time > 0
    
    def test_script_not_found(self, script_runner, temp_skill_dir):
        """Test handling of non-existent script."""
        result = script_runner.run(temp_skill_dir, 'scripts/nonexistent.py')
        
        assert result.exit_code == 1
        assert "Script not found" in result.stderr
        assert result.script_type == 'unknown'
    
    def test_script_with_arguments(self, script_runner, temp_skill_dir):
        """Test script execution with arguments."""
        # Create script that echoes arguments
        script_path = os.path.join(temp_skill_dir, 'scripts', 'echo_args.py')
        with open(script_path, 'w') as f:
            f.write('import sys\nprint(" ".join(sys.argv[1:]))\n')
        
        result = script_runner.run(temp_skill_dir, 'scripts/echo_args.py', ['arg1', 'arg2'])
        
        assert result.exit_code == 0
        assert "arg1 arg2" in result.stdout
    
    def test_script_with_stdin(self, script_runner, temp_skill_dir):
        """Test script execution with stdin input."""
        # Create script that reads from stdin
        script_path = os.path.join(temp_skill_dir, 'scripts', 'read_stdin.py')
        with open(script_path, 'w') as f:
            f.write('import sys\nprint(sys.stdin.read().strip())\n')
        
        result = script_runner.run(temp_skill_dir, 'scripts/read_stdin.py', stdin="test input")
        
        assert result.exit_code == 0
        assert "test input" in result.stdout
    
    def test_timeout_handling(self, temp_skill_dir):
        """Test script timeout handling."""
        # Create script that runs longer than timeout
        script_path = os.path.join(temp_skill_dir, 'scripts', 'long_running.py')
        with open(script_path, 'w') as f:
            f.write('import time\ntime.sleep(10)\nprint("Should not reach here")\n')
        
        config = ScriptRunnerConfig(timeout_seconds=1)
        script_runner = ScriptRunner(config)
        
        result = script_runner.run(temp_skill_dir, 'scripts/long_running.py')
        
        assert result.exit_code == 124  # Timeout exit code
        assert "timed out" in result.stderr
        assert result.execution_time >= 1.0
    
    def test_output_size_limit(self, temp_skill_dir):
        """Test output size limiting."""
        # Create script that produces large output
        script_path = os.path.join(temp_skill_dir, 'scripts', 'large_output.py')
        with open(script_path, 'w') as f:
            f.write('print("x" * 2000)\n')
        
        config = ScriptRunnerConfig(max_output_bytes=100)
        script_runner = ScriptRunner(config)
        
        result = script_runner.run(temp_skill_dir, 'scripts/large_output.py')
        
        assert result.exit_code == 0
        assert len(result.stdout) <= 120  # 100 + "[Output truncated]"
        assert "[Output truncated]" in result.stdout
    
    def test_script_type_detection(self, script_runner):
        """Test script type detection."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Test extension-based detection
            py_file = os.path.join(temp_dir, 'test.py')
            with open(py_file, 'w') as f:
                f.write('print("test")\n')
            assert script_runner._detect_script_type(py_file) == 'python'
            
            js_file = os.path.join(temp_dir, 'test.js')
            with open(js_file, 'w') as f:
                f.write('console.log("test");\n')
            assert script_runner._detect_script_type(js_file) == 'node'
            
            sh_file = os.path.join(temp_dir, 'test.sh')
            with open(sh_file, 'w') as f:
                f.write('echo "test"\n')
            assert script_runner._detect_script_type(sh_file) == 'bash'
            
            # Test shebang-based detection
            shebang_file = os.path.join(temp_dir, 'test')
            with open(shebang_file, 'w') as f:
                f.write('#!/usr/bin/python3\nprint("test")\n')
            assert script_runner._detect_script_type(shebang_file) == 'python'


class TestSecurityHooks:
    """Test security governance hooks."""
    
    @pytest.fixture
    def script_runner(self):
        """Create ScriptRunner with security enabled."""
        config = ScriptRunnerConfig(sandbox_enabled=True)
        return ScriptRunner(config)
    
    @pytest.fixture
    def temp_skill_dir(self):
        """Create temporary skill directory."""
        with tempfile.TemporaryDirectory() as temp_dir:
            scripts_dir = os.path.join(temp_dir, 'scripts')
            os.makedirs(scripts_dir)
            
            script_path = os.path.join(scripts_dir, 'test.py')
            with open(script_path, 'w') as f:
                f.write('print("test")\n')
            
            yield temp_dir
    
    def test_sandbox_hook_allow(self, script_runner, temp_skill_dir):
        """Test sandbox hook allowing execution."""
        sandbox_hook = Mock(return_value=True)
        script_runner.get_security_hooks().set_sandbox_hook(sandbox_hook)
        
        result = script_runner.run(temp_skill_dir, 'scripts/test.py')
        
        assert result.exit_code == 0
        sandbox_hook.assert_called_once_with(temp_skill_dir, 'scripts/test.py')
    
    def test_sandbox_hook_deny(self, script_runner, temp_skill_dir):
        """Test sandbox hook denying execution."""
        sandbox_hook = Mock(return_value=False)
        script_runner.get_security_hooks().set_sandbox_hook(sandbox_hook)
        
        result = script_runner.run(temp_skill_dir, 'scripts/test.py')
        
        assert result.exit_code == 1
        assert "blocked by security policy" in result.stderr
        sandbox_hook.assert_called_once_with(temp_skill_dir, 'scripts/test.py')
    
    def test_allowlist_hook_allow(self, script_runner, temp_skill_dir):
        """Test allowlist hook allowing execution."""
        allowlist_hook = Mock(return_value=True)
        script_runner.get_security_hooks().set_allowlist_hook(allowlist_hook)
        
        result = script_runner.run(temp_skill_dir, 'scripts/test.py')
        
        assert result.exit_code == 0
        allowlist_hook.assert_called_once_with(temp_skill_dir, 'scripts/test.py')
    
    def test_allowlist_hook_deny(self, script_runner, temp_skill_dir):
        """Test allowlist hook denying execution."""
        allowlist_hook = Mock(return_value=False)
        script_runner.get_security_hooks().set_allowlist_hook(allowlist_hook)
        
        result = script_runner.run(temp_skill_dir, 'scripts/test.py')
        
        assert result.exit_code == 1
        assert "blocked by security policy" in result.stderr
        allowlist_hook.assert_called_once_with(temp_skill_dir, 'scripts/test.py')
    
    def test_confirmation_hook_allow(self, script_runner, temp_skill_dir):
        """Test confirmation hook allowing execution."""
        confirmation_hook = Mock(return_value=True)
        script_runner.get_security_hooks().set_confirmation_hook(confirmation_hook)
        
        result = script_runner.run(temp_skill_dir, 'scripts/test.py')
        
        assert result.exit_code == 0
        confirmation_hook.assert_called_once_with(temp_skill_dir, 'scripts/test.py')
    
    def test_confirmation_hook_deny(self, script_runner, temp_skill_dir):
        """Test confirmation hook denying execution."""
        confirmation_hook = Mock(return_value=False)
        script_runner.get_security_hooks().set_confirmation_hook(confirmation_hook)
        
        result = script_runner.run(temp_skill_dir, 'scripts/test.py')
        
        assert result.exit_code == 1
        assert "blocked by security policy" in result.stderr
        confirmation_hook.assert_called_once_with(temp_skill_dir, 'scripts/test.py')
    
    def test_logging_hook(self, script_runner, temp_skill_dir):
        """Test security event logging hook."""
        logging_hook = Mock()
        script_runner.get_security_hooks().set_logging_hook(logging_hook)
        
        result = script_runner.run(temp_skill_dir, 'scripts/test.py')
        
        assert result.exit_code == 0
        # Should be called twice: once for request, once for approval
        assert logging_hook.call_count == 2
        
        # Check first call (request)
        first_call = logging_hook.call_args_list[0]
        assert first_call[0][0] == temp_skill_dir
        assert first_call[0][1] == 'scripts/test.py'
        assert first_call[0][2]['event_type'] == 'script_execution_request'
        
        # Check second call (approval)
        second_call = logging_hook.call_args_list[1]
        assert second_call[0][2]['event_type'] == 'script_execution_approved'
    
    def test_disallowed_interpreter(self, temp_skill_dir):
        """Test rejection of disallowed interpreter."""
        config = ScriptRunnerConfig(allowed_interpreters=['python'])  # Only allow Python
        script_runner = ScriptRunner(config)
        
        # Create a bash script
        script_path = os.path.join(temp_skill_dir, 'scripts', 'test.sh')
        with open(script_path, 'w') as f:
            f.write('#!/bin/bash\necho "test"\n')
        
        result = script_runner.run(temp_skill_dir, 'scripts/test.sh')
        
        assert result.exit_code == 1
        assert "blocked by security policy" in result.stderr
    
    def test_multiple_security_hooks(self, script_runner, temp_skill_dir):
        """Test multiple security hooks working together."""
        sandbox_hook = Mock(return_value=True)
        allowlist_hook = Mock(return_value=True)
        confirmation_hook = Mock(return_value=True)
        logging_hook = Mock()
        
        hooks = script_runner.get_security_hooks()
        hooks.set_sandbox_hook(sandbox_hook)
        hooks.set_allowlist_hook(allowlist_hook)
        hooks.set_confirmation_hook(confirmation_hook)
        hooks.set_logging_hook(logging_hook)
        
        result = script_runner.run(temp_skill_dir, 'scripts/test.py')
        
        assert result.exit_code == 0
        sandbox_hook.assert_called_once()
        allowlist_hook.assert_called_once()
        confirmation_hook.assert_called_once()
        assert logging_hook.call_count == 2  # Request and approval


class TestScriptRunnerProperties:
    """Property-based tests for ScriptRunner."""
    
    @pytest.fixture
    def temp_skill_dir(self):
        """Create temporary skill directory for property tests."""
        with tempfile.TemporaryDirectory() as temp_dir:
            scripts_dir = os.path.join(temp_dir, 'scripts')
            os.makedirs(scripts_dir)
            yield temp_dir
    
    def test_resource_limits_enforcement_property(self, temp_skill_dir):
        """
        Feature: agent-skills-kit, Property 4: Resource Limits Enforcement
        For any script execution, timeout and output limits should be enforced
        **Validates: Requirements 4.4, 4.5, 8.3**
        """
        from hypothesis import given, strategies as st
        
        @given(
            timeout_seconds=st.integers(min_value=1, max_value=5),
            max_output_bytes=st.integers(min_value=10, max_value=1000),
            output_size=st.integers(min_value=100, max_value=5000)
        )
        def property_test(timeout_seconds, max_output_bytes, output_size):
            # Create script that produces large output
            script_path = os.path.join(temp_skill_dir, 'scripts', 'test_limits.py')
            with open(script_path, 'w') as f:
                f.write(f'print("x" * {output_size})\n')
            
            config = ScriptRunnerConfig(
                timeout_seconds=timeout_seconds,
                max_output_bytes=max_output_bytes
            )
            script_runner = ScriptRunner(config)
            
            result = script_runner.run(temp_skill_dir, 'scripts/test_limits.py')
            
            # Property: Output should never exceed max_output_bytes + truncation message
            max_allowed = max_output_bytes + len("\n[Output truncated]")
            assert len(result.stdout) <= max_allowed, f"Output size {len(result.stdout)} exceeds limit {max_allowed}"
            
            # Property: If output was truncated, truncation message should be present
            if output_size > max_output_bytes:
                assert "[Output truncated]" in result.stdout, "Large output should be truncated"
            
            # Property: Execution should complete within reasonable time of timeout
            if result.exit_code != 124:  # Not timed out
                assert result.execution_time <= timeout_seconds + 1.0, f"Execution time {result.execution_time} exceeds timeout {timeout_seconds}"
        
        # Run the property test
        property_test()
    
    def test_timeout_enforcement_property(self, temp_skill_dir):
        """
        Feature: agent-skills-kit, Property 4: Resource Limits Enforcement (timeout)
        For any script that runs longer than timeout, it should be terminated
        **Validates: Requirements 4.4, 8.3**
        """
        from hypothesis import given, strategies as st, settings
        
        @given(
            timeout_seconds=st.integers(min_value=1, max_value=2),
            sleep_time=st.integers(min_value=3, max_value=5)
        )
        @settings(deadline=None, max_examples=10)  # Disable deadline for timeout tests
        def property_test(timeout_seconds, sleep_time):
            # Create script that sleeps longer than timeout
            script_path = os.path.join(temp_skill_dir, 'scripts', 'test_timeout.py')
            with open(script_path, 'w') as f:
                f.write(f'import time\ntime.sleep({sleep_time})\nprint("Should not reach here")\n')
            
            config = ScriptRunnerConfig(timeout_seconds=timeout_seconds)
            script_runner = ScriptRunner(config)
            
            result = script_runner.run(temp_skill_dir, 'scripts/test_timeout.py')
            
            # Property: Long-running scripts should be terminated with timeout exit code
            if sleep_time > timeout_seconds:
                assert result.exit_code == 124, f"Expected timeout exit code 124, got {result.exit_code}"
                assert "timed out" in result.stderr, "Timeout error message should be present"
                assert result.execution_time >= timeout_seconds, f"Execution time {result.execution_time} should be at least {timeout_seconds}"
        
        # Run the property test
        property_test()
    
    def test_security_event_logging_property(self, temp_skill_dir):
        """
        Feature: agent-skills-kit, Property 7: Security Event Logging
        For any security-related event, the system should log the event with appropriate details
        **Validates: Requirements 4.7, 8.4**
        """
        from hypothesis import given, strategies as st
        from unittest.mock import Mock
        
        @given(
            script_name=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'))),
            allow_execution=st.booleans(),
            interpreter_type=st.sampled_from(['python', 'bash', 'node'])
        )
        def property_test(script_name, allow_execution, interpreter_type):
            # Create script with appropriate extension
            extensions = {'python': '.py', 'bash': '.sh', 'node': '.js'}
            script_filename = f"{script_name}{extensions[interpreter_type]}"
            script_path = os.path.join(temp_skill_dir, 'scripts', script_filename)
            
            # Ensure scripts directory exists
            os.makedirs(os.path.join(temp_skill_dir, 'scripts'), exist_ok=True)
            
            with open(script_path, 'w') as f:
                if interpreter_type == 'python':
                    f.write('print("test")\n')
                elif interpreter_type == 'bash':
                    f.write('#!/bin/bash\necho "test"\n')
                else:  # node
                    f.write('console.log("test");\n')
            
            # Set up script runner with logging hook
            config = ScriptRunnerConfig(allowed_interpreters=[interpreter_type])
            script_runner = ScriptRunner(config)
            
            # Mock logging hook to capture events
            logging_hook = Mock()
            script_runner.get_security_hooks().set_logging_hook(logging_hook)
            
            # Optionally set up other hooks to control execution
            if not allow_execution:
                sandbox_hook = Mock(return_value=False)
                script_runner.get_security_hooks().set_sandbox_hook(sandbox_hook)
            
            # Execute script
            result = script_runner.run(temp_skill_dir, f'scripts/{script_filename}')
            
            # Property: Logging hook should always be called for security events
            assert logging_hook.call_count >= 1, "Security events should be logged"
            
            # Property: First call should be for script execution request
            first_call = logging_hook.call_args_list[0]
            assert first_call[0][0] == temp_skill_dir, "Skill root should be logged"
            assert first_call[0][1] == f'scripts/{script_filename}', "Script path should be logged"
            
            event_data = first_call[0][2]
            assert event_data['event_type'] == 'script_execution_request', "Event type should be logged"
            assert event_data['script_type'] == interpreter_type, "Script type should be logged"
            assert 'timestamp' in event_data, "Timestamp should be logged"
            
            # Property: If execution was allowed, approval event should be logged
            if allow_execution and result.exit_code != 1:
                approval_calls = [call for call in logging_hook.call_args_list 
                                if call[0][2].get('event_type') == 'script_execution_approved']
                assert len(approval_calls) >= 1, "Approval event should be logged for allowed executions"
            
            # Property: If execution was denied, violation event should be logged
            if not allow_execution:
                violation_calls = [call for call in logging_hook.call_args_list 
                                 if call[0][2].get('event_type') == 'security_violation']
                assert len(violation_calls) >= 1, "Security violation should be logged for denied executions"
                
                violation_event = violation_calls[0][0][2]
                assert 'violation_type' in violation_event, "Violation type should be logged"
                assert 'timestamp' in violation_event, "Violation timestamp should be logged"
        
        # Run the property test
        property_test()