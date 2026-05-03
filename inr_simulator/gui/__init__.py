import sys

if __name__ == "__main__":
    print("这是一个包模块，不能直接运行。")
    print("请运行主程序: python main.py")
    sys.exit(1)

from .simulator_gui import BioSimulatorGUI

__all__ = ['BioSimulatorGUI']
