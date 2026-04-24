import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
import threading
import json
import os

from game import (
    ItemManager, SynthesisEngine, RecipeUnlocker,
    StaminaSystem, DataStorage, EventSystem,
    GameBoard, ShopSystem
)
from game.data_storage import GameEventType, GameEvent
from game.synthesis_engine import SynthesisStatus

from .item_grid import ItemGridWidget
from .status_bar import StatusBarWidget
from .recipe_panel import RecipePanelWidget
from .synthesis_panel import SynthesisPanelWidget
from .shop_panel import ShopPanelWidget
from .dialogs import SynthesisResultDialog, RecipeUnlockDialog


class MainWindow:
    def __init__(self, root: tk.Tk, config_dir: str = "config", data_dir: str = "data"):
        self.root = root
        self.config_dir = config_dir
        self.data_dir = data_dir
        
        self.root.title("魔法商店合成大作战")
        self.root.geometry("1200x750")
        self.root.resizable(True, True)
        self.root.minsize(1000, 650)
        
        self.item_manager: Optional[ItemManager] = None
        self.synthesis_engine: Optional[SynthesisEngine] = None
        self.recipe_unlocker: Optional[RecipeUnlocker] = None
        self.stamina_system: Optional[StaminaSystem] = None
        self.data_storage: Optional[DataStorage] = None
        self.event_system: Optional[EventSystem] = None
        self.game_board: Optional[GameBoard] = None
        self.shop_system: Optional[ShopSystem] = None
        
        self.item_grid: Optional[ItemGridWidget] = None
        self.status_bar: Optional[StatusBarWidget] = None
        self.recipe_panel: Optional[RecipePanelWidget] = None
        self.synthesis_panel: Optional[SynthesisPanelWidget] = None
        self.shop_panel: Optional[ShopPanelWidget] = None
        
        self.drag_info: Dict[str, Any] = {}
        self.update_timer: Optional[threading.Timer] = None
        
        self._initialize_game()
        self._create_ui()
        self._setup_event_listeners()
        self._start_update_timer()
    
    def _initialize_game(self):
        items_path = os.path.join(self.config_dir, "items.json")
        recipes_path = os.path.join(self.config_dir, "recipes.json")
        shop_path = os.path.join(self.config_dir, "shop_items.json")
        game_config_path = os.path.join(self.config_dir, "game_config.json")
        initial_grid_path = os.path.join(self.config_dir, "initial_grid.json")
        save_path = os.path.join(self.data_dir, "save_data.json")
        
        with open(game_config_path, 'r', encoding='utf-8') as f:
            game_config = json.load(f)
        
        self.item_manager = ItemManager(items_path)
        
        self.synthesis_engine = SynthesisEngine(recipes_path, self.item_manager)
        
        self.event_system = EventSystem()
        self.event_system.set_tk_root(self.root)
        
        self.data_storage = DataStorage(save_path, self.event_system)
        
        self.stamina_system = StaminaSystem(
            data_storage=self.data_storage,
            max_stamina=game_config["max_stamina"],
            recovery_minutes=game_config["stamina_recovery_minutes"],
            recovery_amount=game_config["stamina_recovery_amount"],
            synthesis_cost=game_config["synthesis_stamina_cost"]
        )
        
        self.recipe_unlocker = RecipeUnlocker(self.synthesis_engine, self.data_storage)
        
        self.shop_system = ShopSystem(
            data_storage=self.data_storage,
            item_manager=self.item_manager,
            shop_config_path=shop_path
        )
        
        self.game_board = GameBoard(
            item_manager=self.item_manager,
            synthesis_engine=self.synthesis_engine,
            recipe_unlocker=self.recipe_unlocker,
            stamina_system=self.stamina_system,
            data_storage=self.data_storage,
            shop_system=self.shop_system,
            grid_rows=game_config["grid_rows"],
            grid_columns=game_config["grid_columns"],
            synthesis_slots=game_config["synthesis_slots"]
        )
        
        self._load_or_create_game()
    
    def _load_or_create_game(self):
        if self.data_storage.has_save_file():
            if self.data_storage.load_game():
                user_data = self.data_storage.get_user_data()
                if user_data:
                    self.game_board.load_grid_from_data(user_data.grid)
                    self.stamina_system.apply_missed_recovery()
                    return
        
        with open(os.path.join(self.config_dir, "initial_grid.json"), 'r', encoding='utf-8') as f:
            initial_grid_data = json.load(f)
        
        default_recipes = [r.recipe_id for r in self.synthesis_engine.get_visible_recipes()]
        
        with open(os.path.join(self.config_dir, "game_config.json"), 'r', encoding='utf-8') as f:
            game_config = json.load(f)
        
        self.data_storage.create_new_save(
            initial_grid=initial_grid_data["grid"],
            initial_stamina=game_config["initial_stamina"],
            initial_gold=game_config["initial_gold"],
            default_recipes=default_recipes
        )
        
        self.game_board.load_grid_from_data(initial_grid_data["grid"])
        self.data_storage.save_game()
    
    def _create_ui(self):
        self._create_menu()
        
        self._create_top_status_bar()
        
        main_paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        left_frame = tk.Frame(main_paned)
        main_paned.add(left_frame, weight=3)
        
        right_frame = tk.Frame(main_paned)
        main_paned.add(right_frame, weight=1)
        
        self._create_left_panel(left_frame)
        self._create_right_panel(right_frame)
        
        self._create_status_bar()
        
        self._refresh_all_ui()
    
    def _create_top_status_bar(self):
        user_data = self.data_storage.get_user_data()
        if not user_data:
            return
        
        self.top_status_frame = tk.Frame(self.root, bg="#2C3E50", height=50)
        self.top_status_frame.pack(fill=tk.X, side=tk.TOP, padx=0, pady=0)
        self.top_status_frame.pack_propagate(False)
        
        inner_frame = tk.Frame(self.top_status_frame, bg="#2C3E50")
        inner_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=8)
        
        self._create_top_stamina_section(inner_frame, user_data)
        self._create_top_separator(inner_frame)
        self._create_top_gold_section(inner_frame, user_data)
        self._create_top_separator(inner_frame)
        self._create_top_catalog_section(inner_frame, user_data)
        self._create_top_separator(inner_frame)
        self._create_top_title_section(inner_frame)
    
    def _create_top_stamina_section(self, parent, user_data):
        self.top_stamina_frame = tk.Frame(parent, bg="#2C3E50")
        self.top_stamina_frame.pack(side=tk.LEFT, padx=15)
        
        icon_label = tk.Label(
            self.top_stamina_frame,
            text="⚡",
            font=("Arial", 20),
            bg="#2C3E50",
            fg="#F1C40F"
        )
        icon_label.pack(side=tk.LEFT, padx=(0, 8))
        
        text_frame = tk.Frame(self.top_stamina_frame, bg="#2C3E50")
        text_frame.pack(side=tk.LEFT)
        
        title_label = tk.Label(
            text_frame,
            text="体力",
            font=("Arial", 10),
            bg="#2C3E50",
            fg="#BDC3C7"
        )
        title_label.pack(anchor=tk.W)
        
        self.top_stamina_value = tk.Label(
            text_frame,
            text=f"{user_data.stamina}/{user_data.max_stamina}",
            font=("Arial", 14, "bold"),
            bg="#2C3E50",
            fg="#2ECC71"
        )
        self.top_stamina_value.pack(anchor=tk.W)
        
        bar_frame = tk.Frame(self.top_stamina_frame, bg="#34495E", width=120, height=12)
        bar_frame.pack(side=tk.LEFT, padx=12)
        bar_frame.pack_propagate(False)
        
        percentage = user_data.stamina / user_data.max_stamina
        bar_color = "#2ECC71" if percentage >= 0.6 else "#F39C12" if percentage >= 0.3 else "#E74C3C"
        
        self.top_stamina_bar = tk.Frame(
            bar_frame,
            bg=bar_color,
            width=120 * percentage
        )
        self.top_stamina_bar.pack(side=tk.LEFT, fill=tk.Y)
        
        self.top_stamina_recovery = tk.Label(
            self.top_stamina_frame,
            text="",
            font=("Arial", 9),
            bg="#2C3E50",
            fg="#95A5A6"
        )
        self.top_stamina_recovery.pack(side=tk.LEFT, padx=5)
    
    def _create_top_gold_section(self, parent, user_data):
        self.top_gold_frame = tk.Frame(parent, bg="#2C3E50")
        self.top_gold_frame.pack(side=tk.LEFT, padx=15)
        
        icon_label = tk.Label(
            self.top_gold_frame,
            text="💰",
            font=("Arial", 20),
            bg="#2C3E50"
        )
        icon_label.pack(side=tk.LEFT, padx=(0, 8))
        
        text_frame = tk.Frame(self.top_gold_frame, bg="#2C3E50")
        text_frame.pack(side=tk.LEFT)
        
        title_label = tk.Label(
            text_frame,
            text="金币",
            font=("Arial", 10),
            bg="#2C3E50",
            fg="#BDC3C7"
        )
        title_label.pack(anchor=tk.W)
        
        self.top_gold_value = tk.Label(
            text_frame,
            text=f"{user_data.gold}",
            font=("Arial", 14, "bold"),
            bg="#2C3E50",
            fg="#F1C40F"
        )
        self.top_gold_value.pack(anchor=tk.W)
    
    def _create_top_catalog_section(self, parent, user_data):
        catalog_info = self.recipe_unlocker.get_catalog_completion()
        
        self.top_catalog_frame = tk.Frame(parent, bg="#2C3E50")
        self.top_catalog_frame.pack(side=tk.LEFT, padx=15)
        
        icon_label = tk.Label(
            self.top_catalog_frame,
            text="📖",
            font=("Arial", 20),
            bg="#2C3E50"
        )
        icon_label.pack(side=tk.LEFT, padx=(0, 8))
        
        text_frame = tk.Frame(self.top_catalog_frame, bg="#2C3E50")
        text_frame.pack(side=tk.LEFT)
        
        title_label = tk.Label(
            text_frame,
            text="图鉴",
            font=("Arial", 10),
            bg="#2C3E50",
            fg="#BDC3C7"
        )
        title_label.pack(anchor=tk.W)
        
        self.top_catalog_value = tk.Label(
            text_frame,
            text=f"{catalog_info['percentage']:.1f}%",
            font=("Arial", 14, "bold"),
            bg="#2C3E50",
            fg="#9B59B6"
        )
        self.top_catalog_value.pack(anchor=tk.W)
        
        self.top_catalog_detail = tk.Label(
            text_frame,
            text=f"({catalog_info['unlocked_count']}/{catalog_info['total_count']})",
            font=("Arial", 9),
            bg="#2C3E50",
            fg="#95A5A6"
        )
        self.top_catalog_detail.pack(anchor=tk.W)
    
    def _create_top_title_section(self, parent):
        title_frame = tk.Frame(parent, bg="#2C3E50")
        title_frame.pack(side=tk.RIGHT, padx=20)
        
        title_label = tk.Label(
            title_frame,
            text="魔法商店合成大作战",
            font=("Arial", 16, "bold"),
            bg="#2C3E50",
            fg="#ECF0F1"
        )
        title_label.pack()
    
    def _create_top_separator(self, parent):
        separator = tk.Frame(parent, bg="#34495E", width=2, height=35)
        separator.pack(side=tk.LEFT, padx=10)
    
    def _create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="保存游戏", command=self._on_save_game)
        file_menu.add_command(label="重置游戏", command=self._on_reset_game)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="游戏说明", command=self._show_help)
        help_menu.add_command(label="关于", command=self._show_about)
    
    def _create_left_panel(self, parent):
        grid_label = tk.Label(
            parent,
            text="🎒 物品网格 (拖拽物品到合成槽)",
            font=("Arial", 12, "bold")
        )
        grid_label.pack(anchor=tk.W, padx=10, pady=(10, 0))
        
        self.item_grid = ItemGridWidget(
            parent=parent,
            rows=4,
            cols=6,
            cell_size=70,
            item_manager=self.item_manager,
            on_cell_click=self._on_grid_cell_click,
            on_drag_start=self._on_drag_start,
            on_drag_end=self._on_drag_end
        )
        self.item_grid.get_widget().pack(fill=tk.BOTH, expand=True)
        
        self.synthesis_panel = SynthesisPanelWidget(
            parent=parent,
            slots_count=5,
            slot_size=60,
            item_manager=self.item_manager,
            on_synthesize_click=self._on_synthesize_click,
            on_clear_click=self._on_clear_synthesis_slots,
            on_preview_click=self._on_preview_synthesis
        )
        self.synthesis_panel.get_widget().pack(fill=tk.X)
        
        self._setup_drag_drop()
    
    def _create_right_panel(self, parent):
        self.recipe_panel = RecipePanelWidget(
            parent=parent,
            item_manager=self.item_manager,
            max_recipes=3
        )
        self.recipe_panel.get_widget().pack(fill=tk.X)
        
        self.shop_panel = ShopPanelWidget(
            parent=parent,
            item_manager=self.item_manager,
            slots_count=6,
            on_buy_click=self._on_buy_item,
            on_refresh_click=self._on_refresh_shop
        )
        self.shop_panel.get_widget().pack(fill=tk.BOTH, expand=True)
    
    def _create_status_bar(self):
        user_data = self.data_storage.get_user_data()
        
        self.status_bar = StatusBarWidget(
            parent=self.root,
            max_stamina=user_data.max_stamina if user_data else 100,
            initial_stamina=user_data.stamina if user_data else 100,
            initial_gold=user_data.gold if user_data else 50
        )
        self.status_bar.get_widget().pack(fill=tk.X, side=tk.BOTTOM)
    
    def _setup_drag_drop(self):
        pass
    
    def _setup_event_listeners(self):
        self.event_system.subscribe(GameEventType.GOLD_CHANGED, self._on_gold_changed)
        self.event_system.subscribe(GameEventType.STAMINA_CHANGED, self._on_stamina_changed)
        self.event_system.subscribe(GameEventType.RECIPE_UNLOCKED, self._on_recipe_unlocked)
        self.event_system.subscribe(GameEventType.SYNTHESIS_SUCCESS, self._on_synthesis_success)
        self.event_system.subscribe(GameEventType.ITEM_BOUGHT, self._on_item_bought)
    
    def _start_update_timer(self):
        self._update_timer_tick()
    
    def _update_timer_tick(self):
        self._update_recovery_display()
        self.update_timer = threading.Timer(1.0, self._update_timer_tick)
        self.update_timer.daemon = True
        self.update_timer.start()
    
    def _update_recovery_display(self):
        try:
            if self.stamina_system:
                time_until = self.stamina_system.get_time_until_next_recovery()
                if time_until:
                    total_seconds = int(time_until.total_seconds())
                    minutes = total_seconds // 60
                    seconds = total_seconds % 60
                    time_text = f"{minutes:02d}:{seconds:02d}"
                    
                    def update_recovery(t=time_text):
                        self.status_bar.update_recovery_time(t)
                        if hasattr(self, 'top_stamina_recovery') and self.top_stamina_recovery:
                            self.top_stamina_recovery.config(text=f"({t})")
                    
                    self.root.after(0, update_recovery)
        except Exception:
            pass
    
    def _refresh_all_ui(self):
        user_data = self.data_storage.get_user_data()
        if not user_data:
            return
        
        self.item_grid.update_grid(self.game_board.get_grid())
        
        self._update_top_stamina_display(user_data.stamina, user_data.max_stamina)
        self._update_top_gold_display(user_data.gold)
        
        catalog_info = self.recipe_unlocker.get_catalog_completion()
        self._update_top_catalog_display(catalog_info)
        
        self.status_bar.update_stamina(user_data.stamina, user_data.max_stamina)
        self.status_bar.update_gold(user_data.gold)
        self.status_bar.update_catalog(
            percentage=catalog_info["percentage"],
            unlocked=catalog_info["unlocked_count"],
            total=catalog_info["total_count"]
        )
        
        recent_recipes = self.game_board.get_recently_unlocked_recipes(3)
        self.recipe_panel.update_recipes(recent_recipes)
        
        shop_items = self.shop_system.get_shop_items()
        shop_items_dict = [item.to_dict() for item in shop_items]
        self.shop_panel.update_shop_items(shop_items_dict)
    
    def _update_top_stamina_display(self, current: int, max_stamina: int):
        if not hasattr(self, 'top_stamina_value') or not self.top_stamina_value:
            return
        
        self.top_stamina_value.config(text=f"{current}/{max_stamina}")
        
        percentage = current / max_stamina
        bar_color = "#2ECC71" if percentage >= 0.6 else "#F39C12" if percentage >= 0.3 else "#E74C3C"
        
        bar_width = 120 * percentage
        self.top_stamina_bar.config(width=bar_width, bg=bar_color)
        self.top_stamina_value.config(fg=bar_color)
    
    def _update_top_gold_display(self, gold: int):
        if hasattr(self, 'top_gold_value') and self.top_gold_value:
            self.top_gold_value.config(text=f"{gold}")
    
    def _update_top_catalog_display(self, catalog_info: Dict):
        if hasattr(self, 'top_catalog_value') and self.top_catalog_value:
            self.top_catalog_value.config(text=f"{catalog_info['percentage']:.1f}%")
        if hasattr(self, 'top_catalog_detail') and self.top_catalog_detail:
            self.top_catalog_detail.config(
                text=f"({catalog_info['unlocked_count']}/{catalog_info['total_count']})"
            )
    
    def _on_grid_cell_click(self, row: int, col: int, item_id: Optional[str]):
        if item_id is None:
            return
        
        empty_slot_idx = self.synthesis_panel.find_empty_slot()
        if empty_slot_idx is not None:
            success = self.game_board.add_to_synthesis_slot(row, col, empty_slot_idx)
            if success:
                self.item_grid.set_cell_item(row, col, None)
                self.synthesis_panel.set_slot_item(empty_slot_idx, item_id)
                self._update_synthesis_preview()
    
    def _on_drag_start(self, row: int, col: int, item_id: str):
        self.drag_info = {
            "start_row": row,
            "start_col": col,
            "item_id": item_id
        }
    
    def _on_drag_end(self, start_row: int, start_col: int, end_row: int, end_col: int, item_id: Optional[str]):
        if not item_id:
            return
        
        if start_row == end_row and start_col == end_col:
            return
        
        target_item = self.item_grid.get_item_at(end_row, end_col)
        
        if target_item is None:
            self.game_board.move_item(start_row, start_col, end_row, end_col)
            self.item_grid.set_cell_item(start_row, start_col, None)
            self.item_grid.set_cell_item(end_row, end_col, item_id)
        else:
            self.game_board.move_item(start_row, start_col, end_row, end_col)
            self.item_grid.set_cell_item(start_row, start_col, target_item)
            self.item_grid.set_cell_item(end_row, end_col, item_id)
        
        self.drag_info.clear()
    
    def _on_synthesize_click(self):
        if not self.stamina_system.can_synthesize():
            messagebox.showwarning("体力不足", f"体力不足，需要 {self.stamina_system.synthesis_cost} 点体力！\n请等待体力恢复。")
            return
        
        synthesis_slots_data = self.synthesis_panel.get_slots_data()
        for idx, item_id in enumerate(synthesis_slots_data):
            if item_id:
                self.game_board.set_synthesis_slot(idx, item_id)
        
        preview_result, message = self.game_board.preview_synthesis()
        
        if preview_result is None:
            messagebox.showwarning("无法合成", message)
            return
        
        success, result = self.game_board.perform_synthesis()
        
        dialog = SynthesisResultDialog(
            parent=self.root,
            success=success,
            result_data=result.to_dict(),
            item_manager=self.item_manager
        )
        dialog.show()
        
        if success:
            self._refresh_all_ui()
            self.synthesis_panel.clear_all_slots()
            self.game_board.clear_synthesis_slots()
    
    def _on_clear_synthesis_slots(self):
        synthesis_slots = self.synthesis_panel.get_slots_data()
        
        for idx, item_id in enumerate(synthesis_slots):
            if item_id:
                self.game_board.remove_from_synthesis_slot(idx)
        
        self.synthesis_panel.clear_all_slots()
        self.game_board.clear_synthesis_slots()
        self._refresh_all_ui()
    
    def _on_preview_synthesis(self):
        synthesis_slots_data = self.synthesis_panel.get_slots_data()
        filled_slots = [item_id for item_id in synthesis_slots_data if item_id]
        
        if not filled_slots:
            messagebox.showinfo("预览合成结果", "合成槽为空，请先放入材料！")
            return
        
        for idx, item_id in enumerate(synthesis_slots_data):
            if item_id:
                self.game_board.set_synthesis_slot(idx, item_id)
        
        preview_result, message = self.game_board.preview_synthesis()
        
        if preview_result is None:
            messagebox.showwarning("预览合成结果", f"无法合成：{message}")
            return
        
        output_item_id = preview_result.output_item_id
        item = self.item_manager.get_item(output_item_id) if self.item_manager else None
        
        item_name = output_item_id
        item_icon = "?"
        reward_gold = preview_result.reward_gold
        
        if item:
            item_name = item.name
            item_icon = item.icon
        
        preview_text = f"""
合成预览结果：

产出物品：{item_icon} {item_name}
消耗材料：{len(filled_slots)} 个
消耗体力：1 点
获得金币：+{reward_gold} 金币

点击"执行合成"按钮完成合成
"""
        
        messagebox.showinfo("预览合成结果", preview_text.strip())
    
    def _update_synthesis_preview(self):
        synthesis_slots_data = self.synthesis_panel.get_slots_data()
        for idx, item_id in enumerate(synthesis_slots_data):
            if item_id:
                self.game_board.set_synthesis_slot(idx, item_id)
        
        preview_result, message = self.game_board.preview_synthesis()
        
        if preview_result:
            self.synthesis_panel.set_preview(preview_result.to_dict())
            can_synthesize = self.stamina_system.can_synthesize()
            self.synthesis_panel.set_synthesize_enabled(can_synthesize)
        else:
            self.synthesis_panel.set_preview({})
    
    def _on_buy_item(self, item_id: str, shop_index: int):
        user_data = self.data_storage.get_user_data()
        if not user_data:
            return
        
        shop_items = self.shop_system.get_shop_items()
        if shop_index >= len(shop_items):
            return
        
        shop_item = shop_items[shop_index]
        
        total_cost = shop_item.buy_price
        
        if user_data.gold < total_cost:
            messagebox.showwarning("金币不足", f"金币不足！需要 {total_cost} 金币。")
            return
        
        if not self.game_board.has_empty_slot():
            messagebox.showwarning("背包已满", "物品网格已满，请先合成或出售一些物品。")
            return
        
        success, message, cost = self.shop_system.buy_item(item_id, 1)
        
        if success:
            self.game_board.add_item_to_grid(item_id)
            self.shop_panel.update_item_stock(shop_index, shop_item.stock)
            self._refresh_all_ui()
            messagebox.showinfo("购买成功", message)
        else:
            messagebox.showerror("购买失败", message)
    
    def _on_refresh_shop(self):
        if messagebox.askyesno("刷新商店", "确定要刷新商店吗？\n(商店每日自动刷新)"):
            shop_items = self.shop_system.refresh_shop(force=True)
            shop_items_dict = [item.to_dict() for item in shop_items]
            self.shop_panel.update_shop_items(shop_items_dict)
            self.data_storage.save_game()
            messagebox.showinfo("刷新成功", "商店物品已刷新！")
    
    def _on_gold_changed(self, event: GameEvent):
        new_gold = event.data.get("new_gold", 0)
        
        def update_gold():
            self.status_bar.update_gold(new_gold)
            self._update_top_gold_display(new_gold)
        
        self.root.after(0, update_gold)
    
    def _on_stamina_changed(self, event: GameEvent):
        new_stamina = event.data.get("new_stamina", 0)
        max_stamina = event.data.get("max_stamina", 100)
        
        def update_stamina():
            self.status_bar.update_stamina(new_stamina, max_stamina)
            self._update_top_stamina_display(new_stamina, max_stamina)
        
        self.root.after(0, update_stamina)
    
    def _on_recipe_unlocked(self, event: GameEvent):
        recipe_id = event.data.get("recipe_id", "")
        recipe_name = event.data.get("recipe_name", "")
        
        def show_unlock():
            recipe_data = {
                "recipe_id": recipe_id,
                "recipe_name": recipe_name,
                "output_item": event.data.get("output_item", "")
            }
            dialog = RecipeUnlockDialog(self.root, recipe_data, self.item_manager)
            dialog.show()
            
            recent_recipes = self.game_board.get_recently_unlocked_recipes(3)
            self.recipe_panel.update_recipes(recent_recipes)
            
            catalog_info = self.recipe_unlocker.get_catalog_completion()
            self.status_bar.update_catalog(
                percentage=catalog_info["percentage"],
                unlocked=catalog_info["unlocked_count"],
                total=catalog_info["total_count"]
            )
        
        self.root.after(0, show_unlock)
    
    def _on_synthesis_success(self, event: GameEvent):
        pass
    
    def _on_item_bought(self, event: GameEvent):
        pass
    
    def _on_save_game(self):
        self.game_board.save_state()
        messagebox.showinfo("保存成功", "游戏已保存！")
    
    def _on_reset_game(self):
        if messagebox.askyesno("重置游戏", "确定要重置游戏吗？\n所有进度将丢失！"):
            save_path = self.data_storage.save_path
            if os.path.exists(save_path):
                os.remove(save_path)
            
            backup_path = os.path.join(self.data_dir, "save_data_backup.json")
            if os.path.exists(backup_path):
                os.remove(backup_path)
            
            self.root.quit()
            self.root.destroy()
    
    def _show_help(self):
        help_text = """
🎮 魔法商店合成大作战 - 游戏说明

📦 物品网格:
• 4x6 的格子存放各种魔法材料和物品
• 点击物品可将其移动到合成槽
• 物品间可以互相拖拽交换位置

⚗️ 合成系统:
• 将物品放入合成槽
• 点击"合成"按钮尝试合成
• 每次合成消耗 1 点体力
• 成功合成可获得金币奖励

⚡ 体力系统:
• 初始体力: 100 点
• 每 5 分钟自动恢复 1 点
• 体力不足时无法合成

🏪 商店系统:
• 每日刷新可购买的基础物品
• 使用金币购买物品
• 物品会自动放入背包

📖 配方解锁:
• 完成特定合成可解锁隐藏配方
• 查看图鉴完成百分比

💡 提示:
• 尝试不同的材料组合发现新配方
• 完成合成订单获得金币
• 解锁更多配方提高图鉴完成度
        """
        messagebox.showinfo("游戏说明", help_text)
    
    def _show_about(self):
        about_text = """
🎮 魔法商店合成大作战

版本: 1.0.0

一款基于 Python tkinter 的合成类小游戏

核心特性:
• 拖拽式合成系统
• 多层级配方解锁
• 体力自动恢复
• 每日商店刷新
• 图鉴收集系统

技术栈:
• Python 3
• Tkinter (UI)
• JSON (数据存储)
        """
        messagebox.showinfo("关于游戏", about_text)
    
    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        self.root.mainloop()
    
    def _on_closing(self):
        if self.update_timer:
            self.update_timer.cancel()
        
        if self.stamina_system:
            self.stamina_system.stop()
        
        self.game_board.save_state()
        self.root.destroy()
