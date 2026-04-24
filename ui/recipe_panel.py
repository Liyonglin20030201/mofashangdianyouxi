import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass


@dataclass
class RecipeDisplay:
    recipe_id: str
    recipe_name: str
    output_item_id: str
    output_item_name: str
    output_icon: str
    inputs: List[tuple]


class RecipePanelWidget:
    def __init__(self, parent: tk.Widget,
                 item_manager=None,
                 max_recipes: int = 3,
                 on_recipe_click: Callable = None):
        self.parent = parent
        self.item_manager = item_manager
        self.max_recipes = max_recipes
        self.on_recipe_click = on_recipe_click
        
        self.recipes: List[RecipeDisplay] = []
        self.recipe_widgets: List[Dict] = []
        
        self._create_widgets()
    
    def _create_widgets(self):
        self.main_frame = tk.LabelFrame(
            self.parent,
            text="📝 最近解锁的配方",
            font=("Arial", 12, "bold"),
            padx=10,
            pady=10
        )
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.recipes_frame = tk.Frame(self.main_frame)
        self.recipes_frame.pack(fill=tk.BOTH, expand=True)
        
        self._create_empty_display()
    
    def _create_empty_display(self):
        empty_label = tk.Label(
            self.recipes_frame,
            text="暂无解锁的配方",
            font=("Arial", 11),
            fg="#888888"
        )
        empty_label.pack(pady=20)
        self.empty_label = empty_label
    
    def _create_recipe_widget(self, recipe: RecipeDisplay, index: int) -> Dict:
        frame = tk.Frame(
            self.recipes_frame,
            relief=tk.GROOVE,
            borderwidth=2,
            bg="#F5F5F5"
        )
        frame.pack(fill=tk.X, pady=5)
        
        header_frame = tk.Frame(frame, bg="#F5F5F5")
        header_frame.pack(fill=tk.X, padx=10, pady=5)
        
        output_icon = tk.Label(
            header_frame,
            text=recipe.output_icon,
            font=("Arial", 28),
            bg="#F5F5F5"
        )
        output_icon.pack(side=tk.LEFT, padx=(0, 10))
        
        info_frame = tk.Frame(header_frame, bg="#F5F5F5")
        info_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        name_label = tk.Label(
            info_frame,
            text=recipe.recipe_name,
            font=("Arial", 11, "bold"),
            bg="#F5F5F5",
            anchor=tk.W
        )
        name_label.pack(fill=tk.X)
        
        output_name_label = tk.Label(
            info_frame,
            text=f"产出: {recipe.output_item_name}",
            font=("Arial", 10),
            bg="#F5F5F5",
            fg="#666666",
            anchor=tk.W
        )
        output_name_label.pack(fill=tk.X)
        
        materials_frame = tk.Frame(frame, bg="#F5F5F5")
        materials_frame.pack(fill=tk.X, padx=10, pady=(0, 5))
        
        materials_label = tk.Label(
            materials_frame,
            text="材料:",
            font=("Arial", 10),
            bg="#F5F5F5",
            fg="#888888"
        )
        materials_label.pack(side=tk.LEFT)
        
        materials_list_frame = tk.Frame(materials_frame, bg="#F5F5F5")
        materials_list_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        input_texts = []
        for item_id, count in recipe.inputs:
            item_name = item_id
            item_icon = "?"
            
            if self.item_manager:
                item = self.item_manager.get_item(item_id)
                if item:
                    item_name = item.name
                    item_icon = item.icon
            
            input_texts.append(f"{item_icon} {item_name} x{count}")
        
        materials_text = " + ".join(input_texts)
        materials_display = tk.Label(
            materials_list_frame,
            text=materials_text,
            font=("Arial", 9),
            bg="#F5F5F5",
            fg="#444444",
            wraplength=250,
            justify=tk.LEFT
        )
        materials_display.pack(anchor=tk.W)
        
        return {
            "frame": frame,
            "recipe": recipe,
            "index": index
        }
    
    def update_recipes(self, recipes: List[Dict]):
        for widget in self.recipe_widgets:
            widget["frame"].destroy()
        self.recipe_widgets.clear()
        
        if hasattr(self, 'empty_label') and self.empty_label:
            self.empty_label.destroy()
        
        seen_recipe_ids = set()
        unique_recipes = []
        
        for recipe_data in recipes:
            recipe_id = recipe_data.get("recipe_id", "")
            if recipe_id and recipe_id not in seen_recipe_ids:
                seen_recipe_ids.add(recipe_id)
                unique_recipes.append(recipe_data)
                if len(unique_recipes) >= self.max_recipes:
                    break
        
        self.recipes = []
        for recipe_data in unique_recipes:
            recipe = RecipeDisplay(
                recipe_id=recipe_data.get("recipe_id", ""),
                recipe_name=recipe_data.get("recipe_name", "未知配方"),
                output_item_id=recipe_data.get("output_item_id", ""),
                output_item_name=recipe_data.get("output_item_name", "未知物品"),
                output_icon=recipe_data.get("output_icon", "?"),
                inputs=recipe_data.get("inputs", [])
            )
            self.recipes.append(recipe)
        
        if not self.recipes:
            self._create_empty_display()
        else:
            for index, recipe in enumerate(self.recipes):
                widget = self._create_recipe_widget(recipe, index)
                self.recipe_widgets.append(widget)
    
    def add_recipe(self, recipe_data: Dict):
        current_recipes = []
        for widget in self.recipe_widgets:
            current_recipes.append({
                "recipe_id": widget["recipe"].recipe_id,
                "recipe_name": widget["recipe"].recipe_name,
                "output_item_id": widget["recipe"].output_item_id,
                "output_item_name": widget["recipe"].output_item_name,
                "output_icon": widget["recipe"].output_icon,
                "inputs": widget["recipe"].inputs
            })
        
        new_recipe_id = recipe_data.get("recipe_id", "")
        existing_ids = [r.get("recipe_id", "") for r in current_recipes]
        
        if new_recipe_id and new_recipe_id not in existing_ids:
            current_recipes.insert(0, recipe_data)
        
        self.update_recipes(current_recipes)
    
    def get_widget(self) -> tk.LabelFrame:
        return self.main_frame
