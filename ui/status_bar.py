import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional


class StatusBarWidget:
    def __init__(self, parent: tk.Widget,
                 max_stamina: int = 100,
                 initial_stamina: int = 100,
                 initial_gold: int = 50,
                 on_stamina_click: Callable = None,
                 on_gold_click: Callable = None):
        self.parent = parent
        self.max_stamina = max_stamina
        self.current_stamina = initial_stamina
        self.current_gold = initial_gold
        self.on_stamina_click = on_stamina_click
        self.on_gold_click = on_gold_click
        
        self._create_widgets()
    
    def _create_widgets(self):
        self.main_frame = tk.Frame(self.parent, bg="#4A4A4A", height=60)
        self.main_frame.pack(fill=tk.X, side=tk.BOTTOM)
        self.main_frame.pack_propagate(False)
        
        self.inner_frame = tk.Frame(self.main_frame, bg="#4A4A4A")
        self.inner_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        self._create_stamina_section()
        self._create_separator()
        self._create_gold_section()
        self._create_separator()
        self._create_catalog_section()
    
    def _create_stamina_section(self):
        self.stamina_frame = tk.Frame(self.inner_frame, bg="#4A4A4A")
        self.stamina_frame.pack(side=tk.LEFT, padx=10)
        
        stamina_icon = tk.Label(
            self.stamina_frame,
            text="⚡",
            font=("Arial", 16),
            bg="#4A4A4A",
            fg="#FFD700"
        )
        stamina_icon.pack(side=tk.LEFT, padx=(0, 5))
        
        stamina_text_frame = tk.Frame(self.stamina_frame, bg="#4A4A4A")
        stamina_text_frame.pack(side=tk.LEFT)
        
        self.stamina_label = tk.Label(
            stamina_text_frame,
            text="体力",
            font=("Arial", 10),
            bg="#4A4A4A",
            fg="#FFFFFF"
        )
        self.stamina_label.pack(anchor=tk.W)
        
        self.stamina_value = tk.Label(
            stamina_text_frame,
            text=f"{self.current_stamina}/{self.max_stamina}",
            font=("Arial", 12, "bold"),
            bg="#4A4A4A",
            fg="#90EE90"
        )
        self.stamina_value.pack(anchor=tk.W)
        
        self.stamina_bar_frame = tk.Frame(self.stamina_frame, bg="#333333", width=100, height=10)
        self.stamina_bar_frame.pack(side=tk.LEFT, padx=10)
        self.stamina_bar_frame.pack_propagate(False)
        
        self.stamina_bar = tk.Frame(
            self.stamina_bar_frame,
            bg="#4CAF50",
            width=100 * (self.current_stamina / self.max_stamina)
        )
        self.stamina_bar.pack(side=tk.LEFT, fill=tk.Y)
        
        self.next_recovery_label = tk.Label(
            self.stamina_frame,
            text="",
            font=("Arial", 9),
            bg="#4A4A4A",
            fg="#AAAAAA"
        )
        self.next_recovery_label.pack(side=tk.LEFT, padx=5)
        
        if self.on_stamina_click:
            self.stamina_frame.bind("<Button-1>", lambda e: self.on_stamina_click())
            stamina_icon.bind("<Button-1>", lambda e: self.on_stamina_click())
            self.stamina_value.bind("<Button-1>", lambda e: self.on_stamina_click())
    
    def _create_gold_section(self):
        self.gold_frame = tk.Frame(self.inner_frame, bg="#4A4A4A")
        self.gold_frame.pack(side=tk.LEFT, padx=10)
        
        gold_icon = tk.Label(
            self.gold_frame,
            text="💰",
            font=("Arial", 16),
            bg="#4A4A4A"
        )
        gold_icon.pack(side=tk.LEFT, padx=(0, 5))
        
        gold_text_frame = tk.Frame(self.gold_frame, bg="#4A4A4A")
        gold_text_frame.pack(side=tk.LEFT)
        
        gold_label = tk.Label(
            gold_text_frame,
            text="金币",
            font=("Arial", 10),
            bg="#4A4A4A",
            fg="#FFFFFF"
        )
        gold_label.pack(anchor=tk.W)
        
        self.gold_value = tk.Label(
            gold_text_frame,
            text=f"{self.current_gold}",
            font=("Arial", 12, "bold"),
            bg="#4A4A4A",
            fg="#FFD700"
        )
        self.gold_value.pack(anchor=tk.W)
        
        if self.on_gold_click:
            self.gold_frame.bind("<Button-1>", lambda e: self.on_gold_click())
            gold_icon.bind("<Button-1>", lambda e: self.on_gold_click())
            self.gold_value.bind("<Button-1>", lambda e: self.on_gold_click())
    
    def _create_catalog_section(self):
        self.catalog_frame = tk.Frame(self.inner_frame, bg="#4A4A4A")
        self.catalog_frame.pack(side=tk.LEFT, padx=10)
        
        catalog_icon = tk.Label(
            self.catalog_frame,
            text="📖",
            font=("Arial", 16),
            bg="#4A4A4A"
        )
        catalog_icon.pack(side=tk.LEFT, padx=(0, 5))
        
        catalog_text_frame = tk.Frame(self.catalog_frame, bg="#4A4A4A")
        catalog_text_frame.pack(side=tk.LEFT)
        
        catalog_label = tk.Label(
            catalog_text_frame,
            text="图鉴",
            font=("Arial", 10),
            bg="#4A4A4A",
            fg="#FFFFFF"
        )
        catalog_label.pack(anchor=tk.W)
        
        self.catalog_value = tk.Label(
            catalog_text_frame,
            text="0%",
            font=("Arial", 12, "bold"),
            bg="#4A4A4A",
            fg="#9C27B0"
        )
        self.catalog_value.pack(anchor=tk.W)
    
    def _create_separator(self):
        separator = tk.Frame(self.inner_frame, bg="#666666", width=2, height=40)
        separator.pack(side=tk.LEFT, padx=10)
    
    def update_stamina(self, current: int, max_stamina: int = None):
        if max_stamina:
            self.max_stamina = max_stamina
        
        self.current_stamina = min(max(0, current), self.max_stamina)
        
        self.stamina_value.config(text=f"{self.current_stamina}/{self.max_stamina}")
        
        percentage = self.current_stamina / self.max_stamina
        bar_width = 100 * percentage
        self.stamina_bar.config(width=bar_width)
        
        if percentage < 0.3:
            self.stamina_bar.config(bg="#F44336")
            self.stamina_value.config(fg="#F44336")
        elif percentage < 0.6:
            self.stamina_bar.config(bg="#FF9800")
            self.stamina_value.config(fg="#FF9800")
        else:
            self.stamina_bar.config(bg="#4CAF50")
            self.stamina_value.config(fg="#90EE90")
    
    def update_gold(self, gold: int):
        self.current_gold = max(0, gold)
        self.gold_value.config(text=f"{self.current_gold}")
    
    def update_catalog(self, percentage: float, unlocked: int = None, total: int = None):
        display_text = f"{percentage:.1f}%"
        if unlocked is not None and total is not None:
            display_text = f"{percentage:.1f}% ({unlocked}/{total})"
        
        self.catalog_value.config(text=display_text)
    
    def update_recovery_time(self, time_text: str):
        self.next_recovery_label.config(text=time_text)
    
    def get_widget(self) -> tk.Frame:
        return self.main_frame
