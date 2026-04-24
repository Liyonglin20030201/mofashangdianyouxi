import tkinter as tk
from tkinter import messagebox
from typing import Callable, Optional


def show_message(parent: Optional[tk.Widget], title: str, message: str, 
                  icon: str = "info") -> None:
    if icon == "info":
        messagebox.showinfo(title, message, parent=parent)
    elif icon == "warning":
        messagebox.showwarning(title, message, parent=parent)
    elif icon == "error":
        messagebox.showerror(title, message, parent=parent)


def show_error(parent: Optional[tk.Widget], title: str, message: str) -> None:
    show_message(parent, title, message, "error")


def show_confirmation(parent: Optional[tk.Widget], title: str, message: str) -> bool:
    result = messagebox.askyesno(title, message, parent=parent)
    return result


def show_input_dialog(parent: Optional[tk.Widget], title: str, prompt: str,
                       default_value: str = "") -> Optional[str]:
    result = tk.simpledialog.askstring(title, prompt, initialvalue=default_value, parent=parent)
    return result


class SynthesisResultDialog:
    def __init__(self, parent: tk.Widget, success: bool, result_data: dict, item_manager):
        self.parent = parent
        self.success = success
        self.result_data = result_data
        self.item_manager = item_manager
        self.dialog = None
    
    def show(self):
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("合成结果")
        self.dialog.geometry("400x300")
        self.dialog.resizable(False, False)
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        self._create_widgets()
        self.dialog.wait_window()
    
    def _create_widgets(self):
        main_frame = tk.Frame(self.dialog, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        title_frame = tk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 15))
        
        status_icon = "🎉" if self.success else "❌"
        status_text = "合成成功！" if self.success else "合成失败"
        status_color = "#4CAF50" if self.success else "#F44336"
        
        status_label = tk.Label(
            title_frame,
            text=f"{status_icon} {status_text}",
            font=("Arial", 18, "bold"),
            fg=status_color
        )
        status_label.pack()
        
        content_frame = tk.Frame(main_frame)
        content_frame.pack(fill=tk.BOTH, expand=True)
        
        if self.success:
            output_item_id = self.result_data.get("output_item_id", "")
            item = self.item_manager.get_item(output_item_id)
            
            if item:
                item_frame = tk.Frame(content_frame)
                item_frame.pack(pady=10)
                
                icon_label = tk.Label(
                    item_frame,
                    text=item.icon,
                    font=("Arial", 48)
                )
                icon_label.pack()
                
                name_label = tk.Label(
                    item_frame,
                    text=item.name,
                    font=("Arial", 14, "bold"),
                    fg=self.item_manager.get_rarity_color(item.rarity)
                )
                name_label.pack()
            
            reward_gold = self.result_data.get("reward_gold", 0)
            if reward_gold > 0:
                gold_frame = tk.Frame(content_frame)
                gold_frame.pack(pady=10)
                
                gold_label = tk.Label(
                    gold_frame,
                    text=f"💰 获得金币: +{reward_gold}",
                    font=("Arial", 12),
                    fg="#FFD700"
                )
                gold_label.pack()
            
            newly_unlocked = self.result_data.get("newly_unlocked_recipes", [])
            if newly_unlocked:
                unlock_frame = tk.Frame(content_frame)
                unlock_frame.pack(pady=10)
                
                unlock_label = tk.Label(
                    unlock_frame,
                    text="🔓 解锁新配方！",
                    font=("Arial", 12, "bold"),
                    fg="#9C27B0"
                )
                unlock_label.pack()
                
                for recipe_id in newly_unlocked:
                    from game import SynthesisEngine
                    engine = None
                    recipe_name = recipe_id
                    
                    if hasattr(self.parent, 'game_app'):
                        engine = getattr(self.parent.game_app, 'synthesis_engine', None)
                    
                    if engine:
                        recipe = engine.get_recipe(recipe_id)
                        if recipe:
                            recipe_name = recipe.name
                    
                    recipe_label = tk.Label(
                        unlock_frame,
                        text=f"   • {recipe_name}",
                        font=("Arial", 11)
                    )
                    recipe_label.pack()
        
        else:
            message = self.result_data.get("message", "未知错误")
            msg_label = tk.Label(
                content_frame,
                text=message,
                font=("Arial", 12),
                wraplength=350,
                justify=tk.CENTER
            )
            msg_label.pack(pady=20)
        
        button_frame = tk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(15, 0))
        
        ok_button = tk.Button(
            button_frame,
            text="确定",
            command=self.dialog.destroy,
            font=("Arial", 12),
            width=15
        )
        ok_button.pack()


class RecipeUnlockDialog:
    def __init__(self, parent: tk.Widget, recipe_data: dict, item_manager):
        self.parent = parent
        self.recipe_data = recipe_data
        self.item_manager = item_manager
        self.dialog = None
    
    def show(self):
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("新配方解锁！")
        self.dialog.geometry("350x250")
        self.dialog.resizable(False, False)
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        self._create_widgets()
        self.dialog.wait_window()
    
    def _create_widgets(self):
        main_frame = tk.Frame(self.dialog, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        title_label = tk.Label(
            main_frame,
            text="🔓 新配方解锁！",
            font=("Arial", 16, "bold"),
            fg="#9C27B0"
        )
        title_label.pack(pady=(0, 15))
        
        recipe_name = self.recipe_data.get("recipe_name", "未知配方")
        output_item = self.recipe_data.get("output_item", "")
        
        name_label = tk.Label(
            main_frame,
            text=recipe_name,
            font=("Arial", 14, "bold")
        )
        name_label.pack(pady=5)
        
        if output_item:
            item = self.item_manager.get_item(output_item)
            if item:
                icon_label = tk.Label(
                    main_frame,
                    text=item.icon,
                    font=("Arial", 48)
                )
                icon_label.pack(pady=10)
                
                item_name_label = tk.Label(
                    main_frame,
                    text=item.name,
                    font=("Arial", 12),
                    fg=self.item_manager.get_rarity_color(item.rarity)
                )
                item_name_label.pack()
        
        button_frame = tk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(20, 0))
        
        ok_button = tk.Button(
            button_frame,
            text="太棒了！",
            command=self.dialog.destroy,
            font=("Arial", 12),
            width=15
        )
        ok_button.pack()
