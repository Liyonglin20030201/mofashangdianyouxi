from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
from collections import Counter
from enum import Enum
import json
import os

from .item_manager import ItemManager, Item
from .synthesis_engine import SynthesisEngine, SynthesisResult, SynthesisStatus
from .recipe_unlocker import RecipeUnlocker
from .stamina_system import StaminaSystem
from .data_storage import DataStorage, GameEventType, UserData
from .shop_system import ShopSystem


class DragSource(Enum):
    GRID = "grid"
    SHOP = "shop"


@dataclass
class DragInfo:
    source: DragSource
    item_id: Optional[str]
    grid_position: Optional[Tuple[int, int]] = None
    shop_index: Optional[int] = None


class GameBoard:
    def __init__(self, item_manager: ItemManager,
                 synthesis_engine: SynthesisEngine,
                 recipe_unlocker: RecipeUnlocker,
                 stamina_system: StaminaSystem,
                 data_storage: DataStorage,
                 shop_system: ShopSystem,
                 grid_rows: int = 4,
                 grid_columns: int = 6,
                 synthesis_slots: int = 5):
        self.item_manager = item_manager
        self.synthesis_engine = synthesis_engine
        self.recipe_unlocker = recipe_unlocker
        self.stamina_system = stamina_system
        self.data_storage = data_storage
        self.shop_system = shop_system
        
        self.grid_rows = grid_rows
        self.grid_columns = grid_columns
        self.synthesis_slots = synthesis_slots
        
        self.grid: List[List[Optional[str]]] = []
        self.synthesis_slots_data: List[Optional[str]] = [None] * synthesis_slots
        
        self._initialize_empty_grid()
    
    def _initialize_empty_grid(self) -> None:
        self.grid = [[None for _ in range(self.grid_columns)] 
                     for _ in range(self.grid_rows)]
    
    def load_grid_from_data(self, grid_data: List[List[Optional[str]]]) -> None:
        if not grid_data:
            return
        
        for row_idx, row in enumerate(grid_data):
            if row_idx < self.grid_rows:
                for col_idx, item_id in enumerate(row):
                    if col_idx < self.grid_columns:
                        self.grid[row_idx][col_idx] = item_id
    
    def get_grid(self) -> List[List[Optional[str]]]:
        return [row.copy() for row in self.grid]
    
    def get_item_at(self, row: int, col: int) -> Optional[str]:
        if 0 <= row < self.grid_rows and 0 <= col < self.grid_columns:
            return self.grid[row][col]
        return None
    
    def set_item_at(self, row: int, col: int, item_id: Optional[str]) -> bool:
        if 0 <= row < self.grid_rows and 0 <= col < self.grid_columns:
            self.grid[row][col] = item_id
            self.data_storage.update_grid(self.grid)
            return True
        return False
    
    def move_item(self, from_row: int, from_col: int, 
                  to_row: int, to_col: int) -> bool:
        from_item = self.get_item_at(from_row, from_col)
        if from_item is None:
            return False
        
        to_item = self.get_item_at(to_row, to_col)
        
        if to_item is None:
            self.set_item_at(to_row, to_col, from_item)
            self.set_item_at(from_row, from_col, None)
            return True
        else:
            self.set_item_at(from_row, from_col, to_item)
            self.set_item_at(to_row, to_col, from_item)
            return True
    
    def find_empty_slot(self) -> Optional[Tuple[int, int]]:
        for row_idx, row in enumerate(self.grid):
            for col_idx, item in enumerate(row):
                if item is None:
                    return (row_idx, col_idx)
        return None
    
    def has_empty_slot(self) -> bool:
        return self.find_empty_slot() is not None
    
    def add_item_to_grid(self, item_id: str) -> Tuple[bool, Optional[Tuple[int, int]]]:
        empty_slot = self.find_empty_slot()
        if empty_slot:
            row, col = empty_slot
            self.set_item_at(row, col, item_id)
            return True, empty_slot
        return False, None
    
    def remove_item_from_grid(self, row: int, col: int) -> Optional[str]:
        item = self.get_item_at(row, col)
        if item:
            self.set_item_at(row, col, None)
        return item
    
    def get_synthesis_slot(self, slot_index: int) -> Optional[str]:
        if 0 <= slot_index < self.synthesis_slots:
            return self.synthesis_slots_data[slot_index]
        return None
    
    def set_synthesis_slot(self, slot_index: int, item_id: Optional[str]) -> bool:
        if 0 <= slot_index < self.synthesis_slots:
            self.synthesis_slots_data[slot_index] = item_id
            return True
        return False
    
    def clear_synthesis_slots(self) -> None:
        self.synthesis_slots_data = [None] * self.synthesis_slots
    
    def get_filled_synthesis_slots(self) -> List[Tuple[int, str]]:
        filled = []
        for idx, item_id in enumerate(self.synthesis_slots_data):
            if item_id:
                filled.append((idx, item_id))
        return filled
    
    def get_synthesis_materials(self) -> Counter:
        materials = Counter()
        for item_id in self.synthesis_slots_data:
            if item_id:
                materials[item_id] += 1
        return materials
    
    def add_to_synthesis_slot(self, grid_row: int, grid_col: int, 
                               synthesis_slot: int) -> bool:
        item_id = self.get_item_at(grid_row, grid_col)
        if item_id is None:
            return False
        
        if self.get_synthesis_slot(synthesis_slot) is not None:
            return False
        
        self.set_synthesis_slot(synthesis_slot, item_id)
        self.set_item_at(grid_row, grid_col, None)
        return True
    
    def remove_from_synthesis_slot(self, synthesis_slot: int) -> bool:
        item_id = self.get_synthesis_slot(synthesis_slot)
        if item_id is None:
            return False
        
        success, position = self.add_item_to_grid(item_id)
        if success:
            self.set_synthesis_slot(synthesis_slot, None)
            return True
        return False
    
    def preview_synthesis(self) -> Tuple[Optional[SynthesisResult], str]:
        user_data = self.data_storage.get_user_data()
        if not user_data:
            return None, "用户数据未加载"
        
        if not self.stamina_system.can_synthesize():
            return None, f"体力不足，需要 {self.stamina_system.synthesis_cost} 点体力"
        
        materials = self.get_synthesis_materials()
        if not materials:
            return None, "合成槽为空"
        
        unlocked_recipes = user_data.unlocked_recipes
        matching_recipes = self.synthesis_engine.find_matching_recipes(
            materials, unlocked_recipes
        )
        
        if not matching_recipes:
            return None, "没有匹配的合成配方"
        
        recipe = matching_recipes[0]
        
        result = SynthesisResult(
            status=SynthesisStatus.SUCCESS,
            recipe_id=recipe.recipe_id,
            output_item_id=recipe.output,
            output_count=recipe.output_count,
            reward_gold=recipe.reward_gold,
            used_materials=dict(materials),
            message=f"预览: 将合成 {recipe.name}"
        )
        
        return result, "可以合成"
    
    def perform_synthesis(self) -> Tuple[bool, SynthesisResult]:
        preview_result, message = self.preview_synthesis()
        
        if preview_result is None:
            fail_result = SynthesisResult(
                status=SynthesisStatus.FAILURE_NO_MATCH,
                message=message
            )
            return False, fail_result
        
        output_item_id = preview_result.output_item_id
        
        if not self.has_empty_slot():
            fail_result = SynthesisResult(
                status=SynthesisStatus.FAILURE_INSUFFICIENT_MATERIALS,
                message="物品网格已满，无法放置合成结果"
            )
            return False, fail_result
        
        if not self.stamina_system.consume_stamina_for_synthesis():
            fail_result = SynthesisResult(
                status=SynthesisStatus.FAILURE_INSUFFICIENT_MATERIALS,
                message="体力消耗失败"
            )
            return False, fail_result
        
        for slot_idx, item_id in enumerate(self.synthesis_slots_data):
            if item_id:
                self.synthesis_slots_data[slot_idx] = None
        
        success, position = self.add_item_to_grid(output_item_id)
        
        if preview_result.reward_gold > 0:
            self.data_storage.add_gold(preview_result.reward_gold)
        
        newly_unlocked = self.recipe_unlocker.on_synthesis_complete(preview_result.recipe_id)
        
        self.data_storage.save_game()
        
        self.data_storage.event_system.emit(
            GameEventType.SYNTHESIS_SUCCESS,
            {
                "recipe_id": preview_result.recipe_id,
                "output_item": output_item_id,
                "reward_gold": preview_result.reward_gold,
                "newly_unlocked_recipes": newly_unlocked,
                "position": position
            }
        )
        
        return True, preview_result
    
    def get_recently_unlocked_recipes(self, max_count: int = 3) -> List[Dict[str, Any]]:
        user_data = self.data_storage.get_user_data()
        if not user_data:
            return []
        
        recent = user_data.recently_unlocked_recipes[-max_count:]
        result = []
        
        for recipe_id in recent:
            recipe = self.synthesis_engine.get_recipe(recipe_id)
            if recipe:
                item = self.item_manager.get_item(recipe.output)
                result.append({
                    "recipe_id": recipe.recipe_id,
                    "recipe_name": recipe.name,
                    "output_item_id": recipe.output,
                    "output_item_name": item.name if item else recipe.output,
                    "output_icon": item.icon if item else "?",
                    "inputs": recipe.inputs
                })
        
        return result
    
    def get_catalog_info(self) -> Dict[str, Any]:
        return self.recipe_unlocker.get_catalog_completion()
    
    def save_state(self) -> None:
        self.data_storage.update_grid(self.grid)
        self.data_storage.save_game()
