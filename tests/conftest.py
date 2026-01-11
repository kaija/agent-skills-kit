"""
Pytest configuration and fixtures for Agent Skills Kit tests.
"""

import os
import tempfile
import pytest
from typing import List
from agent_skills_kit import SkillsKit, SkillsKitConfig


@pytest.fixture
def temp_skill_root():
    """Create temporary directory for test skills."""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield temp_dir


@pytest.fixture
def sample_skill_dir(temp_skill_root):
    """Create a sample skill directory for testing."""
    skill_dir = os.path.join(temp_skill_root, "test-skill")
    os.makedirs(skill_dir)
    
    # Create SKILL.md
    skill_md_content = """---
name: test-skill
description: A test skill for unit testing
license: MIT
compatibility: ["python", "node"]
allowed_tools: ["file_read", "web_search"]
---

# Test Skill

This is a test skill for unit testing purposes.

## Usage

Use this skill to test the Agent Skills Kit functionality.
"""
    
    with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
        f.write(skill_md_content)
    
    # Create scripts directory
    scripts_dir = os.path.join(skill_dir, "scripts")
    os.makedirs(scripts_dir)
    
    # Create a simple test script
    test_script = """#!/bin/bash
echo "Hello from test script"
echo "Args: $@"
"""
    
    with open(os.path.join(scripts_dir, "test.sh"), "w") as f:
        f.write(test_script)
    
    # Make script executable
    os.chmod(os.path.join(scripts_dir, "test.sh"), 0o755)
    
    # Create references directory
    refs_dir = os.path.join(skill_dir, "references")
    os.makedirs(refs_dir)
    
    with open(os.path.join(refs_dir, "guide.md"), "w") as f:
        f.write("# Test Guide\n\nThis is a test reference document.")
    
    return skill_dir


@pytest.fixture
def skills_kit_config(sample_skill_dir):
    """Create SkillsKit configuration for testing."""
    # Get the parent directory (temp_skill_root) from the sample_skill_dir
    temp_skill_root = os.path.dirname(sample_skill_dir)
    return SkillsKitConfig(
        skill_roots=[temp_skill_root]
    )


@pytest.fixture
def skills_kit(skills_kit_config):
    """Create SkillsKit instance for testing."""
    return SkillsKit(skills_kit_config)