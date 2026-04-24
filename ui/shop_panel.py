import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, field


@dataclass
class ShopItemDisplay:
    item_id: str
    item_name: str
    buy_price: int
    stock: int
    max_stock: int
    icon: str
    rarity_color: str


class ShopPanelWidget:
    def __init__(self, parent: tk.Widget,
                 item_manager=None,
                 slots_count: int = 6,
                 on_buy_click: Callable = None,
                 on_refresh_click: Callable = None,
                 on_item_drag: Callable = None):
        self.parent = parent
        self.item_manager = item_manager
        self.slots_count = slots_count
        self.on_buy_click = on_buy_click
        self.on_refresh_click = on_refresh_click
        self.on_item_drag = on_item_drag
        
        self.shop_items: List[ShopItemDisplay] = []
        self.item_widgets: List[Dict] = []
        
        self._create_widgets()
    
    def _create_widgets(self):
        self.main_frame = tk.LabelFrame(
            self.parent,
            text="🏪 魔法商店",
            font=("Arial", 12, "bold"),
            padx=10,
            pady=10
        )
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        header_frame = tk.Frame(self.main_frame)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.refresh_button = tk.Button(
            header_frame,
            text="🔄 刷新商店",
            font=("Arial", 10, "bold"),
            bg="#FF9800",
            fg="white",
            padx=15,
            pady=5,
            command=self._on_refresh_click
        )
        self.refresh_button.pack(side=tk.RIGHT)
        
        self.next_refresh_label = tk.Label(
            header_frame,
            text="",
            font=("Arial", 9),
            fg="#888888"
        )
        self.next_refresh_label.pack(side=tk.RIGHT, padx=10)
        
        self.items_frame = tk.Frame(self.main_frame)
        self.items_frame.pack(fill=tk.BOTH, expand=True)
        
        self._create_item_slots()
    
    def _create_item_slots(self):
        for i in range(self.slots_count):
            self._create_empty_slot(i)
    
    def _create_empty_slot(self, index: int):
        frame = tk.Frame(
            self.items_frame,
            width=100,
            height=80,
            relief=tk.GROOVE,
            borderwidth=2,
            bg="#F5F5F5"
        )
        
        row = index // 3
        col = index % 3
        frame.grid(row=row, column=col, padx=5, pady=5, sticky="nsew")
        frame.grid_propagate(False)
        
        icon_label = tk.Label(
            frame,
            text="?",
            font=("Arial", 24),
            bg="#F5F5F5"
        )
        icon_label.pack(pady=(5, 0))
        
        name_label = tk.Label(
            frame,
            text="空",
            font=("Arial", 9),
            bg="#F5F5F5",
            fg="#AAAAAA"
        )
        name_label.pack()
        
        price_label = tk.Label(
            frame,
            text="",
            font=("Arial", 8),
            bg="#F5F5F5",
            fg="#888888"
        )
        price_label.pack()
        
        buy_button = tk.Button(
            frame,
            text="购买",
            font=("Arial", 8),
            state=tk.DISABLED
        )
        buy_button.pack(pady=(2, 0))
        
        widget_data = {
            "frame": frame,
            "icon_label": icon_label,
            "name_label": name_label,
            "price_label": price_label,
            "buy_button": buy_button,
            "index": index,
            "item": None
        }
        self.item_widgets.append(widget_data)
        
        self.items_frame.grid_columnconfigure(col, weight=1)
        self.items_frame.grid_rowconfigure(row, weight=1)
    
    def _update_slot_widget(self, index: int, item: ShopItemDisplay):
        if index >= len(self.item_widgets):
            return
        
        widget = self.item_widgets[index]
        widget["item"] = item
        
        frame = widget["frame"]
        icon_label = widget["icon_label"]
        name_label = widget["name_label"]
        price_label = widget["price_label"]
        buy_button = widget["buy_button"]
        
        icon_label.config(text=item.icon)
        name_label.config(text=item.item_name, fg="#000000")
        price_label.config(
            text=f"💰{item.buy_price} 库存:{item.stock}",
            fg="#333333"
        )
        
        frame.config(bg=item.rarity_color)
        icon_label.config(bg=item.rarity_color)
        name_label.config(bg=item.rarity_color)
        price_label.config(bg=item.rarity_color)
        
        if item.stock > 0:
            buy_button.config(
                state=tk.NORMAL,
                command=lambda i=index, item_id=item.item_id: self._on_buy_click(item_id, index)
            )
        else:
            buy_button.config(state=tk.DISABLED)
            price_label.config(text="已售罄", fg="#FF0000")
    
    def _clear_slot_widget(self, index: int):
        if index >= len(self.item_widgets):
            return
        
        widget = self.item_widgets[index]
        widget["item"] = None
        
        frame = widget["frame"]
        icon_label = widget["icon_label"]
        name_label = widget["name_label"]
        price_label = widget["price_label"]
        buy_button = widget["buy_button"]
        
        icon_label.config(text="?")
        name_label.config(text="空", fg="#AAAAAA")
        price_label.config(text="")
        buy_button.config(state=tk.DISABLED)
        
        frame.config(bg="#F5F5F5")
        icon_label.config(bg="#F5F5F5")
        name_label.config(bg="#F5F5F5")
        price_label.config(bg="#F5F5F5")
    
    def _on_buy_click(self, item_id: str, index: int):
        if self.on_buy_click:
            self.on_buy_click(item_id, index)
    
    def _on_refresh_click(self):
        if self.on_refresh_click:
            self.on_refresh_click()
    
    def update_shop_items(self, shop_items: List[Dict]):
        self.shop_items.clear()
        
        for widget in self.item_widgets:
            self._clear_slot_widget(widget["index"])
        
        for index, item_data in enumerate(shop_items[:self.slots_count]):
            item_id = item_data.get("item_id", "")
            buy_price = item_data.get("buy_price", 0)
            stock = item_data.get("stock", 0)
            max_stock = item_data.get("max_stock", stock)
            
            item_name = item_id
            icon = "?"
            rarity_color = "#F5F5F5"
            
            if self.item_manager:
                item = self.item_manager.get_item(item_id)
                if item:
                    item_name = item.name
                    icon = item.icon
                    rarity_color = self.item_manager.get_rarity_color(item.rarity)
            
            display_item = ShopItemDisplay(
                item_id=item_id,
                item_name=item_name,
                buy_price=buy_price,
                stock=stock,
                max_stock=max_stock,
                icon=icon,
                rarity_color=rarity_color
            )
            self.shop_items.append(display_item)
            
            self._update_slot_widget(index, display_item)
    
    def update_item_stock(self, index: int, new_stock: int):
        if index >= len(self.shop_items):
            return
        
        item = self.shop_items[index]
        item.stock = max(0, new_stock)
        
        widget = self.item_widgets[index]
        price_label = widget["price_label"]
        buy_button = widget["buy_button"]
        
        if item.stock > 0:
            price_label.config(
                text=f"💰{item.buy_price} 库存:{item.stock}",
                fg="#333333"
            )
            buy_button.config(state=tk.NORMAL)
        else:
            price_label.config(text="已售罄", fg="#FF0000")
            buy_button.config(state=tk.DISABLED)
    
    def update_next_refresh_time(self, time_text: str):
        self.next_refresh_label.config(text=f"下次刷新: {time_text}")
    
    def get_widget(self) -> tk.LabelFrame:
        return self.main_frame
