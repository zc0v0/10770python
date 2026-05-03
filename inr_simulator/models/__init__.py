import sys

if __name__ == "__main__":
    print("这是一个包模块，不能直接运行。")
    print("请运行主程序: python main.py")
    sys.exit(1)

from .pathway import InRPathway
from .insect import Insect, GrowthStage, Caste
from .colony import InsectColony, ColonyStatus

__all__ = ['InRPathway', 'Insect', 'GrowthStage', 'Caste', 'InsectColony', 'ColonyStatus']
