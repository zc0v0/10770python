import matplotlib.pyplot as plt
from matplotlib import font_manager
import os
import sys


def get_system_chinese_font():
    common_fonts = [
        'SimHei',
        'Microsoft YaHei',
        'Microsoft YaHei UI',
        'SimSun',
        'NSimSun',
        'FangSong',
        'KaiTi',
        'Arial Unicode MS',
        'Noto Sans CJK SC',
        'WenQuanYi Zen Hei',
        'WenQuanYi Micro Hei',
        'STSong',
        'STHeiti',
        'STKaiti',
    ]
    
    font_names = [f.name for f in font_manager.fontManager.ttflist]
    
    for font in common_fonts:
        if font in font_names:
            return font
    
    for font in font_names:
        if any(cn in font for cn in ['Hei', 'Song', 'Kai', 'Fang', 'YaHei', 'CJK', 'Zen', 'ST']):
            return font
    
    return None


def setup_chinese_font():
    chinese_font = get_system_chinese_font()
    
    if chinese_font:
        plt.rcParams['font.sans-serif'] = [chinese_font] + plt.rcParams['font.sans-serif']
        plt.rcParams['font.family'] = 'sans-serif'
    else:
        plt.rcParams['font.sans-serif'] = ['DejaVu Sans']
        plt.rcParams['font.family'] = 'sans-serif'
    
    plt.rcParams['axes.unicode_minus'] = False
    
    return chinese_font
