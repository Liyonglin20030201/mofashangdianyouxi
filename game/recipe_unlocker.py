from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set
from enum import Enum
from .synthesis_engine import SynthesisEngine, Recipe
from .data_storage import DataStorage, GameEventType


class UnlockConditionType(Enum):
    UNLOCK_AFTER_RECIPES = "unlock_after_recipes"
    UNLOCK_AFTER_SYNTHESIS = "unlock_after_synthesis"
    UNLOCK_AFTER_GOLD = "unlock_after_gold"


@dataclass
class UnlockCheckResult:
    recipe_id: str
    should_unlock: bool
    reason: str = ""
    progress: Dict[str, Any] = field(default_factory=dict)


class RecipeUnlocker:
    def __init__(self, synthesis_engine: SynthesisEngine, data_storage: DataStorage):
        self.synthesis_engine = synthesis_engine
        self.data_storage = data_storage
    
    def _get_unlock_condition(self, recipe_id: str) -> Optional[Dict[str, Any]]:
        return self.synthesis_engine.get_unlock_condition(recipe_id)
    
    def check_recipe_unlock(self, recipe_id: str) -> UnlockCheckResult:
        user_data = self.data_storage.get_user_data()
        if not user_data:
            return UnlockCheckResult(
                recipe_id=recipe_id,
                should_unlock=False,
                reason="用户数据未加载"
            )
        
        if recipe_id in user_data.unlocked_recipes:
            return UnlockCheckResult(
                recipe_id=recipe_id,
                should_unlock=False,
                reason="配方已解锁"
            )
        
        condition = self._get_unlock_condition(recipe_id)
        if not condition:
            return UnlockCheckResult(
                recipe_id=recipe_id,
                should_unlock=True,
                reason="无解锁条件，直接解锁"
            )
        
        condition_type = condition.get("type")
        
        if condition_type == "unlock_after_recipes":
            return self._check_unlock_after_recipes(recipe_id, condition, user_data)
        
        elif condition_type == "unlock_after_synthesis":
            return self._check_unlock_after_synthesis(recipe_id, condition, user_data)
        
        elif condition_type == "unlock_after_gold":
            return self._check_unlock_after_gold(recipe_id, condition, user_data)
        
        return UnlockCheckResult(
            recipe_id=recipe_id,
            should_unlock=False,
            reason=f"未知的解锁条件类型: {condition_type}"
        )
    
    def _check_unlock_after_recipes(self, recipe_id: str, 
                                     condition: Dict[str, Any],
                                     user_data) -> UnlockCheckResult:
        required_recipes = condition.get("required_recipes", [])
        required_count = condition.get("synthesis_count", 1)
        
        unlocked_count = 0
        max_progress = 0
        current_progress = 0
        
        for req_recipe in required_recipes:
            if req_recipe in user_data.unlocked_recipes:
                unlocked_count += 1
                synthesis_count = user_data.recipe_synthesis_counts.get(req_recipe, 0)
                if synthesis_count >= required_count:
                    max_progress += 1
                current_progress = max(current_progress, synthesis_count)
        
        if unlocked_count < len(required_recipes):
            return UnlockCheckResult(
                recipe_id=recipe_id,
                should_unlock=False,
                reason=f"需要先解锁配方: {required_recipes}",
                progress={
                    "unlocked": unlocked_count,
                    "required": len(required_recipes),
                    "current_synthesis": current_progress,
                    "required_synthesis": required_count
                }
            )
        
        all_meet_count = True
        for req_recipe in required_recipes:
            synthesis_count = user_data.recipe_synthesis_counts.get(req_recipe, 0)
            if synthesis_count < required_count:
                all_meet_count = False
                break
        
        if all_meet_count:
            return UnlockCheckResult(
                recipe_id=recipe_id,
                should_unlock=True,
                reason="所有前置配方已完成足够次数合成"
            )
        else:
            return UnlockCheckResult(
                recipe_id=recipe_id,
                should_unlock=False,
                reason=f"前置配方需要合成 {required_count} 次",
                progress={
                    "current_synthesis": current_progress,
                    "required_synthesis": required_count
                }
            )
    
    def _check_unlock_after_synthesis(self, recipe_id: str,
                                       condition: Dict[str, Any],
                                       user_data) -> UnlockCheckResult:
        required_count = condition.get("total_synthesis_count", 0)
        current_count = user_data.total_synthesis_count
        
        if current_count >= required_count:
            return UnlockCheckResult(
                recipe_id=recipe_id,
                should_unlock=True,
                reason=f"总合成次数达到 {required_count} 次"
            )
        else:
            return UnlockCheckResult(
                recipe_id=recipe_id,
                should_unlock=False,
                reason=f"需要总合成次数达到 {required_count} 次",
                progress={
                    "current": current_count,
                    "required": required_count
                }
            )
    
    def _check_unlock_after_gold(self, recipe_id: str,
                                  condition: Dict[str, Any],
                                  user_data) -> UnlockCheckResult:
        required_gold = condition.get("gold_amount", 0)
        current_gold = user_data.gold
        
        if current_gold >= required_gold:
            return UnlockCheckResult(
                recipe_id=recipe_id,
                should_unlock=True,
                reason=f"金币达到 {required_gold}"
            )
        else:
            return UnlockCheckResult(
                recipe_id=recipe_id,
                should_unlock=False,
                reason=f"需要金币达到 {required_gold}",
                progress={
                    "current": current_gold,
                    "required": required_gold
                }
            )
    
    def check_all_hidden_recipes(self) -> List[UnlockCheckResult]:
        hidden_recipes = self.synthesis_engine.get_hidden_recipes()
        results = []
        
        for recipe in hidden_recipes:
            result = self.check_recipe_unlock(recipe.recipe_id)
            results.append(result)
        
        return results
    
    def try_unlock_eligible_recipes(self) -> List[str]:
        user_data = self.data_storage.get_user_data()
        if not user_data:
            return []
        
        newly_unlocked = []
        results = self.check_all_hidden_recipes()
        
        for result in results:
            if result.should_unlock:
                if self.data_storage.unlock_recipe(result.recipe_id):
                    newly_unlocked.append(result.recipe_id)
                    recipe = self.synthesis_engine.get_recipe(result.recipe_id)
                    if recipe:
                        self.data_storage.event_system.emit(
                            GameEventType.RECIPE_UNLOCKED,
                            {
                                "recipe_id": recipe.recipe_id,
                                "recipe_name": recipe.name,
                                "output_item": recipe.output
                            }
                        )
        
        return newly_unlocked
    
    def on_synthesis_complete(self, recipe_id: str) -> List[str]:
        self.data_storage.increment_synthesis_count(recipe_id)
        return self.try_unlock_eligible_recipes()
    
    def get_unlock_progress(self, recipe_id: str) -> Dict[str, Any]:
        result = self.check_recipe_unlock(recipe_id)
        return result.progress
    
    def get_all_unlock_progress(self) -> Dict[str, Dict[str, Any]]:
        user_data = self.data_storage.get_user_data()
        if not user_data:
            return {}
        
        progress_dict = {}
        hidden_recipes = self.synthesis_engine.get_hidden_recipes()
        
        for recipe in hidden_recipes:
            is_unlocked = recipe.recipe_id in user_data.unlocked_recipes
            result = self.check_recipe_unlock(recipe.recipe_id)
            progress_dict[recipe.recipe_id] = {
                "is_unlocked": is_unlocked,
                "progress": result.progress,
                "reason": result.reason
            }
        
        return progress_dict
    
    def get_catalog_completion(self) -> Dict[str, Any]:
        user_data = self.data_storage.get_user_data()
        if not user_data:
            return {
                "unlocked_count": 0,
                "total_count": 0,
                "percentage": 0.0
            }
        
        total_recipes = self.synthesis_engine.get_total_recipes_count()
        unlocked_count = len(user_data.unlocked_recipes)
        
        percentage = 0.0
        if total_recipes > 0:
            percentage = (unlocked_count / total_recipes) * 100
        
        return {
            "unlocked_count": unlocked_count,
            "total_count": total_recipes,
            "percentage": percentage,
            "visible_recipes": self.synthesis_engine.get_visible_recipes_count(),
            "hidden_recipes": self.synthesis_engine.get_hidden_recipes_count()
        }
