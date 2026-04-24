import json
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from collections import Counter
from enum import Enum


class SynthesisStatus(Enum):
    SUCCESS = "success"
    FAILURE_NO_MATCH = "failure_no_match"
    FAILURE_LOCKED_RECIPE = "failure_locked_recipe"
    FAILURE_INSUFFICIENT_MATERIALS = "failure_insufficient_materials"


@dataclass
class SynthesisResult:
    status: SynthesisStatus
    recipe_id: Optional[str] = None
    output_item_id: Optional[str] = None
    output_count: int = 0
    reward_gold: int = 0
    used_materials: Dict[str, int] = field(default_factory=dict)
    message: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status.value,
            "recipe_id": self.recipe_id,
            "output_item_id": self.output_item_id,
            "output_count": self.output_count,
            "reward_gold": self.reward_gold,
            "used_materials": self.used_materials,
            "message": self.message
        }


@dataclass
class Recipe:
    recipe_id: str
    name: str
    output: str
    output_count: int
    inputs: List[Tuple[str, int]]
    is_hidden: bool
    reward_gold: int
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "recipe_id": self.recipe_id,
            "name": self.name,
            "output": self.output,
            "output_count": self.output_count,
            "inputs": [{"item_id": item_id, "count": count} for item_id, count in self.inputs],
            "is_hidden": self.is_hidden,
            "reward_gold": self.reward_gold
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Recipe':
        inputs = [(item["item_id"], item["count"]) for item in data.get("inputs", [])]
        return cls(
            recipe_id=data["id"],
            name=data["name"],
            output=data["output"],
            output_count=data.get("output_count", 1),
            inputs=inputs,
            is_hidden=data.get("is_hidden", False),
            reward_gold=data.get("reward_gold", 0)
        )
    
    def get_input_counts(self) -> Counter:
        return Counter({item_id: count for item_id, count in self.inputs})
    
    def matches_materials(self, materials: Counter) -> bool:
        recipe_counts = self.get_input_counts()
        for item_id, needed in recipe_counts.items():
            if materials.get(item_id, 0) < needed:
                return False
        return True
    
    def get_total_materials_needed(self) -> int:
        return sum(count for _, count in self.inputs)


class SynthesisEngine:
    def __init__(self, recipes_config_path: str, item_manager):
        self.recipes_config_path = recipes_config_path
        self.item_manager = item_manager
        self.recipes: Dict[str, Recipe] = {}
        self.unlock_conditions: Dict[str, Dict[str, Any]] = {}
        self._load_recipes()
    
    def _load_recipes(self) -> None:
        if not os.path.exists(self.recipes_config_path):
            raise FileNotFoundError(f"配方配置文件不存在: {self.recipes_config_path}")
        
        with open(self.recipes_config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        for recipe_data in data.get("recipes", []):
            recipe = Recipe.from_dict(recipe_data)
            self.recipes[recipe.recipe_id] = recipe
        
        self.unlock_conditions = data.get("unlock_conditions", {})
    
    def get_recipe(self, recipe_id: str) -> Optional[Recipe]:
        return self.recipes.get(recipe_id)
    
    def get_all_recipes(self) -> List[Recipe]:
        return list(self.recipes.values())
    
    def get_visible_recipes(self) -> List[Recipe]:
        return [r for r in self.recipes.values() if not r.is_hidden]
    
    def get_hidden_recipes(self) -> List[Recipe]:
        return [r for r in self.recipes.values() if r.is_hidden]
    
    def get_unlock_condition(self, recipe_id: str) -> Optional[Dict[str, Any]]:
        return self.unlock_conditions.get(recipe_id)
    
    def count_available_materials(self, grid: List[List[Optional[str]]],
                                   selected_slots: List[Tuple[int, int]]) -> Counter:
        materials = Counter()
        for row, col in selected_slots:
            if 0 <= row < len(grid) and 0 <= col < len(grid[row]):
                item_id = grid[row][col]
                if item_id:
                    materials[item_id] += 1
        return materials
    
    def find_matching_recipes(self, materials: Counter, 
                               unlocked_recipes: List[str]) -> List[Recipe]:
        matching = []
        unlocked_set = set(unlocked_recipes)
        
        for recipe in self.recipes.values():
            if recipe.matches_materials(materials):
                if not recipe.is_hidden or recipe.recipe_id in unlocked_set:
                    matching.append(recipe)
        
        return matching
    
    def check_can_synthesize(self, recipe: Recipe, grid: List[List[Optional[str]]],
                              unlocked_recipes: List[str]) -> Tuple[bool, str]:
        if recipe.is_hidden and recipe.recipe_id not in unlocked_recipes:
            return False, "该配方尚未解锁"
        
        recipe_counts = recipe.get_input_counts()
        grid_counts = Counter()
        
        for row in grid:
            for item_id in row:
                if item_id:
                    grid_counts[item_id] += 1
        
        for item_id, needed in recipe_counts.items():
            if grid_counts.get(item_id, 0) < needed:
                return False, f"材料不足: 需要 {needed} 个 {item_id}"
        
        return True, "可以合成"
    
    def attempt_synthesis(self, grid: List[List[Optional[str]]],
                          selected_slots: List[Tuple[int, int]],
                          unlocked_recipes: List[str]) -> SynthesisResult:
        if not selected_slots:
            return SynthesisResult(
                status=SynthesisStatus.FAILURE_NO_MATCH,
                message="没有选择任何材料"
            )
        
        materials = self.count_available_materials(grid, selected_slots)
        
        if not materials:
            return SynthesisResult(
                status=SynthesisStatus.FAILURE_NO_MATCH,
                message="所选格子中没有有效物品"
            )
        
        matching_recipes = self.find_matching_recipes(materials, unlocked_recipes)
        
        if not matching_recipes:
            return SynthesisResult(
                status=SynthesisStatus.FAILURE_NO_MATCH,
                message="没有匹配的合成配方"
            )
        
        recipe = matching_recipes[0]
        
        if recipe.is_hidden and recipe.recipe_id not in unlocked_recipes:
            return SynthesisResult(
                status=SynthesisStatus.FAILURE_LOCKED_RECIPE,
                recipe_id=recipe.recipe_id,
                message=f"配方 {recipe.name} 尚未解锁"
            )
        
        used_materials = dict(materials)
        
        return SynthesisResult(
            status=SynthesisStatus.SUCCESS,
            recipe_id=recipe.recipe_id,
            output_item_id=recipe.output,
            output_count=recipe.output_count,
            reward_gold=recipe.reward_gold,
            used_materials=used_materials,
            message=f"合成成功: {recipe.name}"
        )
    
    def consume_materials_from_grid(self, grid: List[List[Optional[str]]],
                                     selected_slots: List[Tuple[int, int]]) -> List[List[Optional[str]]]:
        new_grid = [row.copy() for row in grid]
        for row, col in selected_slots:
            if 0 <= row < len(new_grid) and 0 <= col < len(new_grid[row]):
                new_grid[row][col] = None
        return new_grid
    
    def find_empty_slot(self, grid: List[List[Optional[str]]]) -> Optional[Tuple[int, int]]:
        for row_idx, row in enumerate(grid):
            for col_idx, item in enumerate(row):
                if item is None:
                    return (row_idx, col_idx)
        return None
    
    def place_item_in_grid(self, grid: List[List[Optional[str]]],
                            item_id: str, position: Tuple[int, int] = None) -> Tuple[bool, List[List[Optional[str]]]]:
        if position:
            row, col = position
            if 0 <= row < len(grid) and 0 <= col < len(grid[row]) and grid[row][col] is None:
                new_grid = [r.copy() for r in grid]
                new_grid[row][col] = item_id
                return True, new_grid
        else:
            empty_slot = self.find_empty_slot(grid)
            if empty_slot:
                row, col = empty_slot
                new_grid = [r.copy() for r in grid]
                new_grid[row][col] = item_id
                return True, new_grid
        
        return False, grid
    
    def get_total_recipes_count(self) -> int:
        return len(self.recipes)
    
    def get_hidden_recipes_count(self) -> int:
        return len(self.get_hidden_recipes())
    
    def get_visible_recipes_count(self) -> int:
        return len(self.get_visible_recipes())
