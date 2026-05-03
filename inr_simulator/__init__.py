import sys

if __name__ == "__main__":
    print("这是一个包模块，不能直接运行。")
    print("请运行主程序: python main.py")
    sys.exit(1)

from .models import InsectColony, Insect, InRPathway
from .gui import BioSimulatorGUI
from .utils import setup_chinese_font

__version__ = '1.0.0'

__all__ = ['InsectColony', 'Insect', 'InRPathway', 'BioSimulatorGUI', 'setup_chinese_font']
