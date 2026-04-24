import json
import os
import random
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from .data_storage import DataStorage, GameEventType
from .item_manager import ItemManager, Item


@dataclass
class ShopItem:
    item_id: str
    buy_price: int
    stock: int
    max_stock: int
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "item_id": self.item_id,
            "buy_price": self.buy_price,
            "stock": self.stock,
            "max_stock": self.max_stock
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ShopItem':
        return cls(
            item_id=data["item_id"],
            buy_price=data["buy_price"],
            stock=data["stock"],
            max_stock=data.get("max_stock", data["stock"])
        )


class ShopSystem:
    def __init__(self, data_storage: DataStorage,
                 item_manager: ItemManager,
                 shop_config_path: str,
                 daily_refresh_count: int = 3,
                 shop_slots: int = 6):
        self.data_storage = data_storage
        self.item_manager = item_manager
        self.shop_config_path = shop_config_path
        self.daily_refresh_count = daily_refresh_count
        self.shop_slots = shop_slots
        
        self.base_shop_items: List[ShopItem] = []
        self.current_shop_items: List[ShopItem] = []
        
        self._load_shop_config()
    
    def _load_shop_config(self) -> None:
        if not os.path.exists(self.shop_config_path):
            raise FileNotFoundError(f"商店配置文件不存在: {self.shop_config_path}")
        
        with open(self.shop_config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        for item_data in data.get("base_shop_items", []):
            shop_item = ShopItem(
                item_id=item_data["item_id"],
                buy_price=item_data["buy_price"],
                stock=item_data["stock"],
                max_stock=item_data["stock"]
            )
            self.base_shop_items.append(shop_item)
        
        self.daily_refresh_count = data.get("daily_refresh_count", self.daily_refresh_count)
        self.shop_slots = data.get("shop_slots", self.shop_slots)
    
    def _get_last_refresh_time(self) -> Optional[datetime]:
        user_data = self.data_storage.get_user_data()
        if user_data and user_data.last_shop_refresh_time:
            try:
                return datetime.fromisoformat(user_data.last_shop_refresh_time)
            except ValueError:
                pass
        return None
    
    def is_refresh_needed(self) -> bool:
        last_refresh = self._get_last_refresh_time()
        if last_refresh is None:
            return True
        
        now = datetime.now()
        today = now.date()
        last_refresh_date = last_refresh.date()
        
        return last_refresh_date < today
    
    def refresh_shop(self, force: bool = False) -> List[ShopItem]:
        if not force and not self.is_refresh_needed():
            return self.current_shop_items
        
        available_items = self.base_shop_items.copy()
        selected_items: List[ShopItem] = []
        
        if len(available_items) <= self.shop_slots:
            selected_items = [ShopItem(
                item_id=item.item_id,
                buy_price=item.buy_price,
                stock=item.max_stock,
                max_stock=item.max_stock
            ) for item in available_items]
        else:
            selected = random.sample(available_items, self.shop_slots)
            selected_items = [ShopItem(
                item_id=item.item_id,
                buy_price=item.buy_price,
                stock=item.max_stock,
                max_stock=item.max_stock
            ) for item in selected]
        
        self.current_shop_items = selected_items
        self._save_shop_state()
        
        self.data_storage.update_shop_refresh_time()
        self.data_storage.update_current_shop_items([item.to_dict() for item in selected_items])
        
        return self.current_shop_items
    
    def _save_shop_state(self) -> None:
        pass
    
    def load_saved_shop_items(self) -> List[ShopItem]:
        user_data = self.data_storage.get_user_data()
        if user_data and user_data.current_shop_items:
            self.current_shop_items = [
                ShopItem.from_dict(item_data) 
                for item_data in user_data.current_shop_items
            ]
            return self.current_shop_items
        return []
    
    def get_shop_items(self) -> List[ShopItem]:
        if self.is_refresh_needed():
            return self.refresh_shop()
        
        if not self.current_shop_items:
            self.load_saved_shop_items()
        
        if not self.current_shop_items:
            return self.refresh_shop()
        
        return self.current_shop_items
    
    def get_item_info(self, item_id: str) -> Optional[Item]:
        return self.item_manager.get_item(item_id)
    
    def can_buy(self, item_id: str, quantity: int = 1) -> tuple[bool, str]:
        user_data = self.data_storage.get_user_data()
        if not user_data:
            return False, "用户数据未加载"
        
        shop_item = self._find_shop_item(item_id)
        if not shop_item:
            return False, "商店中没有该物品"
        
        if shop_item.stock < quantity:
            return False, f"库存不足，剩余 {shop_item.stock} 个"
        
        total_cost = shop_item.buy_price * quantity
        if user_data.gold < total_cost:
            return False, f"金币不足，需要 {total_cost} 金币"
        
        return True, "可以购买"
    
    def _find_shop_item(self, item_id: str) -> Optional[ShopItem]:
        for item in self.current_shop_items:
            if item.item_id == item_id:
                return item
        return None
    
    def buy_item(self, item_id: str, quantity: int = 1) -> tuple[bool, str, int]:
        can_buy, reason = self.can_buy(item_id, quantity)
        if not can_buy:
            return False, reason, 0
        
        shop_item = self._find_shop_item(item_id)
        if not shop_item:
            return False, "物品不存在", 0
        
        total_cost = shop_item.buy_price * quantity
        
        if not self.data_storage.spend_gold(total_cost):
            return False, "金币扣除失败", 0
        
        shop_item.stock -= quantity
        
        self.data_storage.update_current_shop_items([item.to_dict() for item in self.current_shop_items])
        
        item_info = self.get_item_info(item_id)
        self.data_storage.event_system.emit(
            GameEventType.ITEM_BOUGHT,
            {
                "item_id": item_id,
                "item_name": item_info.name if item_info else item_id,
                "quantity": quantity,
                "total_cost": total_cost
            }
        )
        
        return True, f"成功购买 {quantity} 个 {item_info.name if item_info else item_id}", total_cost
    
    def sell_item(self, item_id: str, quantity: int = 1) -> tuple[bool, str, int]:
        user_data = self.data_storage.get_user_data()
        if not user_data:
            return False, "用户数据未加载", 0
        
        item_info = self.get_item_info(item_id)
        if not item_info:
            return False, "物品信息不存在", 0
        
        sell_price = item_info.sell_price
        total_earn = sell_price * quantity
        
        self.data_storage.add_gold(total_earn)
        
        self.data_storage.event_system.emit(
            GameEventType.ITEM_SOLD,
            {
                "item_id": item_id,
                "item_name": item_info.name,
                "quantity": quantity,
                "total_earn": total_earn
            }
        )
        
        return True, f"成功出售 {quantity} 个 {item_info.name}，获得 {total_earn} 金币", total_earn
    
    def get_next_refresh_time(self) -> Optional[datetime]:
        now = datetime.now()
        tomorrow = now + timedelta(days=1)
        next_refresh = datetime(
            year=tomorrow.year,
            month=tomorrow.month,
            day=tomorrow.day,
            hour=0,
            minute=0,
            second=0
        )
        return next_refresh
    
    def get_time_until_refresh(self) -> Optional[timedelta]:
        next_refresh = self.get_next_refresh_time()
        if next_refresh is None:
            return None
        
        now = datetime.now()
        if next_refresh <= now:
            return timedelta(seconds=0)
        
        return next_refresh - now
