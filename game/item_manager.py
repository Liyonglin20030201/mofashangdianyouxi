import json
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum


class ItemType(Enum):
    MATERIAL = "material"
    COMPOUND = "compound"
    POTION = "potion"
    SPECIAL = "special"


class ItemRarity(Enum):
    COMMON = "common"
    UNCOMMON = "uncommon"
    RARE = "rare"
    EPIC = "epic"
    LEGENDARY = "legendary"


@dataclass
class Item:
    item_id: str
    name: str
    item_type: ItemType
    rarity: ItemRarity
    synthesis_cost: int
    sell_price: int
    icon: str
    is_hidden: bool = False
    extra_data: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "item_id": self.item_id,
            "name": self.name,
            "item_type": self.item_type.value,
            "rarity": self.rarity.value,
            "synthesis_cost": self.synthesis_cost,
            "sell_price": self.sell_price,
            "icon": self.icon,
            "is_hidden": self.is_hidden,
            "extra_data": self.extra_data
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Item':
        return cls(
            item_id=data["id"],
            name=data["name"],
            item_type=ItemType(data["type"]),
            rarity=ItemRarity(data["rarity"]),
            synthesis_cost=data["synthesis_cost"],
            sell_price=data["sell_price"],
            icon=data["icon"],
            is_hidden=data.get("is_hidden", False),
            extra_data=data.get("extra_data", {})
        )


class ItemManager:
    def __init__(self, config_path: str):
        self.config_path = config_path
        self.items: Dict[str, Item] = {}
        self.rarity_order: List[str] = []
        self.rarity_colors: Dict[str, str] = {}
        self._load_items()

    def _load_items(self) -> None:
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(f"物品配置文件不存在: {self.config_path}")
        
        with open(self.config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self.rarity_order = data.get("rarity_order", [])
        self.rarity_colors = data.get("rarity_colors", {})
        
        for item_data in data.get("items", []):
            item = Item.from_dict(item_data)
            self.items[item.item_id] = item

    def get_item(self, item_id: str) -> Optional[Item]:
        return self.items.get(item_id)

    def get_all_items(self) -> List[Item]:
        return list(self.items.values())

    def get_items_by_type(self, item_type: ItemType) -> List[Item]:
        return [item for item in self.items.values() if item.item_type == item_type]

    def get_items_by_rarity(self, rarity: ItemRarity) -> List[Item]:
        return [item for item in self.items.values() if item.rarity == rarity]

    def get_rarity_color(self, rarity: ItemRarity) -> str:
        return self.rarity_colors.get(rarity.value, "#FFFFFF")

    def get_rarity_order(self) -> List[str]:
        return self.rarity_order.copy()

    def get_base_materials(self) -> List[Item]:
        return [item for item in self.items.values() if item.item_type == ItemType.MATERIAL]

    def get_compound_items(self) -> List[Item]:
        return [item for item in self.items.values() 
                if item.item_type in (ItemType.COMPOUND, ItemType.POTION, ItemType.SPECIAL)]
