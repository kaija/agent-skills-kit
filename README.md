# Agent Skills Kit

Python library for Agent Skills compatibility support in ADK, LangChain and other Python agent runtimes.

## Overview

Agent Skills Kit provides Agent Skills compatibility for Python agent runtimes by reusing skills-ref core functionality and adding runtime-specific capabilities including:

- **Skill Discovery**: Automatic discovery and registration of skills from configured directories
- **Progressive Disclosure**: Metadata-only loading at startup, on-demand content loading
- **Script Execution**: Secure execution of Node.js, Python, and Bash scripts with limits
- **Loop Control**: Multi-step execution control with guards against infinite loops
- **Framework Integration**: Tool-based and filesystem-based adapters for different agent frameworks

## Installation

```bash
pip install agent-skills-kit
```

For development:

```bash
pip install agent-skills-kit[dev]
```

## Quick Start

```python
from agent_skills_kit import SkillsKit, SkillsKitConfig

# Configure skills kit
config = SkillsKitConfig(
    skill_roots=["/path/to/skills", "/another/skills/dir"]
)

# Initialize skills kit
skills_kit = SkillsKit(config)

# Discover available skills
skills = skills_kit.discover()
print(f"Found {len(skills)} skills")

# Activate a skill
instructions = skills_kit.activate("my-skill")
print(instructions)

# Read a resource
resource = skills_kit.read_resource("my-skill", "references/guide.md")
print(resource.content)

# Execute a script
result = skills_kit.run_script("my-skill", "scripts/deploy.sh", ["--env", "prod"])
print(f"Exit code: {result.exit_code}")
print(f"Output: {result.stdout}")
```

## Agent Integration

### Tool-Based Integration (Recommended)

```python
from agent_skills_kit import SkillsKit, ToolBasedAdapter

skills_kit = SkillsKit(config)
tool_adapter = ToolBasedAdapter(skills_kit)

# Get tools for your agent framework
tools = tool_adapter.get_tools()
agent.register_tools(tools)

# Agent can now use:
# - skills.list_metadata()
# - skills.activate(skill_name)
# - skills.read_resource(skill_name, path)
# - skills.run_script(skill_name, script, args)
```

### Filesystem-Based Integration

```python
from agent_skills_kit import SkillsKit, FilesystemBasedAdapter

skills_kit = SkillsKit(config)
fs_adapter = FilesystemBasedAdapter(skills_kit)

# Generate prompt with file locations
prompt_xml = fs_adapter.generate_prompt_with_locations(skill_dirs)

# Agent can read files directly using the provided paths
```

### Multi-Step Loop Control

```python
def agent_step(state):
    # Your agent logic here
    return updated_state

# Execute with automatic loop control
result = skills_kit.loop.run(
    initial_state=initial_state,
    step_function=agent_step
)

print(f"Completed in {result.steps_executed} steps")
print(f"Termination reason: {result.termination_reason}")
```

## Configuration

```python
from agent_skills_kit import (
    SkillsKitConfig, ResourceLimits, 
    ScriptRunnerConfig, LoopConfig
)

config = SkillsKitConfig(
    skill_roots=["/path/to/skills"],
    skills_ref_mode="library",  # or "cli"
    resource_limits=ResourceLimits(
        max_file_size_bytes=1024*1024,  # 1MB
        max_lines=10000,
        allowed_extensions=['.md', '.txt', '.json']
    ),
    script_config=ScriptRunnerConfig(
        timeout_seconds=30,
        max_output_bytes=1024*1024,
        allowed_interpreters=['node', 'python', 'bash'],
        sandbox_enabled=True
    ),
    loop_config=LoopConfig(
        max_steps=100,
        max_tool_calls=500,
        repetition_threshold=3,
        no_progress_threshold=5
    )
)
```

## Development

```bash
# Install development dependencies
pip install -e .[dev]

# Run tests
pytest

# Run property-based tests
pytest -m property

# Format code
black agent_skills_kit tests
isort agent_skills_kit tests

# Type checking
mypy agent_skills_kit

# Linting
flake8 agent_skills_kit tests
```

## License

MIT License - see LICENSE file for details.