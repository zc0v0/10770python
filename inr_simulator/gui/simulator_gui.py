import tkinter as tk
from tkinter import ttk
import threading
import time
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass

import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from ..models import InsectColony, ColonyStatus
from ..utils import setup_chinese_font


@dataclass
class AlertThresholds:
    OVERNUTRITION: float = 0.7
    UNDERNUTRITION: float = 0.2
    HIGH_TOR: float = 0.8
    LOW_TOR: float = 0.2


@dataclass
class VisualConfig:
    WINDOW_SIZE: str = "1400x900"
    FIGURE_SIZE: Tuple[int, int] = (10, 8)
    FIGURE_DPI: int = 100
    PATHWAY_CANVAS_WIDTH: int = 1200
    PATHWAY_CANVAS_HEIGHT: int = 150
    MAX_ALERT_LINES: int = 20
    
    COLORS: Dict[str, str] = None
    
    def __post_init__(self):
        if self.COLORS is None:
            self.COLORS = {
                'larva': '#FFE4B5',
                'queen': '#FFB6C1',
                'worker': '#87CEEB',
                'nutrition': 'g-',
                'inr': 'r-',
                'tor': 'purple',
                'population': 'b-',
                'activate': 'green',
                'inhibit': 'red',
            }


class GraphManager:
    def __init__(self, fig: Figure):
        self.fig = fig
        self._setup_axes()

    def _setup_axes(self):
        self.ax1 = self.fig.add_subplot(2, 2, 1)
        self.ax2 = self.fig.add_subplot(2, 2, 2)
        self.ax3 = self.fig.add_subplot(2, 2, 3)
        self.ax4 = self.fig.add_subplot(2, 2, 4)
        
        self._set_titles()
        self.fig.tight_layout()

    def _set_titles(self):
        titles = [
            (self.ax1, "种群数量变化", "个体数", "时间步"),
            (self.ax2, "营养与通路状态", "水平", "时间步"),
            (self.ax3, "阶级与发育阶段分布", "数量", "时间步"),
            (self.ax4, "InR通路信号级联", "激活水平", "时间步"),
        ]
        
        for ax, title, ylabel, xlabel in titles:
            ax.set_title(title)
            ax.set_ylabel(ylabel)
            ax.set_xlabel(xlabel)

    def update(self, history: Dict[str, List[Any]], colors: Dict[str, str]):
        for ax in [self.ax1, self.ax2, self.ax3, self.ax4]:
            ax.clear()
        
        self._update_population_graph(history, colors)
        self._update_nutrition_graph(history, colors)
        self._update_caste_graph(history, colors)
        self._update_pathway_graph(history, colors)
        
        self._set_titles()
        self.fig.tight_layout()

    def _update_population_graph(self, history: Dict, colors: Dict):
        if history.get('population'):
            self.ax1.plot(history['population'], colors['population'], label='总种群')
            self.ax1.legend(loc='upper left')
            self.ax1.grid(True, alpha=0.3)

    def _update_nutrition_graph(self, history: Dict, colors: Dict):
        if history.get('nutrition'):
            self.ax2.plot(history['nutrition'], colors['nutrition'], label='营养储备')
            self.ax2.plot(history['inr_activation'], colors['inr'], label='InR激活')
            self.ax2.plot(history['tor_activation'], colors['tor'], label='TOR激活')
            self.ax2.legend(loc='upper left')
            self.ax2.set_ylim(0, 1.1)
            self.ax2.grid(True, alpha=0.3)

    def _update_caste_graph(self, history: Dict, colors: Dict):
        if history.get('queen_count'):
            x = list(range(len(history['queen_count'])))
            self.ax3.stackplot(
                x,
                history['larva_count'],
                history['queen_count'],
                history['worker_count'],
                labels=['幼虫', '蜂王/母蝇', '工虫'],
                colors=[colors['larva'], colors['queen'], colors['worker']]
            )
            self.ax3.legend(loc='upper left')
            self.ax3.grid(True, alpha=0.3)

    def _update_pathway_graph(self, history: Dict, colors: Dict):
        if history.get('inr_activation') and len(history['inr_activation']) > 10:
            inr_data = history['inr_activation'][-100:]
            tor_data = history['tor_activation'][-100:]
            x = list(range(len(inr_data)))
            
            self.ax4.plot(x, inr_data, 'b-', label='InR受体', linewidth=2)
            self.ax4.plot(x, tor_data, 'r-', label='TOR复合物', linewidth=2)
            self.ax4.fill_between(x, inr_data, tor_data, alpha=0.2, color='purple')
            self.ax4.legend(loc='upper left')
            self.ax4.set_ylim(0, 1.1)
            self.ax4.grid(True, alpha=0.3)


class PathwayVisualizer:
    def __init__(self, canvas: tk.Canvas):
        self.canvas = canvas
        self._indicators: Dict[str, Tuple[int, int]] = {}
        self._arrows: List[int] = []
        
        self._draw_pathway_diagram()

    def _draw_pathway_diagram(self):
        self.canvas.delete("all")
        
        components = [
            ('营养输入', 100, 75, 'nutrition'),
            ('ILP/胰岛素', 250, 75, 'insulin'),
            ('InR受体', 400, 75, 'inr'),
            ('Akt激酶', 550, 75, 'akt'),
            ('TOR复合物', 700, 40, 'tor'),
            ('FOXO转录因子', 700, 110, 'foxo'),
            ('生长/生殖', 850, 40, 'growth'),
            ('寿命/抗逆', 850, 110, 'longevity')
        ]
        
        for name, x, y, key in components:
            rect = self.canvas.create_rectangle(
                x - 40, y - 20, x + 40, y + 20,
                fill='lightgray', outline='black'
            )
            self.canvas.create_text(x, y, text=name, font=('Arial', 9))
            indicator = self.canvas.create_oval(
                x - 5, y + 25, x + 5, y + 35,
                fill='gray', outline='black'
            )
            self._indicators[key] = (rect, indicator)
        
        arrows = [
            (140, 75, 210, 75, 'activate'),
            (290, 75, 360, 75, 'activate'),
            (440, 75, 510, 75, 'activate'),
            (550, 60, 700, 50, 'activate'),
            (550, 90, 700, 100, 'inhibit'),
            (700, 40, 810, 40, 'activate'),
            (700, 110, 810, 110, 'inhibit')
        ]
        
        self._arrows = []
        for x1, y1, x2, y2, atype in arrows:
            color = 'green' if atype == 'activate' else 'red'
            arrow = self.canvas.create_line(
                x1, y1, x2, y2, arrow=tk.LAST, fill=color, width=2
            )
            self._arrows.append(arrow)

    def update(self, status: ColonyStatus, colony: Optional[InsectColony]):
        pathway = None
        if colony and colony.insects:
            insect = colony.insects[-1]
            pathway = insect.inr_pathway.get_pathway_state()
        
        if not pathway:
            return
        
        levels = {
            'nutrition': status.nutrition,
            'insulin': pathway['insulin'],
            'inr': pathway['inr'],
            'akt': pathway['akt'],
            'tor': pathway['tor'],
            'foxo': 1.0 - pathway['foxo_inhibited'],
            'growth': pathway['tor'],
            'longevity': 1.0 - pathway['tor']
        }
        
        for key, (rect, indicator) in self._indicators.items():
            level = levels.get(key, 0.5)
            
            if level > 0.6:
                indicator_color = 'green'
            elif level > 0.3:
                indicator_color = 'yellow'
            else:
                indicator_color = 'red'
            
            self.canvas.itemconfig(indicator, fill=indicator_color)
            
            intensity = int(128 + 127 * level)
            if key in ['nutrition', 'insulin', 'inr', 'akt', 'tor', 'growth', 'longevity']:
                hex_color = f'#{intensity:02x}{int(max(0, intensity-50)):02x}80'
            else:
                hex_color = f'#80{intensity:02x}{intensity:02x}'
            
            self.canvas.itemconfig(rect, fill=hex_color)


class AlertManager:
    def __init__(self, text_widget: tk.Text, thresholds: AlertThresholds):
        self.text_widget = text_widget
        self.thresholds = thresholds

    def check_and_alert(self, status: ColonyStatus):
        alerts = self._generate_alerts(status)
        if alerts:
            self._add_alerts(alerts)

    def _generate_alerts(self, status: ColonyStatus) -> List[str]:
        alerts = []
        
        if status.nutrition_input > self.thresholds.OVERNUTRITION:
            alerts.append("警告: 营养过剩！TOR过度激活会加速衰老")
        elif status.nutrition_input < self.thresholds.UNDERNUTRITION:
            alerts.append("警告: 营养匮乏！生殖将受到抑制")
        
        if status.avg_tor > self.thresholds.HIGH_TOR:
            alerts.append("危险: TOR通路高度激活，种群寿命将缩短")
        elif status.avg_tor < self.thresholds.LOW_TOR:
            alerts.append("注意: TOR通路活性过低，生长繁殖受阻")
        
        if status.total == 0:
            alerts.append("种群已灭绝！请调整策略重新开始")
        
        return alerts

    def _add_alerts(self, alerts: List[str]):
        self.text_widget.config(state=tk.NORMAL)
        for alert in alerts:
            self.text_widget.insert(tk.END, alert + "\n")
        self.text_widget.see(tk.END)
        
        lines = int(self.text_widget.index('end-1c').split('.')[0])
        if lines > VisualConfig.MAX_ALERT_LINES:
            self.text_widget.delete('1.0', '5.0')
        
        self.text_widget.config(state=tk.DISABLED)

    def clear(self):
        self.text_widget.config(state=tk.NORMAL)
        self.text_widget.delete('1.0', tk.END)
        self.text_widget.config(state=tk.DISABLED)


class SimulationEngine:
    def __init__(self, colony_type: str = 'fly'):
        self.colony: Optional[InsectColony] = None
        self.running: bool = False
        self.speed: float = 1.0
        self.generation: int = 0
        self._lock = threading.Lock()
        
        self._setup_colony(colony_type)

    def _setup_colony(self, colony_type: str):
        with self._lock:
            self.colony = InsectColony(colony_type)
            self.generation = 0

    def get_status(self) -> ColonyStatus:
        with self._lock:
            return self.colony.get_status() if self.colony else ColonyStatus()

    def get_history(self) -> Dict[str, List]:
        with self._lock:
            return self.colony.get_history_dict() if self.colony else {}

    def set_nutrition_input(self, rate: float):
        with self._lock:
            if self.colony:
                self.colony.set_nutrition_input(rate)

    def set_temperature(self, temp: float):
        with self._lock:
            if self.colony:
                self.colony.set_temperature(temp)

    def switch_colony_type(self, colony_type: str):
        with self._lock:
            self._setup_colony(colony_type)

    def reset(self):
        with self._lock:
            if self.colony:
                self._setup_colony(self.colony.type.value)

    def start(self, speed: float):
        self.speed = speed
        self.running = True

    def stop(self):
        self.running = False

    def run_simulation_step(self):
        with self._lock:
            if self.colony and self.running:
                self.colony.update()
                self.generation += 1


class BioSimulatorGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        
        self._config = VisualConfig()
        self._thresholds = AlertThresholds()
        
        self._init_matplotlib()
        self._setup_window()
        
        self._engine = SimulationEngine('fly')
        self._simulation_thread: Optional[threading.Thread] = None
        
        self._create_widgets()
        self._initialize_colony('fly')

    def _init_matplotlib(self):
        setup_chinese_font()

    def _setup_window(self):
        self.root.title("InR基因通路生物调控模拟器")
        self.root.geometry(self._config.WINDOW_SIZE)

    def _create_widgets(self):
        self._create_control_panel()
        self._create_nutrition_panel()
        self._create_main_content()
        self._create_pathway_visualization()

    def _create_control_panel(self):
        control_frame = ttk.LabelFrame(self.root, text="控制面板", padding=10)
        control_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)
        
        colony_frame = ttk.Frame(control_frame)
        colony_frame.pack(side=tk.LEFT, padx=10)
        
        ttk.Label(colony_frame, text="选择种群类型:").pack(side=tk.LEFT)
        self._colony_type_var = tk.StringVar(value='fly')
        
        ttk.Radiobutton(
            colony_frame, text="蝇群", variable=self._colony_type_var,
            value='fly', command=self._on_colony_type_change
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Radiobutton(
            colony_frame, text="蜂群", variable=self._colony_type_var,
            value='bee', command=self._on_colony_type_change
        ).pack(side=tk.LEFT, padx=5)
        
        control_buttons_frame = ttk.Frame(control_frame)
        control_buttons_frame.pack(side=tk.LEFT, padx=20)
        
        self._start_btn = ttk.Button(
            control_buttons_frame, text="开始模拟",
            command=self._toggle_simulation
        )
        self._start_btn.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            control_buttons_frame, text="重置",
            command=self._reset_simulation
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Label(control_buttons_frame, text="速度:").pack(side=tk.LEFT, padx=5)
        
        self._speed_var = tk.DoubleVar(value=1.0)
        ttk.Combobox(
            control_buttons_frame, textvariable=self._speed_var,
            values=[0.5, 1.0, 2.0, 5.0], width=5
        ).pack(side=tk.LEFT, padx=5)

    def _create_nutrition_panel(self):
        nutrition_frame = ttk.LabelFrame(self.root, text="营养输入调节", padding=10)
        nutrition_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)
        
        ttk.Label(nutrition_frame, text="营养输入速率:").grid(
            row=0, column=0, padx=5, pady=5, sticky=tk.W
        )
        
        self._nutrition_scale = ttk.Scale(
            nutrition_frame, from_=0.0, to=1.0, orient=tk.HORIZONTAL,
            value=0.3, command=self._on_nutrition_change
        )
        self._nutrition_scale.grid(row=0, column=1, padx=5, pady=5, sticky=tk.EW)
        
        self._nutrition_label = ttk.Label(nutrition_frame, text="30%")
        self._nutrition_label.grid(row=0, column=2, padx=5, pady=5)
        
        ttk.Label(nutrition_frame, text="环境温度:").grid(
            row=1, column=0, padx=5, pady=5, sticky=tk.W
        )
        
        self._temp_scale = ttk.Scale(
            nutrition_frame, from_=15.0, to=35.0, orient=tk.HORIZONTAL,
            value=25.0, command=self._on_temperature_change
        )
        self._temp_scale.grid(row=1, column=1, padx=5, pady=5, sticky=tk.EW)
        
        self._temp_label = ttk.Label(nutrition_frame, text="25.0°C")
        self._temp_label.grid(row=1, column=2, padx=5, pady=5)
        
        hint_text = (
            "提示: 营养过剩(>70%)会导致TOR过度激活，加速衰老导致短寿；"
            "营养匮乏(<20%)会导致生殖停滞。保持动态平衡是关键！"
        )
        ttk.Label(
            nutrition_frame, text=hint_text, foreground='dark blue', wraplength=800
        ).grid(row=2, column=0, columnspan=3, padx=5, pady=10)
        
        nutrition_frame.columnconfigure(1, weight=1)

    def _create_main_content(self):
        main_content = ttk.Frame(self.root)
        main_content.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self._create_status_panel(main_content)
        self._create_graphs_panel(main_content)

    def _create_status_panel(self, parent: ttk.Frame):
        status_frame = ttk.LabelFrame(parent, text="种群状态", padding=10)
        status_frame.pack(side=tk.LEFT, fill=tk.Y, padx=5)
        
        self._status_labels: Dict[str, ttk.Label] = {}
        
        status_items = [
            ('total', '总个体数:'),
            ('queens', '蜂王/母蝇数:'),
            ('workers', '工虫数:'),
            ('larvae', '幼虫数:'),
            ('pupae', '蛹数:'),
            ('adults', '成虫数:'),
            ('nutrition', '营养储备:'),
            ('nutrition_input', '营养输入:'),
            ('temperature', '环境温度:'),
            ('avg_inr', '平均InR激活:'),
            ('avg_tor', '平均TOR激活:')
        ]
        
        for i, (key, label_text) in enumerate(status_items):
            ttk.Label(status_frame, text=label_text).grid(
                row=i, column=0, sticky=tk.W, padx=5, pady=2
            )
            self._status_labels[key] = ttk.Label(
                status_frame, text="0", font=('Arial', 10, 'bold')
            )
            self._status_labels[key].grid(
                row=i, column=1, sticky=tk.E, padx=5, pady=2
            )
        
        self._generation_label = ttk.Label(
            status_frame, text="世代: 0", font=('Arial', 12, 'bold')
        )
        self._generation_label.grid(
            row=len(status_items), column=0, columnspan=2, pady=10
        )
        
        alerts_text = tk.Text(status_frame, width=30, height=8, state=tk.DISABLED)
        alerts_text.grid(
            row=len(status_items) + 1, column=0, columnspan=2, pady=5
        )
        
        self._alert_manager = AlertManager(alerts_text, self._thresholds)

    def _create_graphs_panel(self, parent: ttk.Frame):
        graphs_frame = ttk.Frame(parent)
        graphs_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        self._fig = Figure(
            figsize=self._config.FIGURE_SIZE, 
            dpi=self._config.FIGURE_DPI
        )
        
        self._graph_manager = GraphManager(self._fig)
        
        self._canvas = FigureCanvasTkAgg(self._fig, master=graphs_frame)
        self._canvas.draw()
        self._canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def _create_pathway_visualization(self):
        pathway_frame = ttk.LabelFrame(self.root, text="InR通路可视化", padding=10)
        pathway_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=5)
        
        canvas = tk.Canvas(
            pathway_frame, 
            width=self._config.PATHWAY_CANVAS_WIDTH,
            height=self._config.PATHWAY_CANVAS_HEIGHT,
            bg='white'
        )
        canvas.pack(fill=tk.X)
        
        self._pathway_visualizer = PathwayVisualizer(canvas)

    def _initialize_colony(self, colony_type: str):
        self._engine.switch_colony_type(colony_type)
        self._update_display()

    def _on_colony_type_change(self):
        colony_type = self._colony_type_var.get()
        self._initialize_colony(colony_type)

    def _on_nutrition_change(self, value: str):
        val = float(value)
        self._nutrition_label.config(text=f"{int(val * 100)}%")
        self._engine.set_nutrition_input(val)

    def _on_temperature_change(self, value: str):
        val = float(value)
        self._temp_label.config(text=f"{val:.1f}°C")
        self._engine.set_temperature(val)

    def _toggle_simulation(self):
        if self._engine.running:
            self._engine.stop()
            self._start_btn.config(text="开始模拟")
        else:
            speed = self._speed_var.get()
            self._engine.start(speed)
            self._start_btn.config(text="暂停模拟")
            
            self._simulation_thread = threading.Thread(
                target=self._run_simulation_loop, daemon=True
            )
            self._simulation_thread.start()

    def _run_simulation_loop(self):
        while self._engine.running:
            self._engine.run_simulation_step()
            self.root.after(0, self._update_display)
            
            delay = max(0.02, 0.1 / self._engine.speed)
            time.sleep(delay)

    def _reset_simulation(self):
        self._engine.stop()
        self._start_btn.config(text="开始模拟")
        self._engine.reset()
        self._alert_manager.clear()
        self._update_display()

    def _update_display(self):
        status = self._engine.get_status()
        history = self._engine.get_history()
        
        self._update_status_labels(status)
        self._generation_label.config(text=f"世代: {self._engine.generation}")
        
        self._alert_manager.check_and_alert(status)
        
        if self._engine.colony:
            self._pathway_visualizer.update(status, self._engine.colony)
        
        self._graph_manager.update(history, self._config.COLORS)
        self._canvas.draw()

    def _update_status_labels(self, status: ColonyStatus):
        self._status_labels['total'].config(text=str(status.total))
        self._status_labels['queens'].config(text=str(status.queens))
        self._status_labels['workers'].config(text=str(status.workers))
        self._status_labels['larvae'].config(text=str(status.larvae))
        self._status_labels['pupae'].config(text=str(status.pupae))
        self._status_labels['adults'].config(text=str(status.adults))
        self._status_labels['nutrition'].config(text=f"{status.nutrition:.2%}")
        self._status_labels['nutrition_input'].config(text=f"{status.nutrition_input:.1%}")
        self._status_labels['temperature'].config(text=f"{status.temperature:.1f}°C")
        self._status_labels['avg_inr'].config(text=f"{status.avg_inr:.2%}")
        self._status_labels['avg_tor'].config(text=f"{status.avg_tor:.2%}")
