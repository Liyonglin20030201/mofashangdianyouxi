#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
魔法商店合成大作战
一款基于 Python tkinter 的合成类小游戏

核心玩法:
- 拖拽4x6物品网格中的物品到合成格进行合并
- 消耗体力值触发合成判定
- 解锁隐藏配方，完成图鉴收集
- 商店购买基础物品
"""

import tkinter as tk
import os
import sys


def check_python_version():
    if sys.version_info < (3, 6):
        print("错误: 需要 Python 3.6 或更高版本")
        print(f"当前版本: Python {sys.version_info.major}.{sys.version_info.minor}")
        return False
    return True


def check_config_files():
    config_dir = "config"
    required_files = [
        "items.json",
        "recipes.json",
        "shop_items.json",
        "game_config.json",
        "initial_grid.json"
    ]
    
    if not os.path.exists(config_dir):
        print(f"错误: 配置目录不存在: {config_dir}")
        return False
    
    for filename in required_files:
        filepath = os.path.join(config_dir, filename)
        if not os.path.exists(filepath):
            print(f"错误: 配置文件不存在: {filepath}")
            return False
    
    return True


def main():
    if not check_python_version():
        input("按回车键退出...")
        sys.exit(1)
    
    if not check_config_files():
        input("按回车键退出...")
        sys.exit(1)
    
    data_dir = "data"
    if not os.path.exists(data_dir):
        os.makedirs(data_dir, exist_ok=True)
        print(f"创建数据目录: {data_dir}")
    
    try:
        from ui.main_window import MainWindow
        
        root = tk.Tk()
        
        try:
            root.iconbitmap('icon.ico')
        except tk.TclError:
            pass
        
        app = MainWindow(root, config_dir="config", data_dir="data")
        
        print("=" * 50)
        print("   魔法商店合成大作战")
        print("   Magic Shop Synthesis Battle")
        print("=" * 50)
        print()
        print("游戏已启动！")
        print("玩法提示:")
        print("  1. 点击物品网格中的物品放入合成槽")
        print("  2. 点击'合成'按钮尝试合成")
        print("  3. 在商店购买基础物品")
        print("  4. 探索隐藏配方，完成图鉴收集")
        print()
        
        app.run()
        
    except Exception as e:
        print(f"错误: 游戏启动失败 - {e}")
        import traceback
        traceback.print_exc()
        input("按回车键退出...")
        sys.exit(1)


if __name__ == "__main__":
    main()
