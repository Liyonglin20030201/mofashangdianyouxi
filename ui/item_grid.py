import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Optional, Tuple, Any, Callable
from dataclasses import dataclass, field


@dataclass
class GridCell:
    row: int
    col: int
    item_id: Optional[str] = None
    widget: Optional[tk.Widget] = None
    is_selected: bool = False


class ItemGridWidget:
    def __init__(self, parent: tk.Widget,
                 rows: int = 4,
                 cols: int = 6,
                 cell_size: int = 60,
                 item_manager=None,
                 on_cell_click: Callable = None,
                 on_drag_start: Callable = None,
                 on_drag_end: Callable = None):
        self.parent = parent
        self.rows = rows
        self.cols = cols
        self.cell_size = cell_size
        self.item_manager = item_manager
        self.on_cell_click = on_cell_click
        self.on_drag_start = on_drag_start
        self.on_drag_end = on_drag_end
        
        self.cells: Dict[Tuple[int, int], GridCell] = {}
        self.selected_cells: List[Tuple[int, int]] = []
        self.drag_data: Dict[str, Any] = {}
        self.drag_indicator: Optional[tk.Toplevel] = None
        
        self._create_widgets()
        self._initialize_cells()
    
    def _create_widgets(self):
        self.main_frame = tk.Frame(self.parent)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.grid_frame = tk.Frame(self.main_frame)
        self.grid_frame.pack()
    
    def _initialize_cells(self):
        for row in range(self.rows):
            for col in range(self.cols):
                cell = GridCell(row=row, col=col)
                self.cells[(row, col)] = cell
                self._create_cell_widget(cell)
    
    def _create_cell_widget(self, cell: GridCell):
        frame = tk.Frame(
            self.grid_frame,
            width=self.cell_size,
            height=self.cell_size,
            relief=tk.RAISED,
            borderwidth=2,
            bg="#E8E8E8"
        )
        frame.grid(row=cell.row, column=cell.col, padx=2, pady=2)
        frame.grid_propagate(False)
        
        cell.widget = frame
        
        icon_label = tk.Label(
            frame,
            text="",
            font=("Arial", 24),
            bg="#E8E8E8"
        )
        icon_label.place(relx=0.5, rely=0.4, anchor=tk.CENTER)
        cell.icon_label = icon_label
        
        name_label = tk.Label(
            frame,
            text="",
            font=("Arial", 8),
            bg="#E8E8E8",
            wraplength=self.cell_size - 10
        )
        name_label.place(relx=0.5, rely=0.85, anchor=tk.CENTER)
        cell.name_label = name_label
        
        frame.bind("<Button-1>", lambda e, c=cell: self._on_cell_click(e, c))
        frame.bind("<Button-3>", lambda e, c=cell: self._on_cell_right_click(e, c))
        frame.bind("<B1-Motion>", lambda e, c=cell: self._on_drag_motion(e, c))
        frame.bind("<ButtonRelease-1>", lambda e, c=cell: self._on_drag_release(e, c))
        
        icon_label.bind("<Button-1>", lambda e, c=cell: self._on_cell_click(e, c))
        icon_label.bind("<B1-Motion>", lambda e, c=cell: self._on_drag_motion(e, c))
        icon_label.bind("<ButtonRelease-1>", lambda e, c=cell: self._on_drag_release(e, c))
        
        name_label.bind("<Button-1>", lambda e, c=cell: self._on_cell_click(e, c))
        name_label.bind("<B1-Motion>", lambda e, c=cell: self._on_drag_motion(e, c))
        name_label.bind("<ButtonRelease-1>", lambda e, c=cell: self._on_drag_release(e, c))
    
    def _on_cell_click(self, event, cell: GridCell):
        if self.on_cell_click:
            self.on_cell_click(cell.row, cell.col, cell.item_id)
    
    def _on_cell_right_click(self, event, cell: GridCell):
        pass
    
    def _on_drag_motion(self, event, cell: GridCell):
        if not cell.item_id:
            return
        
        if "start_row" not in self.drag_data:
            self.drag_data["start_row"] = cell.row
            self.drag_data["start_col"] = cell.col
            self.drag_data["item_id"] = cell.item_id
            
            if self.on_drag_start:
                self.on_drag_start(cell.row, cell.col, cell.item_id)
            
            self._show_drag_indicator(event, cell)
        
        self._update_drag_indicator(event)
    
    def _on_drag_release(self, event, cell: GridCell):
        if "start_row" in self.drag_data:
            start_row = self.drag_data["start_row"]
            start_col = self.drag_data["start_col"]
            item_id = self.drag_data.get("item_id")
            
            if self.on_drag_end:
                self.on_drag_end(start_row, start_col, cell.row, cell.col, item_id)
            
            self._hide_drag_indicator()
            self.drag_data.clear()
    
    def _show_drag_indicator(self, event, cell: GridCell):
        if self.drag_indicator:
            self._hide_drag_indicator()
        
        item = None
        if self.item_manager and cell.item_id:
            item = self.item_manager.get_item(cell.item_id)
        
        icon_text = item.icon if item else "?"
        
        self.drag_indicator = tk.Toplevel(self.parent)
        self.drag_indicator.overrideredirect(True)
        self.drag_indicator.attributes("-topmost", True)
        self.drag_indicator.attributes("-alpha", 0.8)
        
        indicator_frame = tk.Frame(
            self.drag_indicator,
            width=self.cell_size,
            height=self.cell_size,
            bg="#E8E8E8",
            relief=tk.RAISED,
            borderwidth=2
        )
        indicator_frame.pack()
        
        indicator_label = tk.Label(
            indicator_frame,
            text=icon_text,
            font=("Arial", 24),
            bg="#E8E8E8"
        )
        indicator_label.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        
        x = self.parent.winfo_pointerx() - self.cell_size // 2
        y = self.parent.winfo_pointery() - self.cell_size // 2
        self.drag_indicator.geometry(f"{self.cell_size}x{self.cell_size}+{x}+{y}")
    
    def _update_drag_indicator(self, event):
        if self.drag_indicator:
            x = self.parent.winfo_pointerx() - self.cell_size // 2
            y = self.parent.winfo_pointery() - self.cell_size // 2
            self.drag_indicator.geometry(f"{self.cell_size}x{self.cell_size}+{x}+{y}")
    
    def _hide_drag_indicator(self):
        if self.drag_indicator:
            self.drag_indicator.destroy()
            self.drag_indicator = None
    
    def set_cell_item(self, row: int, col: int, item_id: Optional[str]):
        key = (row, col)
        if key not in self.cells:
            return
        
        cell = self.cells[key]
        cell.item_id = item_id
        
        if cell.widget:
            if item_id and self.item_manager:
                item = self.item_manager.get_item(item_id)
                if item:
                    cell.icon_label.config(text=item.icon)
                    cell.name_label.config(text=item.name)
                    
                    rarity_color = self.item_manager.get_rarity_color(item.rarity)
                    cell.widget.config(bg=rarity_color)
                    cell.icon_label.config(bg=rarity_color)
                    cell.name_label.config(bg=rarity_color)
                else:
                    self._clear_cell_display(cell)
            else:
                self._clear_cell_display(cell)
    
    def _clear_cell_display(self, cell: GridCell):
        cell.icon_label.config(text="")
        cell.name_label.config(text="")
        cell.widget.config(bg="#E8E8E8")
        cell.icon_label.config(bg="#E8E8E8")
        cell.name_label.config(bg="#E8E8E8")
    
    def update_grid(self, grid_data: List[List[Optional[str]]]):
        for row_idx, row in enumerate(grid_data):
            for col_idx, item_id in enumerate(row):
                if row_idx < self.rows and col_idx < self.cols:
                    self.set_cell_item(row_idx, col_idx, item_id)
    
    def get_grid_data(self) -> List[List[Optional[str]]]:
        grid = []
        for row in range(self.rows):
            row_data = []
            for col in range(self.cols):
                key = (row, col)
                row_data.append(self.cells[key].item_id if key in self.cells else None)
            grid.append(row_data)
        return grid
    
    def set_selected(self, row: int, col: int, selected: bool = True):
        key = (row, col)
        if key not in self.cells:
            return
        
        cell = self.cells[key]
        cell.is_selected = selected
        
        if cell.widget:
            if selected:
                cell.widget.config(relief=tk.SUNKEN, borderwidth=3)
                if (row, col) not in self.selected_cells:
                    self.selected_cells.append((row, col))
            else:
                cell.widget.config(relief=tk.RAISED, borderwidth=2)
                if (row, col) in self.selected_cells:
                    self.selected_cells.remove((row, col))
    
    def clear_selection(self):
        for row, col in self.selected_cells:
            self.set_selected(row, col, False)
        self.selected_cells.clear()
    
    def get_selected_cells(self) -> List[Tuple[int, int]]:
        return self.selected_cells.copy()
    
    def get_widget(self) -> tk.Frame:
        return self.main_frame
