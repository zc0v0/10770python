import sys

if __name__ == "__main__":
    print("这是一个包模块，不能直接运行。")
    print("请运行主程序: python main.py")
    sys.exit(1)

from .font_config import setup_chinese_font, get_system_chinese_font

__all__ = ['setup_chinese_font', 'get_system_chinese_font']
