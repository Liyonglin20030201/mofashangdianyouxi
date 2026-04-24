#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
魔法商店合成大作战 - 核心逻辑单元测试
"""

import json
import os
import sys
import tempfile
import shutil
from datetime import datetime, timedelta
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def test_item_manager():
    print("=" * 50)
    print("测试 1: ItemManager 物品管理器")
    print("=" * 50)
    
    from game.item_manager import ItemManager, ItemType, ItemRarity
    
    items_path = os.path.join("config", "items.json")
    manager = ItemManager(items_path)
    
    assert len(manager.get_all_items()) > 0, "物品数量应该大于0"
    print(f"✓ 加载了 {len(manager.get_all_items())} 个物品")
    
    water = manager.get_item("water")
    assert water is not None, "应该能找到'water'物品"
    print(f"✓ 找到物品: {water.name} ({water.item_id})")
    
    materials = manager.get_base_materials()
    assert len(materials) > 0, "应该有基础材料"
    print(f"✓ 基础材料数量: {len(materials)}")
    
    compounds = manager.get_compound_items()
    assert len(compounds) > 0, "应该有合成物品"
    print(f"✓ 合成物品数量: {len(compounds)}")
    
    rarity_color = manager.get_rarity_color(ItemRarity.COMMON)
    assert rarity_color is not None, "应该有稀有度颜色"
    print(f"✓ 普通稀有度颜色: {rarity_color}")
    
    print("✓ ItemManager 测试通过!\n")


def test_synthesis_engine():
    print("=" * 50)
    print("测试 2: SynthesisEngine 合成引擎")
    print("=" * 50)
    
    from game.item_manager import ItemManager
    from game.synthesis_engine import SynthesisEngine, SynthesisStatus, Recipe
    
    items_path = os.path.join("config", "items.json")
    recipes_path = os.path.join("config", "recipes.json")
    
    item_manager = ItemManager(items_path)
    engine = SynthesisEngine(recipes_path, item_manager)
    
    assert engine.get_total_recipes_count() > 0, "应该有配方"
    print(f"✓ 总配方数量: {engine.get_total_recipes_count()}")
    
    visible = engine.get_visible_recipes()
    hidden = engine.get_hidden_recipes()
    print(f"✓ 可见配方: {len(visible)}, 隐藏配方: {len(hidden)}")
    
    grid = [
        ["water", "water", "fire_crystal", "fire_crystal", None, None],
        [None, None, None, None, None, None],
        [None, None, None, None, None, None],
        [None, None, None, None, None, None]
    ]
    
    selected_slots = [(0, 0), (0, 1), (0, 2), (0, 3)]
    materials = engine.count_available_materials(grid, selected_slots)
    
    assert materials["water"] == 2, "应该有2个水"
    assert materials["fire_crystal"] == 2, "应该有2个火晶石"
    print(f"✓ 材料计数正确: water={materials['water']}, fire_crystal={materials['fire_crystal']}")
    
    unlocked_recipes = [r.recipe_id for r in engine.get_visible_recipes()]
    matching = engine.find_matching_recipes(materials, unlocked_recipes)
    
    assert len(matching) > 0, "应该找到匹配的配方"
    print(f"✓ 找到匹配配方: {matching[0].name}")
    
    test_grid = [
        ["water", "fire_crystal", None, None, None, None],
        [None, None, None, None, None, None],
        [None, None, None, None, None, None],
        [None, None, None, None, None, None]
    ]
    
    test_slots = [(0, 0), (0, 1)]
    result = engine.attempt_synthesis(test_grid, test_slots, unlocked_recipes)
    
    assert result.status == SynthesisStatus.FAILURE_NO_MATCH, "不匹配的材料应该失败"
    print(f"✓ 不匹配材料合成失败: {result.message}")
    
    water_recipe = engine.get_recipe("recipe_fire_water")
    assert water_recipe is not None, "应该能找到水火精华配方"
    print(f"✓ 配方信息: {water_recipe.name}, 产出: {water_recipe.output}")
    
    print("✓ SynthesisEngine 测试通过!\n")


def test_data_storage():
    print("=" * 50)
    print("测试 3: DataStorage 数据存储")
    print("=" * 50)
    
    from game.data_storage import DataStorage, EventSystem, GameEventType, UserData
    
    temp_dir = tempfile.mkdtemp()
    test_save_path = os.path.join(temp_dir, "test_save.json")
    
    try:
        event_system = EventSystem()
        storage = DataStorage(test_save_path, event_system)
        
        initial_grid = [
            ["water", None],
            [None, "fire_crystal"]
        ]
        
        user_data = storage.create_new_save(
            initial_grid=initial_grid,
            initial_stamina=50,
            initial_gold=100,
            default_recipes=["recipe_1", "recipe_2"]
        )
        
        assert user_data.stamina == 50, "体力应该是50"
        assert user_data.gold == 100, "金币应该是100"
        print(f"✓ 用户数据创建成功: 体力={user_data.stamina}, 金币={user_data.gold}")
        
        storage.update_stamina(30)
        assert storage.get_user_data().stamina == 30, "体力更新后应该是30"
        print(f"✓ 体力更新成功: 30")
        
        storage.update_gold(150)
        assert storage.get_user_data().gold == 150, "金币更新后应该是150"
        print(f"✓ 金币更新成功: 150")
        
        added = storage.add_gold(50)
        assert added == 200, "添加金币后应该是200"
        print(f"✓ 添加金币成功: 200")
        
        spent = storage.spend_gold(100)
        assert spent == True, "花费100金币应该成功"
        assert storage.get_user_data().gold == 100, "剩余金币应该是100"
        print(f"✓ 花费金币成功: 剩余100")
        
        storage.increment_synthesis_count("recipe_fire_water")
        storage.increment_synthesis_count("recipe_fire_water")
        
        count = storage.get_recipe_synthesis_count("recipe_fire_water")
        assert count == 2, "配方合成次数应该是2"
        print(f"✓ 合成次数计数正确: recipe_fire_water = {count}")
        
        unlocked = storage.unlock_recipe("recipe_hidden_1")
        assert unlocked == True, "应该解锁新配方"
        assert storage.is_recipe_unlocked("recipe_hidden_1") == True, "配方应该已解锁"
        print(f"✓ 配方解锁成功: recipe_hidden_1")
        
        saved = storage.save_game()
        assert saved == True, "存档应该成功"
        print(f"✓ 游戏保存成功")
        
        new_storage = DataStorage(test_save_path, EventSystem())
        loaded = new_storage.load_game()
        assert loaded == True, "加载存档应该成功"
        
        loaded_data = new_storage.get_user_data()
        assert loaded_data.stamina == 30, "加载后的体力应该是30"
        assert loaded_data.gold == 100, "加载后的金币应该是100"
        print(f"✓ 存档加载成功: 体力={loaded_data.stamina}, 金币={loaded_data.gold}")
        
        print("✓ DataStorage 测试通过!\n")
        
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_event_system():
    print("=" * 50)
    print("测试 4: EventSystem 事件系统")
    print("=" * 50)
    
    from game.data_storage import EventSystem, GameEvent, GameEventType
    
    event_system = EventSystem()
    
    received_events = []
    
    def test_listener(event: GameEvent):
        received_events.append(event)
    
    event_system.subscribe(GameEventType.GOLD_CHANGED, test_listener)
    
    event_system.emit(GameEventType.GOLD_CHANGED, {"old_gold": 100, "new_gold": 150})
    
    assert len(received_events) == 1, "应该接收到1个事件"
    assert received_events[0].event_type == GameEventType.GOLD_CHANGED, "事件类型应该正确"
    assert received_events[0].data["new_gold"] == 150, "事件数据应该正确"
    print(f"✓ 事件接收正确: {received_events[0].data}")
    
    event_system.unsubscribe(GameEventType.GOLD_CHANGED, test_listener)
    
    received_events.clear()
    event_system.emit(GameEventType.GOLD_CHANGED, {})
    assert len(received_events) == 0, "取消订阅后不应该接收事件"
    print(f"✓ 取消订阅成功")
    
    print("✓ EventSystem 测试通过!\n")


def test_stamina_system():
    print("=" * 50)
    print("测试 5: StaminaSystem 体力系统")
    print("=" * 50)
    
    from game.data_storage import DataStorage, EventSystem, UserData
    from game.stamina_system import StaminaSystem
    
    temp_dir = tempfile.mkdtemp()
    test_save_path = os.path.join(temp_dir, "test_stamina.json")
    
    try:
        event_system = EventSystem()
        storage = DataStorage(test_save_path, event_system)
        
        initial_grid = [[None]]
        storage.create_new_save(
            initial_grid=initial_grid,
            initial_stamina=100,
            initial_gold=50
        )
        
        stamina_system = StaminaSystem(
            data_storage=storage,
            max_stamina=100,
            recovery_minutes=5,
            recovery_amount=1,
            synthesis_cost=1
        )
        
        assert stamina_system.get_current_stamina() == 100, "初始体力应该是100"
        assert stamina_system.get_max_stamina() == 100, "最大体力应该是100"
        print(f"✓ 初始体力正确: {stamina_system.get_current_stamina()}/{stamina_system.get_max_stamina()}")
        
        assert stamina_system.get_stamina_percentage() == 100.0, "体力百分比应该是100%"
        print(f"✓ 体力百分比正确: {stamina_system.get_stamina_percentage()}%")
        
        assert stamina_system.can_synthesize() == True, "体力充足时应该可以合成"
        print(f"✓ 体力充足，可以合成")
        
        consumed = stamina_system.consume_stamina_for_synthesis()
        assert consumed == True, "消耗体力应该成功"
        assert stamina_system.get_current_stamina() == 99, "消耗后体力应该是99"
        print(f"✓ 消耗体力成功: 99")
        
        added = stamina_system.add_stamina(5)
        assert added == 100, "添加5点后应该回到100"
        print(f"✓ 添加体力成功: {added}")
        
        user_data = storage.get_user_data()
        user_data.stamina = 50
        storage.update_stamina(50)
        
        next_recovery = stamina_system.get_next_recovery_time()
        assert next_recovery is not None, "应该有下次恢复时间"
        print(f"✓ 下次恢复时间: {next_recovery}")
        
        time_until = stamina_system.get_time_until_next_recovery()
        assert time_until is not None, "应该有恢复倒计时"
        print(f"✓ 恢复倒计时: {time_until}")
        
        print("✓ StaminaSystem 测试通过!\n")
        
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_recipe_unlocker():
    print("=" * 50)
    print("测试 6: RecipeUnlocker 配方解锁器")
    print("=" * 50)
    
    from game.item_manager import ItemManager
    from game.synthesis_engine import SynthesisEngine
    from game.recipe_unlocker import RecipeUnlocker
    from game.data_storage import DataStorage, EventSystem
    
    temp_dir = tempfile.mkdtemp()
    test_save_path = os.path.join(temp_dir, "test_recipe.json")
    
    try:
        items_path = os.path.join("config", "items.json")
        recipes_path = os.path.join("config", "recipes.json")
        
        item_manager = ItemManager(items_path)
        synthesis_engine = SynthesisEngine(recipes_path, item_manager)
        
        event_system = EventSystem()
        storage = DataStorage(test_save_path, event_system)
        
        default_recipes = [r.recipe_id for r in synthesis_engine.get_visible_recipes()]
        
        initial_grid = [[None] * 6 for _ in range(4)]
        storage.create_new_save(
            initial_grid=initial_grid,
            initial_stamina=100,
            initial_gold=50,
            default_recipes=default_recipes
        )
        
        recipe_unlocker = RecipeUnlocker(synthesis_engine, storage)
        
        catalog = recipe_unlocker.get_catalog_completion()
        assert catalog["total_count"] > 0, "应该有总配方数"
        assert catalog["unlocked_count"] > 0, "应该有已解锁配方"
        print(f"✓ 图鉴信息: {catalog['unlocked_count']}/{catalog['total_count']} = {catalog['percentage']:.1f}%")
        
        hidden_recipes = synthesis_engine.get_hidden_recipes()
        print(f"✓ 隐藏配方数量: {len(hidden_recipes)}")
        
        if hidden_recipes:
            first_hidden = hidden_recipes[0]
            result = recipe_unlocker.check_recipe_unlock(first_hidden.recipe_id)
            print(f"✓ 配方 '{first_hidden.name}' 解锁状态: should_unlock={result.should_unlock}")
        
        user_data = storage.get_user_data()
        original_count = user_data.total_synthesis_count
        
        user_data.total_synthesis_count = 100
        storage.increment_synthesis_count("recipe_magic_book")
        storage.increment_synthesis_count("recipe_magic_book")
        storage.increment_synthesis_count("recipe_magic_book")
        storage.increment_synthesis_count("recipe_magic_book")
        storage.increment_synthesis_count("recipe_magic_book")
        
        newly_unlocked = recipe_unlocker.try_unlock_eligible_recipes()
        if newly_unlocked:
            print(f"✓ 解锁了新配方: {newly_unlocked}")
        else:
            print(f"✓ 暂无可解锁的配方")
        
        progress = recipe_unlocker.get_all_unlock_progress()
        print(f"✓ 所有配方解锁进度: {len(progress)} 个隐藏配方")
        
        catalog = recipe_unlocker.get_catalog_completion()
        print(f"✓ 最终图鉴完成度: {catalog['percentage']:.1f}%")
        
        print("✓ RecipeUnlocker 测试通过!\n")
        
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_shop_system():
    print("=" * 50)
    print("测试 7: ShopSystem 商店系统")
    print("=" * 50)
    
    from game.item_manager import ItemManager
    from game.shop_system import ShopSystem, ShopItem
    from game.data_storage import DataStorage, EventSystem
    
    temp_dir = tempfile.mkdtemp()
    test_save_path = os.path.join(temp_dir, "test_shop.json")
    
    try:
        items_path = os.path.join("config", "items.json")
        shop_path = os.path.join("config", "shop_items.json")
        
        item_manager = ItemManager(items_path)
        
        event_system = EventSystem()
        storage = DataStorage(test_save_path, event_system)
        
        initial_grid = [[None] * 6 for _ in range(4)]
        storage.create_new_save(
            initial_grid=initial_grid,
            initial_stamina=100,
            initial_gold=200
        )
        
        shop_system = ShopSystem(
            data_storage=storage,
            item_manager=item_manager,
            shop_config_path=shop_path
        )
        
        assert len(shop_system.base_shop_items) > 0, "应该有基础商店物品"
        print(f"✓ 基础商店物品数量: {len(shop_system.base_shop_items)}")
        
        shop_items = shop_system.refresh_shop(force=True)
        assert len(shop_items) > 0, "刷新后应该有物品"
        print(f"✓ 当前商店物品数量: {len(shop_items)}")
        
        for item in shop_items:
            print(f"  - {item.item_id}: 价格={item.buy_price}, 库存={item.stock}")
        
        first_item = shop_items[0] if shop_items else None
        if first_item:
            can_buy, reason = shop_system.can_buy(first_item.item_id, 1)
            print(f"✓ 购买检查 '{first_item.item_id}': can_buy={can_buy}, reason={reason}")
            
            if can_buy:
                user_data = storage.get_user_data()
                old_gold = user_data.gold
                
                success, message, cost = shop_system.buy_item(first_item.item_id, 1)
                print(f"✓ 购买结果: success={success}, message={message}, cost={cost}")
                
                if success:
                    new_gold = storage.get_user_data().gold
                    assert new_gold == old_gold - cost, "金币应该减少"
                    print(f"✓ 金币变化: {old_gold} -> {new_gold}")
        
        next_refresh = shop_system.get_next_refresh_time()
        print(f"✓ 下次刷新时间: {next_refresh}")
        
        time_until = shop_system.get_time_until_refresh()
        print(f"✓ 刷新倒计时: {time_until}")
        
        print("✓ ShopSystem 测试通过!\n")
        
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_game_board():
    print("=" * 50)
    print("测试 8: GameBoard 游戏面板")
    print("=" * 50)
    
    from game.item_manager import ItemManager
    from game.synthesis_engine import SynthesisEngine
    from game.recipe_unlocker import RecipeUnlocker
    from game.stamina_system import StaminaSystem
    from game.shop_system import ShopSystem
    from game.game_board import GameBoard
    from game.data_storage import DataStorage, EventSystem
    
    temp_dir = tempfile.mkdtemp()
    test_save_path = os.path.join(temp_dir, "test_board.json")
    
    try:
        items_path = os.path.join("config", "items.json")
        recipes_path = os.path.join("config", "recipes.json")
        shop_path = os.path.join("config", "shop_items.json")
        game_config_path = os.path.join("config", "game_config.json")
        
        with open(game_config_path, 'r', encoding='utf-8') as f:
            game_config = json.load(f)
        
        item_manager = ItemManager(items_path)
        synthesis_engine = SynthesisEngine(recipes_path, item_manager)
        
        event_system = EventSystem()
        storage = DataStorage(test_save_path, event_system)
        
        default_recipes = [r.recipe_id for r in synthesis_engine.get_visible_recipes()]
        
        initial_grid = [
            ["water", "fire_crystal", "earth_stone", "wind_essence", "plant_herb", "water"],
            ["fire_crystal", "earth_stone", "wind_essence", "plant_herb", "water", "fire_crystal"],
            ["earth_stone", "wind_essence", "plant_herb", "water", "fire_crystal", "earth_stone"],
            ["wind_essence", "plant_herb", "water", "fire_crystal", "earth_stone", None]
        ]
        
        storage.create_new_save(
            initial_grid=initial_grid,
            initial_stamina=100,
            initial_gold=50,
            default_recipes=default_recipes
        )
        
        stamina_system = StaminaSystem(
            data_storage=storage,
            max_stamina=game_config["max_stamina"],
            recovery_minutes=game_config["stamina_recovery_minutes"],
            recovery_amount=game_config["stamina_recovery_amount"],
            synthesis_cost=game_config["synthesis_stamina_cost"]
        )
        
        recipe_unlocker = RecipeUnlocker(synthesis_engine, storage)
        
        shop_system = ShopSystem(
            data_storage=storage,
            item_manager=item_manager,
            shop_config_path=shop_path
        )
        
        game_board = GameBoard(
            item_manager=item_manager,
            synthesis_engine=synthesis_engine,
            recipe_unlocker=recipe_unlocker,
            stamina_system=stamina_system,
            data_storage=storage,
            shop_system=shop_system,
            grid_rows=4,
            grid_columns=6,
            synthesis_slots=5
        )
        
        grid = game_board.get_grid()
        assert len(grid) == 4, "应该有4行"
        assert len(grid[0]) == 6, "每行应该有6列"
        print(f"✓ 网格尺寸正确: 4x6")
        
        item_at_0_0 = game_board.get_item_at(0, 0)
        assert item_at_0_0 == "water", "(0,0)应该是water"
        print(f"✓ 物品位置正确: (0,0) = {item_at_0_0}")
        
        game_board.set_item_at(0, 0, "fire_crystal")
        assert game_board.get_item_at(0, 0) == "fire_crystal", "设置后应该是fire_crystal"
        print(f"✓ 设置物品成功: (0,0) = fire_crystal")
        
        empty_slot = game_board.find_empty_slot()
        assert empty_slot is not None, "应该有空位置"
        print(f"✓ 空位置: {empty_slot}")
        
        success, position = game_board.add_item_to_grid("light_particle")
        assert success == True, "添加物品应该成功"
        print(f"✓ 添加物品成功: position={position}")
        
        preview_result, message = game_board.preview_synthesis()
        print(f"✓ 空合成槽预览: message={message}")
        
        recent_recipes = game_board.get_recently_unlocked_recipes(3)
        print(f"✓ 最近解锁配方数量: {len(recent_recipes)}")
        
        catalog = game_board.get_catalog_info()
        print(f"✓ 图鉴信息: {catalog['unlocked_count']}/{catalog['total_count']} = {catalog['percentage']:.1f}%")
        
        print("✓ GameBoard 测试通过!\n")
        
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def main():
    print("=" * 60)
    print("   魔法商店合成大作战 - 核心逻辑测试")
    print("=" * 60)
    print()
    
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    tests = [
        test_item_manager,
        test_synthesis_engine,
        test_data_storage,
        test_event_system,
        test_stamina_system,
        test_recipe_unlocker,
        test_shop_system,
        test_game_board,
    ]
    
    passed = 0
    failed = 0
    
    for test_func in tests:
        try:
            test_func()
            passed += 1
        except Exception as e:
            print(f"✗ 测试失败: {test_func.__name__}")
            print(f"  错误: {e}")
            import traceback
            traceback.print_exc()
            print()
            failed += 1
    
    print("=" * 60)
    print("   测试结果汇总")
    print("=" * 60)
    print(f"通过: {passed}")
    print(f"失败: {failed}")
    print(f"总计: {len(tests)}")
    
    if failed == 0:
        print("\n✓ 所有测试通过! 游戏核心逻辑正常工作。")
        print("\n启动游戏命令: python main.py")
        return 0
    else:
        print("\n✗ 部分测试失败，请检查错误信息。")
        return 1


if __name__ == "__main__":
    sys.exit(main())
