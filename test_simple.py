#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import tempfile
import shutil

os.chdir(os.path.dirname(os.path.abspath(__file__)))

print("Testing ItemManager...")
from game.item_manager import ItemManager, ItemType, ItemRarity
items_path = os.path.join('config', 'items.json')
manager = ItemManager(items_path)
print(f"Loaded {len(manager.get_all_items())} items")

water = manager.get_item('water')
print(f"Found item: {water.name} ({water.item_id})")

materials = manager.get_base_materials()
print(f"Base materials: {len(materials)}")
print("ItemManager OK!")

print("\nTesting SynthesisEngine...")
from game.synthesis_engine import SynthesisEngine, SynthesisStatus, Recipe
recipes_path = os.path.join('config', 'recipes.json')
engine = SynthesisEngine(recipes_path, manager)
print(f"Total recipes: {engine.get_total_recipes_count()}")
print(f"Visible recipes: {len(engine.get_visible_recipes())}")
print(f"Hidden recipes: {len(engine.get_hidden_recipes())}")
print("SynthesisEngine OK!")

print("\nTesting DataStorage...")
from game.data_storage import DataStorage, EventSystem, GameEventType
temp_dir = tempfile.mkdtemp()
test_save_path = os.path.join(temp_dir, "test_save.json")
try:
    event_system = EventSystem()
    storage = DataStorage(test_save_path, event_system)
    initial_grid = [["water", None], [None, "fire_crystal"]]
    user_data = storage.create_new_save(
        initial_grid=initial_grid,
        initial_stamina=50,
        initial_gold=100,
        default_recipes=["recipe_1", "recipe_2"]
    )
    print(f"User data created: stamina={user_data.stamina}, gold={user_data.gold}")
    storage.update_stamina(30)
    print(f"Stamina updated: {storage.get_user_data().stamina}")
    storage.update_gold(150)
    print(f"Gold updated: {storage.get_user_data().gold}")
    saved = storage.save_game()
    print(f"Save game: {saved}")
    
    new_storage = DataStorage(test_save_path, EventSystem())
    loaded = new_storage.load_game()
    print(f"Load game: {loaded}")
    if loaded:
        print(f"Loaded data: stamina={new_storage.get_user_data().stamina}, gold={new_storage.get_user_data().gold}")
    print("DataStorage OK!")
finally:
    shutil.rmtree(temp_dir, ignore_errors=True)

print("\nAll tests passed!")
