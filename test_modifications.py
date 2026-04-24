#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import json

os.chdir(os.path.dirname(os.path.abspath(__file__)))

print("=" * 60)
print("验证代码修改")
print("=" * 60)

print("\n1. 检查语法...")
import py_compile
files_to_check = [
    "ui/main_window.py",
    "ui/synthesis_panel.py",
    "ui/shop_panel.py",
    "ui/recipe_panel.py",
    "game/game_board.py",
    "game/shop_system.py"
]

errors = []
for f in files_to_check:
    try:
        py_compile.compile(f, doraise=True)
        print(f"   ✓ {f} - 语法正确")
    except Exception as e:
        print(f"   ✗ {f} - 语法错误: {e}")
        errors.append(f)

if errors:
    print(f"\n✗ 发现 {len(errors)} 个语法错误")
    sys.exit(1)

print("\n2. 检查按钮文字修改...")

with open("ui/synthesis_panel.py", "r", encoding="utf-8") as f:
    synthesis_content = f.read()

synthesis_checks = [
    ("执行合成", "合成按钮文字"),
    ("预览合成结果", "预览按钮文字"),
    ("清空合成槽", "清空按钮文字"),
    ("【 合成槽 - 拖拽物品到此格合成 】", "合成槽提示文字"),
]

for check_text, description in synthesis_checks:
    if check_text in synthesis_content:
        print(f"   ✓ {description}: '{check_text}'")
    else:
        print(f"   ✗ {description}: 未找到 '{check_text}'")

with open("ui/shop_panel.py", "r", encoding="utf-8") as f:
    shop_content = f.read()

shop_checks = [
    ("刷新商店", "商店刷新按钮文字"),
]

for check_text, description in shop_checks:
    if check_text in shop_content:
        print(f"   ✓ {description}: '{check_text}'")
    else:
        print(f"   ✗ {description}: 未找到 '{check_text}'")

print("\n3. 检查配方面板去重逻辑...")

with open("ui/recipe_panel.py", "r", encoding="utf-8") as f:
    recipe_content = f.read()

recipe_checks = [
    ("seen_recipe_ids", "去重集合变量"),
    ("recipe_id not in seen_recipe_ids", "去重条件判断"),
]

for check_text, description in recipe_checks:
    if check_text in recipe_content:
        print(f"   ✓ {description}: '{check_text}'")
    else:
        print(f"   ✗ {description}: 未找到 '{check_text}'")

print("\n4. 检查顶部状态栏...")

with open("ui/main_window.py", "r", encoding="utf-8") as f:
    main_content = f.read()

top_status_checks = [
    ("_create_top_status_bar", "顶部状态栏创建函数"),
    ("_update_top_stamina_display", "顶部体力更新函数"),
    ("_update_top_gold_display", "顶部金币更新函数"),
    ("_update_top_catalog_display", "顶部图鉴更新函数"),
    ("_on_preview_synthesis", "预览合成函数"),
]

for check_text, description in top_status_checks:
    if check_text in main_content:
        print(f"   ✓ {description}: '{check_text}'")
    else:
        print(f"   ✗ {description}: 未找到 '{check_text}'")

print("\n5. 检查商店购买逻辑...")

with open("game/shop_system.py", "r", encoding="utf-8") as f:
    shop_system_content = f.read()

shop_system_checks = [
    ("can_buy", "购买检查函数"),
    ("stock < quantity", "库存检查"),
    ("gold < total_cost", "金币检查"),
    ("shop_item.stock -= quantity", "库存扣除"),
    ("spend_gold", "金币扣除"),
]

for check_text, description in shop_system_checks:
    if check_text in shop_system_content:
        print(f"   ✓ {description}: '{check_text}'")
    else:
        print(f"   ✗ {description}: 未找到 '{check_text}'")

print("\n6. 检查合成逻辑...")

with open("game/game_board.py", "r", encoding="utf-8") as f:
    game_board_content = f.read()

game_board_checks = [
    ("add_item_to_grid", "添加物品到网格"),
    ("find_empty_slot", "查找空位"),
    ("perform_synthesis", "执行合成"),
    ("synthesis_slots_data", "合成槽数据"),
]

for check_text, description in game_board_checks:
    if check_text in game_board_content:
        print(f"   ✓ {description}: '{check_text}'")
    else:
        print(f"   ✗ {description}: 未找到 '{check_text}'")

print("\n" + "=" * 60)
print("修改验证完成")
print("=" * 60)
print("""

主要修改总结：

1. **主窗口布局修改 (main_window.py):**
   - 添加了顶部状态栏 (_create_top_status_bar)
   - 包含体力条、金币显示、图鉴完成度
   - 添加了预览合成按钮的回调函数 (_on_preview_synthesis)
   - 更新了事件监听器来同时更新顶部和底部状态栏

2. **合成面板修改 (synthesis_panel.py):**
   - 添加了明确的提示文字："【 合成槽 - 拖拽物品到此格合成 】"
   - 添加了"【 合成预览 】"区域
   - 按钮文字修改：
     * "合成" → "✨ 执行合成"
     * "清空" → "🗑️ 清空合成槽"
     * 新增"🔍 预览合成结果"按钮
   - 添加了 on_preview_click 回调

3. **商店面板修改 (shop_panel.py):**
   - 按钮文字修改："刷新" → "🔄 刷新商店"
   - 添加了按钮样式：橙色背景、加粗字体

4. **配方面板修改 (recipe_panel.py):**
   - 添加了去重逻辑：使用 seen_recipe_ids 集合
   - update_recipes: 过滤重复的 recipe_id
   - add_recipe: 检查是否已存在

5. **商店系统逻辑 (shop_system.py):**
   - can_buy: 检查库存和金币
   - buy_item: 扣除金币、减少库存、保存数据

运行游戏：python main.py
""")
