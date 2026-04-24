import json
import os
import shutil
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from enum import Enum
import threading


class GameEventType(Enum):
    SYNTHESIS_SUCCESS = "synthesis_success"
    SYNTHESIS_FAILURE = "synthesis_failure"
    RECIPE_UNLOCKED = "recipe_unlocked"
    STAMINA_CHANGED = "stamina_changed"
    GOLD_CHANGED = "gold_changed"
    ITEM_BOUGHT = "item_bought"
    ITEM_SOLD = "item_sold"
    GRID_CHANGED = "grid_changed"
    SHOP_REFRESHED = "shop_refreshed"
    GAME_LOADED = "game_loaded"
    GAME_SAVED = "game_saved"


@dataclass
class GameEvent:
    event_type: GameEventType
    data: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)


class EventSystem:
    def __init__(self):
        self._listeners: Dict[GameEventType, List[Callable[[GameEvent], None]]] = {}
        self._lock = threading.Lock()
        self._tk_root = None

    def set_tk_root(self, root):
        self._tk_root = root

    def subscribe(self, event_type: GameEventType, callback: Callable[[GameEvent], None]) -> None:
        with self._lock:
            if event_type not in self._listeners:
                self._listeners[event_type] = []
            if callback not in self._listeners[event_type]:
                self._listeners[event_type].append(callback)

    def unsubscribe(self, event_type: GameEventType, callback: Callable[[GameEvent], None]) -> None:
        with self._lock:
            if event_type in self._listeners and callback in self._listeners[event_type]:
                self._listeners[event_type].remove(callback)

    def emit(self, event_type: GameEventType, data: Dict[str, Any] = None) -> None:
        event = GameEvent(
            event_type=event_type,
            data=data or {}
        )
        
        with self._lock:
            listeners = self._listeners.get(event_type, []).copy()
        
        for callback in listeners:
            try:
                if self._tk_root:
                    self._tk_root.after_idle(self._safe_callback, callback, event)
                else:
                    callback(event)
            except Exception as e:
                print(f"事件监听器调度错误: {e}")
    
    def _safe_callback(self, callback, event):
        try:
            callback(event)
        except Exception as e:
            print(f"事件监听器执行错误: {e}")

    def clear_all_listeners(self) -> None:
        with self._lock:
            self._listeners.clear()


@dataclass
class UserData:
    stamina: int = 100
    max_stamina: int = 100
    gold: int = 50
    unlocked_recipes: List[str] = field(default_factory=list)
    grid: List[List[Optional[str]]] = field(default_factory=list)
    total_synthesis_count: int = 0
    recipe_synthesis_counts: Dict[str, int] = field(default_factory=dict)
    last_stamina_recovery_time: str = ""
    last_shop_refresh_time: str = ""
    current_shop_items: List[Dict[str, Any]] = field(default_factory=list)
    recently_unlocked_recipes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'UserData':
        return cls(
            stamina=data.get("stamina", 100),
            max_stamina=data.get("max_stamina", 100),
            gold=data.get("gold", 50),
            unlocked_recipes=data.get("unlocked_recipes", []),
            grid=data.get("grid", []),
            total_synthesis_count=data.get("total_synthesis_count", 0),
            recipe_synthesis_counts=data.get("recipe_synthesis_counts", {}),
            last_stamina_recovery_time=data.get("last_stamina_recovery_time", ""),
            last_shop_refresh_time=data.get("last_shop_refresh_time", ""),
            current_shop_items=data.get("current_shop_items", []),
            recently_unlocked_recipes=data.get("recently_unlocked_recipes", [])
        )


class DataStorage:
    DEFAULT_SAVE_PATH = os.path.join("data", "save_data.json")
    BACKUP_PATH = os.path.join("data", "save_data_backup.json")

    def __init__(self, save_path: str = None, event_system: EventSystem = None):
        self.save_path = save_path or self.DEFAULT_SAVE_PATH
        self.event_system = event_system or EventSystem()
        self.user_data: Optional[UserData] = None
        self._lock = threading.Lock()
        self._ensure_data_directory()

    def _ensure_data_directory(self) -> None:
        save_dir = os.path.dirname(self.save_path)
        if save_dir and not os.path.exists(save_dir):
            os.makedirs(save_dir, exist_ok=True)

    def create_new_save(self, initial_grid: List[List[Optional[str]]], 
                         initial_stamina: int = 100,
                         initial_gold: int = 50,
                         default_recipes: List[str] = None) -> UserData:
        self.user_data = UserData(
            stamina=initial_stamina,
            max_stamina=initial_stamina,
            gold=initial_gold,
            unlocked_recipes=default_recipes or [],
            grid=initial_grid,
            total_synthesis_count=0,
            recipe_synthesis_counts={},
            last_stamina_recovery_time=datetime.now().isoformat(),
            last_shop_refresh_time="",
            current_shop_items=[],
            recently_unlocked_recipes=[]
        )
        return self.user_data

    def load_game(self) -> bool:
        if not os.path.exists(self.save_path):
            return False
        
        with self._lock:
            try:
                with open(self.save_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self.user_data = UserData.from_dict(data)
                self.event_system.emit(GameEventType.GAME_LOADED, {
                    "user_data": self.user_data.to_dict()
                })
                return True
            except (json.JSONDecodeError, KeyError) as e:
                print(f"存档加载错误: {e}")
                return False

    def save_game(self) -> bool:
        if self.user_data is None:
            return False
        
        with self._lock:
            try:
                if os.path.exists(self.save_path):
                    shutil.copy2(self.save_path, self.BACKUP_PATH)
                
                save_dir = os.path.dirname(self.save_path)
                if save_dir and not os.path.exists(save_dir):
                    os.makedirs(save_dir, exist_ok=True)
                
                with open(self.save_path, 'w', encoding='utf-8') as f:
                    json.dump(self.user_data.to_dict(), f, ensure_ascii=False, indent=2)
                
                self.event_system.emit(GameEventType.GAME_SAVED, {
                    "save_path": self.save_path
                })
                return True
            except Exception as e:
                print(f"存档保存错误: {e}")
                return False

    def get_user_data(self) -> Optional[UserData]:
        return self.user_data

    def set_user_data(self, user_data: UserData) -> None:
        self.user_data = user_data

    def update_grid(self, grid: List[List[Optional[str]]]) -> None:
        if self.user_data:
            self.user_data.grid = grid
            self.event_system.emit(GameEventType.GRID_CHANGED, {"grid": grid})

    def update_stamina(self, new_stamina: int) -> None:
        if self.user_data:
            old_stamina = self.user_data.stamina
            self.user_data.stamina = max(0, min(new_stamina, self.user_data.max_stamina))
            self.event_system.emit(GameEventType.STAMINA_CHANGED, {
                "old_stamina": old_stamina,
                "new_stamina": self.user_data.stamina,
                "max_stamina": self.user_data.max_stamina
            })

    def update_gold(self, new_gold: int) -> None:
        if self.user_data:
            old_gold = self.user_data.gold
            self.user_data.gold = max(0, new_gold)
            self.event_system.emit(GameEventType.GOLD_CHANGED, {
                "old_gold": old_gold,
                "new_gold": self.user_data.gold
            })

    def add_gold(self, amount: int) -> int:
        if self.user_data and amount > 0:
            new_gold = self.user_data.gold + amount
            self.update_gold(new_gold)
            return new_gold
        return self.user_data.gold if self.user_data else 0

    def spend_gold(self, amount: int) -> bool:
        if self.user_data and amount > 0 and self.user_data.gold >= amount:
            self.update_gold(self.user_data.gold - amount)
            return True
        return False

    def increment_synthesis_count(self, recipe_id: str = None) -> None:
        if self.user_data:
            self.user_data.total_synthesis_count += 1
            if recipe_id:
                self.user_data.recipe_synthesis_counts[recipe_id] = \
                    self.user_data.recipe_synthesis_counts.get(recipe_id, 0) + 1

    def unlock_recipe(self, recipe_id: str) -> bool:
        if self.user_data and recipe_id not in self.user_data.unlocked_recipes:
            self.user_data.unlocked_recipes.append(recipe_id)
            if recipe_id not in self.user_data.recently_unlocked_recipes:
                self.user_data.recently_unlocked_recipes.append(recipe_id)
                if len(self.user_data.recently_unlocked_recipes) > 3:
                    self.user_data.recently_unlocked_recipes.pop(0)
            self.event_system.emit(GameEventType.RECIPE_UNLOCKED, {
                "recipe_id": recipe_id
            })
            return True
        return False

    def is_recipe_unlocked(self, recipe_id: str) -> bool:
        if self.user_data:
            return recipe_id in self.user_data.unlocked_recipes
        return False

    def get_recipe_synthesis_count(self, recipe_id: str) -> int:
        if self.user_data:
            return self.user_data.recipe_synthesis_counts.get(recipe_id, 0)
        return 0

    def update_stamina_recovery_time(self, recovery_time: datetime = None) -> None:
        if self.user_data:
            self.user_data.last_stamina_recovery_time = (recovery_time or datetime.now()).isoformat()

    def update_shop_refresh_time(self, refresh_time: datetime = None) -> None:
        if self.user_data:
            self.user_data.last_shop_refresh_time = (refresh_time or datetime.now()).isoformat()

    def update_current_shop_items(self, shop_items: List[Dict[str, Any]]) -> None:
        if self.user_data:
            self.user_data.current_shop_items = shop_items
            self.event_system.emit(GameEventType.SHOP_REFRESHED, {
                "shop_items": shop_items
            })

    def get_catalog_completion_percentage(self, total_recipes: int) -> float:
        if self.user_data and total_recipes > 0:
            unlocked_count = len(self.user_data.unlocked_recipes)
            return (unlocked_count / total_recipes) * 100
        return 0.0

    def has_save_file(self) -> bool:
        return os.path.exists(self.save_path)
