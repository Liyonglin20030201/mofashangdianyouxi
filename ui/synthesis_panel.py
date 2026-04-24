import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Optional, Tuple, Callable
from dataclasses import dataclass, field


@dataclass
class SynthesisSlot:
    index: int
    item_id: Optional[str] = None
    widget: Optional[tk.Widget] = None
    is_drag_target: bool = False


class SynthesisPanelWidget:
    def __init__(self, parent: tk.Widget,
                 slots_count: int = 5,
                 slot_size: int = 50,
                 item_manager=None,
                 on_synthesize_click: Callable = None,
                 on_clear_click: Callable = None,
                 on_preview_click: Callable = None,
                 on_slot_drop: Callable = None,
                 on_slot_click: Callable = None):
        self.parent = parent
        self.slots_count = slots_count
        self.slot_size = slot_size
        self.item_manager = item_manager
        self.on_synthesize_click = on_synthesize_click
        self.on_clear_click = on_clear_click
        self.on_preview_click = on_preview_click
        self.on_slot_drop = on_slot_drop
        self.on_slot_click = on_slot_click
        
        self.slots: List[SynthesisSlot] = []
        self.preview_info: Dict = {}
        
        self._create_widgets()
        self._initialize_slots()
    
    def _create_widgets(self):
        self.main_frame = tk.LabelFrame(
            self.parent,
            text="⚗️ 合成台",
            font=("Arial", 12, "bold"),
            padx=10,
            pady=10
        )
        self.main_frame.pack(fill=tk.X, padx=10, pady=10)
        
        hint_top_frame = tk.Frame(self.main_frame)
        hint_top_frame.pack(fill=tk.X, pady=(0, 10))
        
        hint_top_label = tk.Label(
            hint_top_frame,
            text="📌 提示：点击物品网格中的物品放入合成槽，或拖拽物品到此区域进行合成",
            font=("Arial", 10),
            fg="#1565C0"
        )
        hint_top_label.pack()
        
        slots_container = tk.Frame(self.main_frame)
        slots_container.pack(fill=tk.X, pady=5)
        
        slots_label_frame = tk.LabelFrame(
            slots_container,
            text="【 合成槽 - 拖拽物品到此格合成 】",
            font=("Arial", 10, "bold"),
            fg="#E65100",
            padx=10,
            pady=10
        )
        slots_label_frame.pack(side=tk.LEFT, padx=(0, 15))
        
        self.slots_frame = tk.Frame(slots_label_frame)
        self.slots_frame.pack()
        
        arrow_label = tk.Label(
            slots_container,
            text="➜",
            font=("Arial", 28)
        )
        arrow_label.pack(side=tk.LEFT, padx=10)
        
        preview_label_frame = tk.LabelFrame(
            slots_container,
            text="【 合成预览 】",
            font=("Arial", 10, "bold"),
            fg="#2E7D32",
            padx=10,
            pady=10
        )
        preview_label_frame.pack(side=tk.LEFT)
        
        self.preview_frame = tk.Frame(
            preview_label_frame,
            width=self.slot_size + 20,
            height=self.slot_size + 20,
            relief=tk.GROOVE,
            borderwidth=2,
            bg="#FFF8DC"
        )
        self.preview_frame.pack()
        self.preview_frame.pack_propagate(False)
        
        self.preview_icon = tk.Label(
            self.preview_frame,
            text="?",
            font=("Arial", 24),
            bg="#FFF8DC"
        )
        self.preview_icon.pack(pady=(10, 0))
        
        self.preview_name = tk.Label(
            self.preview_frame,
            text="等待合成",
            font=("Arial", 8),
            bg="#FFF8DC"
        )
        self.preview_name.pack()
        
        buttons_frame = tk.Frame(self.main_frame)
        buttons_frame.pack(fill=tk.X, pady=(15, 0))
        
        self.synthesize_button = tk.Button(
            buttons_frame,
            text="✨ 执行合成",
            font=("Arial", 11, "bold"),
            bg="#4CAF50",
            fg="white",
            padx=25,
            pady=8,
            command=self._on_synthesize_click,
            state=tk.DISABLED
        )
        self.synthesize_button.pack(side=tk.LEFT, padx=(0, 10))
        
        self.preview_button = tk.Button(
            buttons_frame,
            text="🔍 预览合成结果",
            font=("Arial", 10),
            bg="#2196F3",
            fg="white",
            padx=20,
            pady=8,
            command=self._on_preview_click
        )
        self.preview_button.pack(side=tk.LEFT, padx=(0, 10))
        
        self.clear_button = tk.Button(
            buttons_frame,
            text="🗑️ 清空合成槽",
            font=("Arial", 10),
            bg="#F44336",
            fg="white",
            padx=20,
            pady=8,
            command=self._on_clear_click
        )
        self.clear_button.pack(side=tk.LEFT)
        
        self.hint_label = tk.Label(
            buttons_frame,
            text="💡 提示：放入材料后可先预览，确认后再执行合成",
            font=("Arial", 9),
            fg="#666666"
        )
        self.hint_label.pack(side=tk.RIGHT, padx=10)
    
    def _initialize_slots(self):
        for i in range(self.slots_count):
            slot = SynthesisSlot(index=i)
            self.slots.append(slot)
            self._create_slot_widget(slot)
    
    def _create_slot_widget(self, slot: SynthesisSlot):
        frame = tk.Frame(
            self.slots_frame,
            width=self.slot_size,
            height=self.slot_size,
            relief=tk.SUNKEN,
            borderwidth=2,
            bg="#DDDDDD"
        )
        frame.grid(row=0, column=slot.index, padx=3)
        frame.grid_propagate(False)
        
        slot.widget = frame
        
        icon_label = tk.Label(
            frame,
            text="+",
            font=("Arial", 20),
            bg="#DDDDDD",
            fg="#AAAAAA"
        )
        icon_label.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        slot.icon_label = icon_label
        
        frame.bind("<Button-1>", lambda e, s=slot: self._on_slot_click(e, s))
        frame.bind("<ButtonRelease-1>", lambda e, s=slot: self._on_slot_release(e, s))
    
    def _on_slot_click(self, event, slot: SynthesisSlot):
        pass
    
    def _on_slot_release(self, event, slot: SynthesisSlot):
        pass
    
    def _on_synthesize_click(self):
        if self.on_synthesize_click:
            self.on_synthesize_click()
    
    def _on_clear_click(self):
        if self.on_clear_click:
            self.on_clear_click()
    
    def _on_preview_click(self):
        if self.on_preview_click:
            self.on_preview_click()
    
    def set_slot_item(self, index: int, item_id: Optional[str]):
        if index < 0 or index >= len(self.slots):
            return
        
        slot = self.slots[index]
        slot.item_id = item_id
        
        if slot.widget:
            if item_id and self.item_manager:
                item = self.item_manager.get_item(item_id)
                if item:
                    slot.icon_label.config(text=item.icon, fg="#000000")
                    
                    rarity_color = self.item_manager.get_rarity_color(item.rarity)
                    slot.widget.config(bg=rarity_color)
                    slot.icon_label.config(bg=rarity_color)
                else:
                    self._clear_slot_display(slot)
            else:
                self._clear_slot_display(slot)
        
        self._update_preview()
        self._update_synthesize_button()
    
    def _clear_slot_display(self, slot: SynthesisSlot):
        slot.icon_label.config(text="+", fg="#AAAAAA")
        slot.widget.config(bg="#DDDDDD")
        slot.icon_label.config(bg="#DDDDDD")
    
    def clear_all_slots(self):
        for i in range(len(self.slots)):
            self.set_slot_item(i, None)
    
    def get_slots_data(self) -> List[Optional[str]]:
        return [slot.item_id for slot in self.slots]
    
    def get_filled_slots(self) -> List[Tuple[int, str]]:
        filled = []
        for slot in self.slots:
            if slot.item_id:
                filled.append((slot.index, slot.item_id))
        return filled
    
    def find_empty_slot(self) -> Optional[int]:
        for slot in self.slots:
            if slot.item_id is None:
                return slot.index
        return None
    
    def set_preview(self, preview_data: Dict):
        self.preview_info = preview_data
        
        if preview_data and "output_item_id" in preview_data:
            item_id = preview_data["output_item_id"]
            item = None
            
            if self.item_manager:
                item = self.item_manager.get_item(item_id)
            
            if item:
                self.preview_icon.config(text=item.icon)
                self.preview_name.config(text=item.name)
                self.preview_frame.config(bg=self.item_manager.get_rarity_color(item.rarity))
                self.preview_icon.config(bg=self.item_manager.get_rarity_color(item.rarity))
                self.preview_name.config(bg=self.item_manager.get_rarity_color(item.rarity))
            else:
                self.preview_icon.config(text="?")
                self.preview_name.config(text="未知物品")
        else:
            self._clear_preview()
    
    def _clear_preview(self):
        self.preview_icon.config(text="?")
        self.preview_name.config(text="预览")
        self.preview_frame.config(bg="#FFF8DC")
        self.preview_icon.config(bg="#FFF8DC")
        self.preview_name.config(bg="#FFF8DC")
    
    def _update_preview(self):
        pass
    
    def _update_synthesize_button(self):
        filled = self.get_filled_slots()
        if filled:
            self.synthesize_button.config(state=tk.NORMAL)
        else:
            self.synthesize_button.config(state=tk.DISABLED)
    
    def set_synthesize_enabled(self, enabled: bool):
        if enabled:
            filled = self.get_filled_slots()
            if filled:
                self.synthesize_button.config(state=tk.NORMAL)
            else:
                self.synthesize_button.config(state=tk.DISABLED)
        else:
            self.synthesize_button.config(state=tk.DISABLED)
    
    def get_widget(self) -> tk.LabelFrame:
        return self.main_frame
