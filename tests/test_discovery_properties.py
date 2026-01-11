"""
Property-based tests for SkillDiscovery and SkillRegistry components.

These tests use Hypothesis to verify correctness properties across
many generated inputs, ensuring the discovery system behaves correctly
under all conditions.
"""

import os
import tempfile
import shutil
from typing import List, Dict, Any
import pytest
from hypothesis import given, strategies as st, assume, settings
from agent_skills_kit.discovery import SkillDiscovery, SkillRegistry
from agent_skills_kit.skills_ref import SkillsRefAdapter


# Strategies for generating test data
@st.composite
def skill_metadata(draw):
    """Generate valid skill metadata."""
    # Generate name that won't be converted to integer by YAML parser
    name = draw(st.text(min_size=2, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll'), 
        whitelist_characters='-_'
    )).filter(lambda x: not x.isdigit() and len(x.strip()) > 0 and x.lower() not in ['null', 'true', 'false', 'yes', 'no', 'on', 'off']))
    
    description = draw(st.text(min_size=1, max_size=200).filter(lambda x: len(x.strip()) > 0))
    license_options = st.one_of(
        st.none(),
        st.sampled_from(['MIT', 'Apache-2.0', 'GPL-3.0', 'BSD-3-Clause'])
    )
    license = draw(license_options)
    
    compatibility = draw(st.one_of(
        st.none(),
        st.lists(st.sampled_from(['python', 'node', 'bash', 'java']), min_size=1, max_size=3)
    ))
    
    allowed_tools = draw(st.one_of(
        st.none(),
        st.lists(st.sampled_from(['file_read', 'web_search', 'code_exec']), min_size=1, max_size=5)
    ))
    
    return {
        'name': name,
        'description': description,
        'license': license,
        'compatibility': compatibility,
        'allowed_tools': allowed_tools
    }


@st.composite
def skill_directory_structure(draw):
    """Generate a skill directory structure with metadata."""
    metadata = draw(skill_metadata())
    
    # Generate directory name (may be different from skill name)
    # Use a more constrained strategy to avoid issues with numeric-only names
    dir_name = draw(st.text(min_size=2, max_size=30, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll'), 
        whitelist_characters='-_'
    )).filter(lambda x: not x.isdigit() and len(x.strip()) > 0 and x.lower() not in ['null', 'true', 'false', 'yes', 'no', 'on', 'off']))  # Avoid purely numeric names and YAML reserved words
    
    # Decide if this directory should have SKILL.md
    has_skill_md = draw(st.booleans())
    
    # Decide if SKILL.md should have valid frontmatter
    has_valid_frontmatter = draw(st.booleans()) if has_skill_md else False
    
    return {
        'dir_name': dir_name,
        'metadata': metadata if has_valid_frontmatter else {},
        'has_skill_md': has_skill_md,
        'has_valid_frontmatter': has_valid_frontmatter
    }


@st.composite
def multi_root_skill_structure(draw):
    """Generate multiple skill roots with various skill directories."""
    num_roots = draw(st.integers(min_value=1, max_value=3))
    
    structure = {}
    used_dir_names = set()  # Track used directory names to avoid duplicates
    
    for i in range(num_roots):
        root_name = f"root_{i}"
        num_skills = draw(st.integers(min_value=0, max_value=5))
        
        skills = []
        for j in range(num_skills):
            skill = draw(skill_directory_structure())
            
            # Ensure unique directory names within the same root
            original_dir_name = skill['dir_name']
            counter = 0
            while f"{root_name}_{skill['dir_name']}" in used_dir_names:
                counter += 1
                skill['dir_name'] = f"{original_dir_name}_{counter}"
            
            used_dir_names.add(f"{root_name}_{skill['dir_name']}")
            skills.append(skill)
        
        structure[root_name] = skills
    
    return structure


def create_skill_md_content(metadata: Dict[str, Any], has_valid_frontmatter: bool) -> str:
    """Create SKILL.md content with or without valid frontmatter."""
    if not has_valid_frontmatter:
        return "# Invalid Skill\n\nThis skill has no frontmatter."
    
    # Build YAML frontmatter
    frontmatter_lines = ["---"]
    
    for key, value in metadata.items():
        if value is not None:
            if isinstance(value, list):
                # Format list as YAML
                frontmatter_lines.append(f"{key}:")
                for item in value:
                    # Quote string items to prevent type conversion
                    if isinstance(item, str):
                        frontmatter_lines.append(f'  - "{item}"')
                    else:
                        frontmatter_lines.append(f"  - {item}")
            else:
                # Quote string values to prevent type conversion
                if isinstance(value, str):
                    frontmatter_lines.append(f'{key}: "{value}"')
                else:
                    frontmatter_lines.append(f"{key}: {value}")
    
    frontmatter_lines.append("---")
    frontmatter_lines.append("")
    frontmatter_lines.append(f"# {metadata.get('name', 'Skill')}")
    frontmatter_lines.append("")
    frontmatter_lines.append("This is a generated skill for testing.")
    
    return "\n".join(frontmatter_lines)


def setup_test_structure(structure: Dict[str, List[Dict[str, Any]]]) -> tuple[List[str], List[str]]:
    """Set up the test directory structure and return (root_paths, expected_skill_paths)."""
    temp_dir = tempfile.mkdtemp()
    root_paths = []
    expected_skill_paths = []
    used_skill_names = set()  # Track used skill names to ensure uniqueness
    used_dir_paths = set()  # Track used directory paths to prevent duplicates
    
    try:
        for root_name, skills in structure.items():
            root_path = os.path.join(temp_dir, root_name)
            os.makedirs(root_path, exist_ok=True)
            root_paths.append(root_path)
            
            for skill in skills:
                original_dir_name = skill['dir_name']
                skill_dir_name = original_dir_name
                
                # Ensure unique directory name within this root
                counter = 1
                while os.path.join(root_path, skill_dir_name) in used_dir_paths:
                    skill_dir_name = f"{original_dir_name}_{counter}"
                    counter += 1
                
                skill_dir = os.path.join(root_path, skill_dir_name)
                used_dir_paths.add(skill_dir)
                os.makedirs(skill_dir, exist_ok=True)
                
                if skill['has_skill_md']:
                    # Determine what the skill name will be
                    if skill['has_valid_frontmatter'] and skill['metadata']:
                        # Will use metadata name
                        original_name = skill['metadata'].get('name', skill_dir_name)
                        unique_name = original_name
                        counter = 1
                        while unique_name in used_skill_names:
                            unique_name = f"{original_name}_{counter}"
                            counter += 1
                        used_skill_names.add(unique_name)
                        skill['metadata']['name'] = unique_name
                    else:
                        # Will use directory name as fallback
                        original_name = skill_dir_name
                        unique_name = original_name
                        counter = 1
                        while unique_name in used_skill_names:
                            unique_name = f"{original_name}_{counter}"
                            counter += 1
                        used_skill_names.add(unique_name)
                    
                    skill_md_path = os.path.join(skill_dir, 'SKILL.md')
                    content = create_skill_md_content(
                        skill['metadata'], 
                        skill['has_valid_frontmatter']
                    )
                    with open(skill_md_path, 'w', encoding='utf-8') as f:
                        f.write(content)
                    
                    # Only directories with SKILL.md should be discovered
                    expected_skill_paths.append(skill_dir)
        
        return root_paths, expected_skill_paths
        
    except Exception:
        # Clean up on error
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise


class TestSkillDiscoveryProperties:
    """Property-based tests for skill discovery system."""
    
    @given(structure=multi_root_skill_structure())
    @settings(max_examples=100, deadline=None)
    def test_skill_discovery_completeness(self, structure):
        """
        Feature: agent-skills-kit, Property 6: Skill Discovery Completeness
        For any configured skill roots, the SkillDiscovery should find all directories 
        containing SKILL.md files and the SkillRegistry should maintain accurate 
        metadata-only records for each.
        """
        # Skip empty structures to avoid trivial cases
        total_skills = sum(len(skills) for skills in structure.values())
        assume(total_skills > 0)
        
        root_paths, expected_skill_paths = setup_test_structure(structure)
        
        try:
            # Test SkillDiscovery completeness
            discovery = SkillDiscovery(root_paths)
            discovered_paths = discovery.scan()
            
            # Property: Discovery should find exactly the directories with SKILL.md
            assert set(discovered_paths) == set(expected_skill_paths), (
                f"Discovery completeness failed:\n"
                f"Expected: {sorted(expected_skill_paths)}\n"
                f"Discovered: {sorted(discovered_paths)}"
            )
            
            # Test SkillRegistry completeness
            adapter = SkillsRefAdapter()
            registry = SkillRegistry(adapter)
            registry.register_skills(discovered_paths)
            
            registered_skills = registry.list_skills()
            
            # Property: Registry should have exactly one record per discovered skill
            assert len(registered_skills) == len(expected_skill_paths), (
                f"Registry completeness failed:\n"
                f"Expected {len(expected_skill_paths)} skills, got {len(registered_skills)}"
            )
            
            # Property: All registered skills should have valid paths
            registered_paths = {skill.path for skill in registered_skills}
            assert registered_paths == set(expected_skill_paths), (
                f"Registry path completeness failed:\n"
                f"Expected paths: {sorted(expected_skill_paths)}\n"
                f"Registered paths: {sorted(registered_paths)}"
            )
            
            # Property: All registered skills should have metadata-only loading
            for skill in registered_skills:
                assert skill.body_content is None, (
                    f"Progressive disclosure violated: skill '{skill.name}' has body content loaded"
                )
                assert skill.is_activated is False, (
                    f"Progressive disclosure violated: skill '{skill.name}' is marked as activated"
                )
                
                # Property: Skills should have basic metadata
                assert skill.name is not None and skill.name != "", (
                    f"Skill metadata incomplete: missing or empty name"
                )
                # Description can be empty - that's a valid state for a skill
                assert skill.description is not None, (
                    f"Skill metadata incomplete: missing description field"
                )
                assert skill.path in expected_skill_paths, (
                    f"Skill path invalid: {skill.path} not in expected paths"
                )
            
        finally:
            # Clean up
            for root_path in root_paths:
                if os.path.exists(root_path):
                    shutil.rmtree(os.path.dirname(root_path), ignore_errors=True)
                    break
    
    @given(
        num_roots=st.integers(min_value=1, max_value=4),
        skills_per_root=st.integers(min_value=0, max_value=6)
    )
    @settings(max_examples=50, deadline=None)
    def test_discovery_handles_empty_and_nonexistent_roots(self, num_roots, skills_per_root):
        """
        Property test for discovery behavior with empty and nonexistent roots.
        """
        temp_dir = tempfile.mkdtemp()
        
        try:
            root_paths = []
            expected_skill_count = 0
            
            for i in range(num_roots):
                if i % 3 == 0:
                    # Nonexistent root
                    root_paths.append(os.path.join(temp_dir, f"nonexistent_{i}"))
                elif i % 3 == 1:
                    # Empty root
                    empty_root = os.path.join(temp_dir, f"empty_{i}")
                    os.makedirs(empty_root, exist_ok=True)
                    root_paths.append(empty_root)
                else:
                    # Root with skills
                    skill_root = os.path.join(temp_dir, f"skills_{i}")
                    os.makedirs(skill_root, exist_ok=True)
                    root_paths.append(skill_root)
                    
                    for j in range(skills_per_root):
                        skill_dir = os.path.join(skill_root, f"skill_{j}")
                        os.makedirs(skill_dir, exist_ok=True)
                        
                        with open(os.path.join(skill_dir, 'SKILL.md'), 'w') as f:
                            f.write(f"---\nname: skill_{i}_{j}\ndescription: Test skill\n---\n# Skill")
                        
                        expected_skill_count += 1
            
            # Test discovery
            discovery = SkillDiscovery(root_paths)
            discovered_paths = discovery.scan()
            
            # Property: Should find exactly the expected number of skills
            assert len(discovered_paths) == expected_skill_count, (
                f"Expected {expected_skill_count} skills, found {len(discovered_paths)}"
            )
            
            # Property: Should handle nonexistent roots gracefully (no errors)
            # This is verified by the test not raising exceptions
            
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)
    
    @given(
        skill_names=st.lists(
            st.text(min_size=2, max_size=20, alphabet=st.characters(
                whitelist_categories=('Lu', 'Ll'), 
                whitelist_characters='-_'
            )).filter(lambda x: not x.isdigit() and len(x.strip()) > 0 and x.lower() not in ['null', 'true', 'false', 'yes', 'no', 'on', 'off']), 
            min_size=1, 
            max_size=10,
            unique=True
        )
    )
    @settings(max_examples=50, deadline=None)
    def test_registry_skill_retrieval_completeness(self, skill_names):
        """
        Property test for registry skill retrieval completeness.
        """
        temp_dir = tempfile.mkdtemp()
        
        try:
            skill_paths = []
            
            # Create skills
            for skill_name in skill_names:
                skill_dir = os.path.join(temp_dir, skill_name)
                os.makedirs(skill_dir, exist_ok=True)
                
                with open(os.path.join(skill_dir, 'SKILL.md'), 'w') as f:
                    f.write(f"""---
name: {skill_name}
description: Test skill {skill_name}
---

# {skill_name}
""")
                skill_paths.append(skill_dir)
            
            # Register skills
            adapter = SkillsRefAdapter()
            registry = SkillRegistry(adapter)
            registry.register_skills(skill_paths)
            
            # Property: Should be able to retrieve every registered skill by name
            for skill_name in skill_names:
                retrieved_skill = registry.get_skill(skill_name)
                assert retrieved_skill is not None, (
                    f"Failed to retrieve skill '{skill_name}'"
                )
                assert retrieved_skill.name == skill_name, (
                    f"Retrieved skill name mismatch: expected '{skill_name}', got '{retrieved_skill.name}'"
                )
            
            # Property: Should return None for non-existent skills
            non_existent_skill = registry.get_skill("definitely-not-a-skill-name-12345")
            assert non_existent_skill is None, (
                "Registry should return None for non-existent skills"
            )
            
            # Property: list_skills() should return all registered skills
            all_skills = registry.list_skills()
            assert len(all_skills) == len(skill_names), (
                f"list_skills() returned {len(all_skills)} skills, expected {len(skill_names)}"
            )
            
            retrieved_names = {skill.name for skill in all_skills}
            expected_names = set(skill_names)
            assert retrieved_names == expected_names, (
                f"list_skills() name mismatch:\n"
                f"Expected: {sorted(expected_names)}\n"
                f"Retrieved: {sorted(retrieved_names)}"
            )
            
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

class TestProgressiveDisclosureProperties:
    """Property-based tests for progressive disclosure enforcement."""
    
    @given(
        skill_names=st.lists(
            st.text(min_size=2, max_size=20, alphabet=st.characters(
                whitelist_categories=('Lu', 'Ll'), 
                whitelist_characters='-_'
            )).filter(lambda x: not x.isdigit() and len(x.strip()) > 0 and x.lower() not in ['null', 'true', 'false', 'yes', 'no', 'on', 'off']), 
            min_size=1, 
            max_size=8,
            unique=True
        )
    )
    @settings(max_examples=100, deadline=None)
    def test_progressive_disclosure_enforcement(self, skill_names):
        """
        Feature: agent-skills-kit, Property 2: Progressive Disclosure Enforcement
        For any skill discovery and registration process, only metadata should be loaded 
        during startup, body content only upon activation, and resources only when 
        explicitly requested.
        """
        temp_dir = tempfile.mkdtemp()
        
        try:
            skill_paths = []
            skill_bodies = {}
            
            # Create skills with substantial body content
            for skill_name in skill_names:
                skill_dir = os.path.join(temp_dir, skill_name)
                os.makedirs(skill_dir, exist_ok=True)
                
                # Create substantial body content that should NOT be loaded during registration
                body_content = f"""# {skill_name}

This is the body content for {skill_name} that should not be loaded during registration.

## Instructions

1. Do something useful
2. Process the input
3. Return results

## Examples

Here are some examples of how to use this skill:

```python
# Example code that should not be loaded
def example_function():
    return "This should not be loaded during registration"
```

## Additional Information

This skill provides advanced functionality for processing data and generating results.
The implementation includes multiple algorithms and optimization techniques.

### Algorithm Details

The core algorithm works by:
1. Analyzing the input data
2. Applying transformation rules
3. Optimizing the output
4. Validating the results

### Performance Characteristics

- Time complexity: O(n log n)
- Space complexity: O(n)
- Memory usage: Minimal
- Throughput: High

This content is intentionally long to ensure that loading it would be noticeable
and that progressive disclosure is actually being enforced.
"""
                
                skill_md_content = f"""---
name: {skill_name}
description: Test skill {skill_name} for progressive disclosure
license: MIT
compatibility: ["python", "node"]
allowed_tools: ["file_read", "web_search"]
version: "1.0.0"
author: "Test Author"
tags: ["test", "progressive", "disclosure"]
---

{body_content}
"""
                
                with open(os.path.join(skill_dir, 'SKILL.md'), 'w') as f:
                    f.write(skill_md_content)
                
                skill_paths.append(skill_dir)
                skill_bodies[skill_name] = body_content.strip()
                
                # Create additional resource files that should not be loaded
                references_dir = os.path.join(skill_dir, 'references')
                os.makedirs(references_dir, exist_ok=True)
                
                with open(os.path.join(references_dir, 'api_docs.md'), 'w') as f:
                    f.write(f"# API Documentation for {skill_name}\n\nThis should not be loaded during registration.")
                
                assets_dir = os.path.join(skill_dir, 'assets')
                os.makedirs(assets_dir, exist_ok=True)
                
                with open(os.path.join(assets_dir, 'config.json'), 'w') as f:
                    f.write(f'{{"skill": "{skill_name}", "loaded": false}}')
            
            # Test discovery phase - should only scan for SKILL.md files
            discovery = SkillDiscovery([temp_dir])
            discovered_paths = discovery.scan()
            
            # Property: Discovery should find all skill directories
            assert len(discovered_paths) == len(skill_names), (
                f"Discovery should find {len(skill_names)} skills, found {len(discovered_paths)}"
            )
            
            # Test registration phase - should only load metadata
            adapter = SkillsRefAdapter()
            registry = SkillRegistry(adapter)
            
            # Register skills and verify progressive disclosure
            registry.register_skills(discovered_paths)
            registered_skills = registry.list_skills()
            
            # Property: All skills should be registered
            assert len(registered_skills) == len(skill_names), (
                f"Registry should have {len(skill_names)} skills, has {len(registered_skills)}"
            )
            
            for skill in registered_skills:
                # Property: Only metadata should be loaded, not body content
                assert skill.body_content is None, (
                    f"Progressive disclosure violated: skill '{skill.name}' has body content loaded during registration"
                )
                
                # Property: Skills should not be marked as activated
                assert skill.is_activated is False, (
                    f"Progressive disclosure violated: skill '{skill.name}' is marked as activated during registration"
                )
                
                # Property: Metadata should be loaded correctly
                assert skill.name in skill_names, (
                    f"Skill name '{skill.name}' not in expected names {skill_names}"
                )
                assert skill.description is not None and skill.description != "", (
                    f"Skill '{skill.name}' missing description metadata"
                )
                assert skill.license == "MIT", (
                    f"Skill '{skill.name}' metadata not loaded correctly: expected license 'MIT', got '{skill.license}'"
                )
                assert skill.compatibility == ["python", "node"], (
                    f"Skill '{skill.name}' metadata not loaded correctly: compatibility mismatch"
                )
                assert skill.allowed_tools == ["file_read", "web_search"], (
                    f"Skill '{skill.name}' metadata not loaded correctly: allowed_tools mismatch"
                )
                
                # Property: Path should be set correctly
                assert skill.path in discovered_paths, (
                    f"Skill '{skill.name}' path '{skill.path}' not in discovered paths"
                )
                
                # Property: Additional metadata should be loaded
                assert skill.metadata is not None, (
                    f"Skill '{skill.name}' should have metadata dict"
                )
                assert skill.metadata.get('version') == "1.0.0", (
                    f"Skill '{skill.name}' metadata incomplete: version not loaded"
                )
                assert skill.metadata.get('author') == "Test Author", (
                    f"Skill '{skill.name}' metadata incomplete: author not loaded"
                )
                assert skill.metadata.get('tags') == ["test", "progressive", "disclosure"], (
                    f"Skill '{skill.name}' metadata incomplete: tags not loaded"
                )
            
            # Property: Verify that body content is actually available in files
            # (This ensures our test is valid - the content exists but wasn't loaded)
            for skill_name in skill_names:
                skill_dir = os.path.join(temp_dir, skill_name)
                skill_md_path = os.path.join(skill_dir, 'SKILL.md')
                
                with open(skill_md_path, 'r') as f:
                    full_content = f.read()
                
                # Verify the body content exists in the file
                expected_body = skill_bodies[skill_name]
                assert expected_body in full_content, (
                    f"Test setup error: body content for '{skill_name}' not found in SKILL.md"
                )
                
                # Verify the body content is substantial (not just metadata)
                assert len(expected_body) > 500, (
                    f"Test setup error: body content for '{skill_name}' too short ({len(expected_body)} chars)"
                )
            
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)
    
    @given(
        num_skills=st.integers(min_value=1, max_value=5),
        metadata_complexity=st.integers(min_value=1, max_value=3)
    )
    @settings(max_examples=50, deadline=None)
    def test_metadata_loading_completeness(self, num_skills, metadata_complexity):
        """
        Property test for metadata loading completeness during registration.
        """
        temp_dir = tempfile.mkdtemp()
        
        try:
            skill_paths = []
            expected_metadata = {}
            
            for i in range(num_skills):
                skill_name = f"skill_{i}"
                skill_dir = os.path.join(temp_dir, skill_name)
                os.makedirs(skill_dir, exist_ok=True)
                
                # Generate metadata based on complexity level
                metadata = {
                    'name': skill_name,
                    'description': f'Test skill {i} for metadata loading'
                }
                
                if metadata_complexity >= 2:
                    metadata.update({
                        'license': 'Apache-2.0',
                        'compatibility': ['python', 'bash'],
                        'version': f'1.{i}.0'
                    })
                
                if metadata_complexity >= 3:
                    metadata.update({
                        'author': f'Author {i}',
                        'allowed_tools': ['file_read', 'code_exec'],
                        'tags': [f'tag{i}', 'test'],
                        'category': 'testing'
                    })
                
                expected_metadata[skill_name] = metadata
                
                # Create SKILL.md with frontmatter and body
                frontmatter_lines = ['---']
                for key, value in metadata.items():
                    if isinstance(value, list):
                        frontmatter_lines.append(f'{key}:')
                        for item in value:
                            frontmatter_lines.append(f'  - {item}')
                    else:
                        frontmatter_lines.append(f'{key}: {value}')
                frontmatter_lines.extend(['---', '', f'# {skill_name}', '', 'Body content that should not be loaded.'])
                
                with open(os.path.join(skill_dir, 'SKILL.md'), 'w') as f:
                    f.write('\n'.join(frontmatter_lines))
                
                skill_paths.append(skill_dir)
            
            # Register skills
            adapter = SkillsRefAdapter()
            registry = SkillRegistry(adapter)
            registry.register_skills(skill_paths)
            
            registered_skills = registry.list_skills()
            
            # Property: All metadata should be loaded correctly
            for skill in registered_skills:
                expected = expected_metadata[skill.name]
                
                assert skill.name == expected['name'], (
                    f"Name mismatch for {skill.name}"
                )
                assert skill.description == expected['description'], (
                    f"Description mismatch for {skill.name}"
                )
                
                if 'license' in expected:
                    assert skill.license == expected['license'], (
                        f"License mismatch for {skill.name}: expected {expected['license']}, got {skill.license}"
                    )
                
                if 'compatibility' in expected:
                    assert skill.compatibility == expected['compatibility'], (
                        f"Compatibility mismatch for {skill.name}"
                    )
                
                if 'allowed_tools' in expected:
                    assert skill.allowed_tools == expected['allowed_tools'], (
                        f"Allowed tools mismatch for {skill.name}"
                    )
                
                # Property: Body content should not be loaded
                assert skill.body_content is None, (
                    f"Body content loaded for {skill.name} during registration"
                )
                assert skill.is_activated is False, (
                    f"Skill {skill.name} marked as activated during registration"
                )
            
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)