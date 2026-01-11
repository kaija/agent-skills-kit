#!/usr/bin/env python3
"""
Complete integration example for Agent Skills Kit.

This example demonstrates how to use all components together:
- Configuration management
- Skill discovery and activation
- Resource loading
- Script execution
- Tool-based and filesystem-based adapters
- Loop orchestration
"""

import os
import tempfile
from pathlib import Path
from agent_skills_kit import (
    SkillsKit, SkillsKitConfig, ConfigurationManager,
    ToolBasedAdapter, FilesystemBasedAdapter
)


def create_example_skill(skill_root: Path) -> Path:
    """Create an example skill for demonstration."""
    skill_dir = skill_root / "example-skill"
    skill_dir.mkdir(parents=True, exist_ok=True)
    
    # Create SKILL.md
    skill_md = skill_dir / "SKILL.md"
    skill_md.write_text("""---
name: example-skill
description: An example skill demonstrating Agent Skills Kit capabilities
license: MIT
compatibility: ["python", "javascript", "bash"]
allowed_tools: ["file_operations", "web_requests", "data_processing"]
---

# Example Skill

This skill demonstrates the capabilities of the Agent Skills Kit.

## Features

- File processing capabilities
- Web request handling
- Data transformation utilities

## Usage

1. Activate the skill to load instructions
2. Read reference documentation as needed
3. Execute scripts for specific tasks
4. Use assets for configuration templates

## Available Scripts

- `process_data.py` - Process data files
- `web_request.js` - Make web requests
- `setup.sh` - Setup environment

## References

- `api_guide.md` - API usage guide
- `examples.md` - Usage examples

## Assets

- `config_template.json` - Configuration template
- `sample_data.csv` - Sample data file
""")
    
    # Create scripts
    scripts_dir = skill_dir / "scripts"
    scripts_dir.mkdir(exist_ok=True)
    
    # Python script
    (scripts_dir / "process_data.py").write_text("""#!/usr/bin/env python3
import sys
import json

def main():
    print("Processing data with Agent Skills Kit!")
    print(f"Arguments received: {sys.argv[1:]}")
    
    # Simulate data processing
    data = {"processed": True, "args": sys.argv[1:], "status": "success"}
    print(f"Result: {json.dumps(data, indent=2)}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
""")
    
    # JavaScript script
    (scripts_dir / "web_request.js").write_text("""#!/usr/bin/env node
console.log("Making web request with Agent Skills Kit!");
console.log("Arguments:", process.argv.slice(2));

// Simulate web request
const result = {
    url: process.argv[2] || "https://api.example.com",
    method: "GET",
    status: 200,
    data: { message: "Request successful" }
};

console.log("Response:", JSON.stringify(result, null, 2));
""")
    
    # Bash script
    (scripts_dir / "setup.sh").write_text("""#!/bin/bash
echo "Setting up environment with Agent Skills Kit!"
echo "Arguments: $@"

# Simulate setup tasks
echo "✓ Installing dependencies..."
echo "✓ Configuring environment..."
echo "✓ Running tests..."
echo "Setup complete!"
""")
    
    # Make scripts executable
    for script in scripts_dir.glob("*"):
        script.chmod(0o755)
    
    # Create references
    refs_dir = skill_dir / "references"
    refs_dir.mkdir(exist_ok=True)
    
    (refs_dir / "api_guide.md").write_text("""# API Usage Guide

## Overview

This guide explains how to use the example skill's API.

## Endpoints

### Data Processing
- **Script**: `process_data.py`
- **Usage**: Process various data formats
- **Arguments**: `[input_file] [output_format]`

### Web Requests
- **Script**: `web_request.js`
- **Usage**: Make HTTP requests
- **Arguments**: `[url] [method] [headers]`

### Environment Setup
- **Script**: `setup.sh`
- **Usage**: Setup development environment
- **Arguments**: `[environment] [options]`

## Examples

```bash
# Process data
python scripts/process_data.py data.json csv

# Make web request
node scripts/web_request.js https://api.example.com GET

# Setup environment
bash scripts/setup.sh development --verbose
```
""")
    
    (refs_dir / "examples.md").write_text("""# Usage Examples

## Basic Usage

1. **Discover Skills**
   ```python
   skills = skills_kit.discover()
   print(f"Found {len(skills)} skills")
   ```

2. **Activate Skill**
   ```python
   instructions = skills_kit.activate("example-skill")
   print(instructions)
   ```

3. **Read Resources**
   ```python
   guide = skills_kit.read_resource("example-skill", "references/api_guide.md")
   print(guide.content)
   ```

4. **Execute Scripts**
   ```python
   result = skills_kit.run_script("example-skill", "scripts/process_data.py", ["input.json"])
   print(f"Exit code: {result.exit_code}")
   print(f"Output: {result.stdout}")
   ```

## Advanced Usage

### Tool-Based Integration
```python
adapter = ToolBasedAdapter(skills_kit)
tools = adapter.get_tools()

# Use with LangChain or ADK
for tool in tools:
    print(f"Tool: {tool.name} - {tool.description}")
```

### Filesystem-Based Integration
```python
fs_adapter = FilesystemBasedAdapter(skills_kit)
prompt = fs_adapter.generate_system_prompt()
print(prompt)
```

### Loop Orchestration
```python
def step_function(state):
    # Your step logic here
    state["step"] = state.get("step", 0) + 1
    state["completed"] = state["step"] >= 5
    return state

result = skills_kit.loop.run({"step": 0}, step_function)
print(f"Completed in {result.steps_executed} steps")
```
""")
    
    # Create assets
    assets_dir = skill_dir / "assets"
    assets_dir.mkdir(exist_ok=True)
    
    (assets_dir / "config_template.json").write_text("""{
  "skill_name": "example-skill",
  "version": "1.0.0",
  "settings": {
    "debug": false,
    "timeout": 30,
    "max_retries": 3
  },
  "endpoints": {
    "api_base": "https://api.example.com",
    "auth_endpoint": "/auth",
    "data_endpoint": "/data"
  },
  "features": {
    "data_processing": true,
    "web_requests": true,
    "file_operations": true
  }
}""")
    
    (assets_dir / "sample_data.csv").write_text("""id,name,value,category
1,Item A,100,electronics
2,Item B,250,books
3,Item C,75,clothing
4,Item D,150,electronics
5,Item E,300,books
""")
    
    return skill_dir


def demonstrate_basic_usage():
    """Demonstrate basic SkillsKit usage."""
    print("=== Basic Usage Demonstration ===")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        skill_root = Path(temp_dir) / "skills"
        skill_root.mkdir()
        
        # Create example skill
        skill_dir = create_example_skill(skill_root)
        print(f"Created example skill at: {skill_dir}")
        
        # Create configuration
        config = SkillsKitConfig(skill_roots=[str(skill_root)])
        print(f"Configuration: {len(config.skill_roots)} skill roots")
        
        # Initialize SkillsKit
        skills_kit = SkillsKit(config)
        print("SkillsKit initialized successfully")
        
        # Discover skills
        skills = skills_kit.discover()
        print(f"\nDiscovered {len(skills)} skills:")
        for skill in skills:
            print(f"  - {skill.name}: {skill.description}")
        
        # Activate skill
        print(f"\nActivating skill: {skills[0].name}")
        instructions = skills_kit.activate(skills[0].name)
        print(f"Instructions loaded: {len(instructions)} characters")
        print(f"First 200 characters: {instructions[:200]}...")
        
        # Read resources
        print(f"\nReading API guide...")
        api_guide = skills_kit.read_resource(skills[0].name, "references/api_guide.md")
        print(f"API guide loaded: {api_guide.size_bytes} bytes, {api_guide.mime_type}")
        
        # Read asset
        print(f"\nReading configuration template...")
        config_template = skills_kit.read_resource(skills[0].name, "assets/config_template.json")
        print(f"Config template loaded: {config_template.size_bytes} bytes")
        
        # Execute script
        print(f"\nExecuting Python script...")
        result = skills_kit.run_script(skills[0].name, "scripts/process_data.py", ["test_input", "json"])
        print(f"Script result: exit_code={result.exit_code}, execution_time={result.execution_time:.3f}s")
        print(f"Output: {result.stdout.strip()}")


def demonstrate_tool_adapter():
    """Demonstrate tool-based adapter usage."""
    print("\n=== Tool-Based Adapter Demonstration ===")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        skill_root = Path(temp_dir) / "skills"
        skill_root.mkdir()
        create_example_skill(skill_root)
        
        config = SkillsKitConfig(skill_roots=[str(skill_root)])
        skills_kit = SkillsKit(config)
        
        # Create tool adapter
        tool_adapter = ToolBasedAdapter(skills_kit)
        tools = tool_adapter.get_tools()
        
        print(f"Available tools: {len(tools)}")
        for tool in tools:
            print(f"  - {tool.name}: {tool.description}")
        
        # Use tools
        print(f"\nUsing list_metadata tool:")
        list_tool = next(t for t in tools if t.name == "skills.list_metadata")
        metadata = list_tool.func()
        print(f"  Found {len(metadata)} skills")
        
        print(f"\nUsing activate tool:")
        activate_tool = next(t for t in tools if t.name == "skills.activate")
        instructions = activate_tool.func("example-skill")
        print(f"  Activated skill, got {len(instructions)} characters of instructions")
        
        print(f"\nUsing read_resource tool:")
        read_tool = next(t for t in tools if t.name == "skills.read_resource")
        resource = read_tool.func("example-skill", "references/examples.md")
        print(f"  Read resource: {resource['size_bytes']} bytes, {resource['mime_type']}")
        
        print(f"\nUsing run_script tool:")
        script_tool = next(t for t in tools if t.name == "skills.run_script")
        script_result = script_tool.func("example-skill", "scripts/web_request.js", ["https://api.example.com"])
        print(f"  Script executed: exit_code={script_result['exit_code']}")


def demonstrate_filesystem_adapter():
    """Demonstrate filesystem-based adapter usage."""
    print("\n=== Filesystem-Based Adapter Demonstration ===")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        skill_root = Path(temp_dir) / "skills"
        skill_root.mkdir()
        create_example_skill(skill_root)
        
        config = SkillsKitConfig(skill_roots=[str(skill_root)])
        skills_kit = SkillsKit(config)
        
        # Create filesystem adapter
        fs_adapter = FilesystemBasedAdapter(skills_kit)
        
        # Generate prompt with locations
        print("Generating prompt with file locations:")
        prompt_xml = fs_adapter.generate_prompt_with_locations()
        print(f"Generated XML: {len(prompt_xml)} characters")
        print("Sample XML:")
        print(prompt_xml[:500] + "..." if len(prompt_xml) > 500 else prompt_xml)
        
        # Get skill locations
        print(f"\nSkill locations:")
        locations = fs_adapter.get_skill_locations()
        for name, path in locations.items():
            print(f"  {name}: {path}")
        
        # Get specific file path
        file_path = fs_adapter.get_skill_file_path("example-skill", "SKILL.md")
        print(f"\nSKILL.md path: {file_path}")
        print(f"File exists: {os.path.exists(file_path)}")
        
        # Generate system prompt
        system_prompt = fs_adapter.generate_system_prompt()
        print(f"\nSystem prompt generated: {len(system_prompt)} characters")
        print("First 300 characters:")
        print(system_prompt[:300] + "...")


def demonstrate_configuration_management():
    """Demonstrate configuration management features."""
    print("\n=== Configuration Management Demonstration ===")
    
    # Create default configuration
    config = ConfigurationManager.create_default_config(["/path/to/skills"])
    print(f"Default configuration created with {len(config.skill_roots)} skill roots")
    
    # Validate configuration
    try:
        ConfigurationManager.validate_config(config)
        print("Configuration validation: PASSED")
    except ValueError as e:
        print(f"Configuration validation: FAILED - {e}")
    
    # Test configuration serialization
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        config_path = f.name
    
    try:
        # Save to file
        config.to_file(config_path)
        print(f"Configuration saved to: {config_path}")
        
        # Load from file
        loaded_config = SkillsKitConfig.from_file(config_path)
        print(f"Configuration loaded: {len(loaded_config.skill_roots)} skill roots")
        
        # Test configuration merging
        override = {"skills_ref_mode": "cli", "resource_limits": {"max_file_size_bytes": 2048}}
        merged_config = ConfigurationManager.merge_configs(config, override)
        print(f"Merged configuration: skills_ref_mode={merged_config.skills_ref_mode}")
        print(f"Merged max_file_size: {merged_config.resource_limits.max_file_size_bytes}")
        
    finally:
        if os.path.exists(config_path):
            os.unlink(config_path)


def demonstrate_loop_orchestration():
    """Demonstrate loop orchestration capabilities."""
    print("\n=== Loop Orchestration Demonstration ===")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        skill_root = Path(temp_dir) / "skills"
        skill_root.mkdir()
        create_example_skill(skill_root)
        
        config = SkillsKitConfig(skill_roots=[str(skill_root)])
        skills_kit = SkillsKit(config)
        
        # Simple counting loop
        def counting_step(state):
            state["count"] = state.get("count", 0) + 1
            state["completed"] = state["count"] >= 5
            print(f"  Step {state['count']}: Processing...")
            return state
        
        print("Running controlled loop (5 steps):")
        result = skills_kit.loop.run({"count": 0}, counting_step)
        print(f"Loop completed: {result.termination_reason}")
        print(f"Steps executed: {result.steps_executed}")
        print(f"Execution time: {result.execution_time:.3f}s")
        print(f"Final state: {result.final_state}")


def main():
    """Run all demonstrations."""
    print("Agent Skills Kit - Complete Integration Example")
    print("=" * 50)
    
    try:
        demonstrate_basic_usage()
        demonstrate_tool_adapter()
        demonstrate_filesystem_adapter()
        demonstrate_configuration_management()
        demonstrate_loop_orchestration()
        
        print("\n" + "=" * 50)
        print("All demonstrations completed successfully!")
        print("\nThis example showed:")
        print("✓ Basic skill discovery, activation, and execution")
        print("✓ Tool-based adapter for framework integration")
        print("✓ Filesystem-based adapter for direct file access")
        print("✓ Configuration management and serialization")
        print("✓ Loop orchestration for controlled execution")
        print("\nThe Agent Skills Kit is ready for production use!")
        
    except Exception as e:
        print(f"\nError during demonstration: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())