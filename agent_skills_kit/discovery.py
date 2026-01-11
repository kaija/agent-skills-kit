"""
Skill discovery and registry components.

This module provides SkillDiscovery for scanning skill directories
and SkillRegistry for maintaining skill metadata records.
"""

import os
from typing import List, Optional, Dict
from .models import SkillRecord
from .skills_ref import SkillsRefAdapter


class SkillDiscovery:
    """
    Component for discovering skills in configured root directories.
    
    Scans skill roots and identifies directories containing SKILL.md files.
    """
    
    def __init__(self, roots: List[str]):
        """Initialize with skill root directories to scan."""
        self.roots = roots
    
    def scan(self) -> List[str]:
        """Scan and return all directories containing SKILL.md files."""
        skill_paths = []
        
        for root in self.roots:
            if not os.path.exists(root):
                continue
                
            for item in os.listdir(root):
                item_path = os.path.join(root, item)
                if os.path.isdir(item_path):
                    skill_md_path = os.path.join(item_path, "SKILL.md")
                    if os.path.exists(skill_md_path):
                        skill_paths.append(item_path)
        
        return skill_paths


class SkillRegistry:
    """
    Registry for maintaining skill metadata records.
    
    Maintains SkillRecord index with metadata-only loading for
    progressive disclosure.
    """
    
    def __init__(self, adapter: SkillsRefAdapter):
        """Initialize registry with skills-ref adapter."""
        self.adapter = adapter
        self._skills: Dict[str, SkillRecord] = {}
    
    def register_skills(self, skill_paths: List[str]) -> None:
        """Register skills, loading only metadata."""
        for skill_path in skill_paths:
            try:
                # Parse frontmatter to get metadata
                metadata = self.adapter.parse_frontmatter(skill_path)
                
                # Create skill record with metadata only
                skill_name = metadata.get("name", os.path.basename(skill_path))
                
                # Handle duplicate names by making them unique
                original_name = skill_name
                counter = 1
                while skill_name in self._skills:
                    # Check if it's the same skill (same path)
                    if self._skills[skill_name].path == skill_path:
                        # Same skill, skip registration
                        break
                    # Different skill with same name, make it unique
                    skill_name = f"{original_name}_{counter}"
                    counter += 1
                else:
                    # Create new skill record
                    skill_record = SkillRecord(
                        name=skill_name,
                        description=metadata.get("description", ""),
                        path=skill_path,
                        license=metadata.get("license"),
                        compatibility=metadata.get("compatibility"),
                        metadata=metadata,
                        allowed_tools=metadata.get("allowed_tools"),
                        is_activated=False,
                        body_content=None
                    )
                    
                    self._skills[skill_name] = skill_record
                
            except Exception as e:
                # Log error but continue with other skills
                print(f"Warning: Failed to register skill at {skill_path}: {e}")
    
    def get_skill(self, name: str) -> Optional[SkillRecord]:
        """Get skill record by name."""
        return self._skills.get(name)
    
    def list_skills(self) -> List[SkillRecord]:
        """List all registered skills."""
        return list(self._skills.values())