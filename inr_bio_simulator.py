import tkinter as tk
from tkinter import ttk, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import random
import math
from collections import deque
import threading
import time

class InRPathway:
    def __init__(self):
        self.insulin_level = 0.0
        self.inr_activation = 0.0
        self.akt_activation = 0.0
        self.tor_activation = 0.0
        self.foxo_inhibition = 0.0
        
        self.delay_buffer_ilp = deque(maxlen=20)
        self.delay_buffer_inr = deque(maxlen=15)
        self.delay_buffer_akt = deque(maxlen=10)
        
        for _ in range(20):
            self.delay_buffer_ilp.append(0.0)
        for _ in range(15):
            self.delay_buffer_inr.append(0.0)
        for _ in range(10):
            self.delay_buffer_akt.append(0.0)
    
    def update(self, nutrition_level, temperature=25.0):
        temp_factor = 1.0 + (temperature - 25) * 0.02
        
        ilp_production = nutrition_level * 0.3 * temp_factor
        self.delay_buffer_ilp.append(ilp_production)
        delayed_ilp = sum(list(self.delay_buffer_ilp)[-5:]) / 5
        
        self.insulin_level = delayed_ilp
        
        inr_response = self.sigmoid_response(self.insulin_level, threshold=0.3, steepness=8)
        self.delay_buffer_inr.append(inr_response)
        delayed_inr = sum(list(self.delay_buffer_inr)[-4:]) / 4
        self.inr_activation = delayed_inr
        
        akt_response = self.sigmoid_response(self.inr_activation, threshold=0.2, steepness=10)
        self.delay_buffer_akt.append(akt_response)
        delayed_akt = sum(list(self.delay_buffer_akt)[-3:]) / 3
        self.akt_activation = delayed_akt
        
        self.tor_activation = self.sigmoid_response(self.akt_activation, threshold=0.25, steepness=12)
        
        self.foxo_inhibition = self.akt_activation
        
    def sigmoid_response(self, x, threshold=0.5, steepness=10):
        return 1.0 / (1.0 + math.exp(-steepness * (x - threshold)))
    
    def get_pathway_state(self):
        return {
            'insulin': self.insulin_level,
            'inr': self.inr_activation,
            'akt': self.akt_activation,
            'tor': self.tor_activation,
            'foxo_inhibited': self.foxo_inhibition
        }


class Insect:
    def __init__(self, insect_type='fly', caste='worker'):
        self.type = insect_type
        self.caste = caste
        self.age = 0
        self.max_age = self.get_initial_max_age()
        self.is_alive = True
        self.reproductive_ready = False
        self.energy_reserve = 0.5
        
        self.inr_pathway = InRPathway()
        
        self.growth_stage = 'larva'
        self.larval_duration = 10 if insect_type == 'fly' else 20
        self.pupal_duration = 5 if insect_type == 'fly' else 10
        
        self.caste_determined = False
        self.juvenile_hormone = 0.5
        self.ecdysone = 0.0
        
    def get_initial_max_age(self):
        if self.type == 'fly':
            base_age = 60
            if self.caste == 'queen':
                return base_age * 2
            return base_age
        else:
            base_age = 180
            if self.caste == 'queen':
                return base_age * 5
            return base_age
    
    def update(self, nutrition_level, population_density=1.0, temperature=25.0):
        if not self.is_alive:
            return
        
        self.age += 1
        self.inr_pathway.update(nutrition_level, temperature)
        
        pathway = self.inr_pathway.get_pathway_state()
        
        if nutrition_level > 0.3:
            self.energy_reserve = min(1.0, self.energy_reserve + 0.05 * nutrition_level)
        else:
            self.energy_reserve = max(0.0, self.energy_reserve - 0.02)
        
        tor_effect = pathway['tor']
        foxo_effect = 1.0 - pathway['foxo_inhibited']
        
        aging_rate = 1.0 + tor_effect * 0.8 - foxo_effect * 0.3
        overnutrition_penalty = max(0, nutrition_level - 0.7) * 2.0
        aging_rate += overnutrition_penalty
        
        undernutrition_penalty = max(0, 0.2 - nutrition_level) * 3.0
        
        if self.growth_stage == 'larva':
            self.larval_development(nutrition_level, pathway)
        elif self.growth_stage == 'pupa':
            self.pupal_development()
        else:
            self.aging_effects = aging_rate
            
            if nutrition_level < 0.15:
                self.energy_reserve -= 0.05
                if self.energy_reserve < 0.1:
                    self.is_alive = False
                    return
            
            if self.age >= self.max_age * (0.5 + 0.5 * (1.0 - tor_effect * 0.3)):
                survival_chance = 1.0 - (self.age / self.max_age) * (1.0 + tor_effect * 0.5)
                survival_chance *= (1.0 + foxo_effect * 0.3)
                if random.random() > max(0.1, survival_chance):
                    self.is_alive = False
                    return
            
            self.reproductive_physiology(nutrition_level, pathway)
    
    def larval_development(self, nutrition_level, pathway):
        if nutrition_level > 0.3:
            self.juvenile_hormone = min(1.0, self.juvenile_hormone + 0.02 * nutrition_level)
        else:
            self.juvenile_hormone = max(0.0, self.juvenile_hormone - 0.03)
        
        if pathway['tor'] > 0.5 and self.juvenile_hormone > 0.6:
            self.ecdysone += 0.02
        
        if self.age >= self.larval_duration:
            critical_weight = 0.6
            if self.energy_reserve >= critical_weight:
                self.growth_stage = 'pupa'
                
                if not self.caste_determined:
                    if self.type == 'bee':
                        if nutrition_level > 0.7 and self.juvenile_hormone > 0.7:
                            self.caste = 'queen'
                            self.max_age *= 5
                        else:
                            self.caste = 'worker'
                    else:
                        if nutrition_level > 0.6 and random.random() < 0.3:
                            self.caste = 'queen'
                            self.max_age *= 2
                    self.caste_determined = True
            else:
                if self.age > self.larval_duration * 1.5:
                    self.is_alive = False
    
    def pupal_development(self):
        if self.age >= self.larval_duration + self.pupal_duration:
            self.growth_stage = 'adult'
            if self.caste == 'queen' or (self.type == 'fly' and random.random() < 0.1):
                self.reproductive_ready = True
    
    def reproductive_physiology(self, nutrition_level, pathway):
        if self.caste == 'queen':
            if pathway['tor'] > 0.4 and nutrition_level > 0.4:
                self.reproductive_ready = True
            else:
                self.reproductive_ready = False
        elif self.caste == 'worker':
            if self.type == 'bee':
                self.reproductive_ready = False
            else:
                if pathway['tor'] > 0.5 and nutrition_level > 0.5:
                    self.reproductive_ready = True
                else:
                    self.reproductive_ready = False


class InsectColony:
    def __init__(self, colony_type='fly', initial_size=20):
        self.type = colony_type
        self.insects = []
        self.nutrition_pool = 0.5
        self.nutrition_input_rate = 0.3
        self.temperature = 25.0
        
        self.history = {
            'population': [],
            'nutrition': [],
            'queen_count': [],
            'worker_count': [],
            'larva_count': [],
            'avg_lifespan': [],
            'inr_activation': [],
            'tor_activation': []
        }
        
        for _ in range(initial_size):
            insect = Insect(colony_type, 'worker')
            insect.age = random.randint(20, 40)
            insect.growth_stage = 'adult'
            self.insects.append(insect)
        
        if colony_type == 'bee':
            queen = Insect(colony_type, 'queen')
            queen.age = 50
            queen.growth_stage = 'adult'
            queen.reproductive_ready = True
            self.insects.append(queen)
    
    def set_nutrition_input(self, rate):
        self.nutrition_input_rate = max(0.0, min(1.0, rate))
    
    def set_temperature(self, temp):
        self.temperature = max(15.0, min(35.0, temp))
    
    def update(self):
        self.nutrition_pool += self.nutrition_input_rate * 0.1
        self.nutrition_pool = max(0.0, min(1.0, self.nutrition_pool))
        
        population_size = len(self.insects)
        consumption_rate = 0.002 * population_size
        self.nutrition_pool = max(0.0, self.nutrition_pool - consumption_rate)
        
        effective_nutrition = self.nutrition_pool
        if population_size > 50:
            density_factor = 50 / population_size
            effective_nutrition *= density_factor
        
        for insect in self.insects:
            insect.update(effective_nutrition, population_size/100.0, self.temperature)
        
        self.insects = [i for i in self.insects if i.is_alive]
        
        self.reproduction()
        self.record_history()
    
    def reproduction(self):
        queens = [i for i in self.insects if i.caste == 'queen' and i.reproductive_ready]
        reproductive_workers = [i for i in self.insects if i.caste == 'worker' and i.reproductive_ready and i.type == 'fly']
        
        all_reproducers = queens + reproductive_workers
        
        if not all_reproducers:
            return
        
        for repro in all_reproducers:
            if self.nutrition_pool < 0.3:
                continue
            
            base_eggs = 2 if repro.caste == 'queen' else 1
            if self.type == 'bee' and repro.caste == 'queen':
                base_eggs = 5
            
            pathway = repro.inr_pathway.get_pathway_state()
            if pathway['tor'] > 0.5:
                egg_count = int(base_eggs * (1.0 + pathway['tor']))
            else:
                egg_count = 0
            
            for _ in range(egg_count):
                if random.random() < 0.3:
                    new_insect = Insect(self.type, 'worker')
                    self.insects.append(new_insect)
                    self.nutrition_pool -= 0.02
    
    def record_history(self):
        total = len(self.insects)
        queens = len([i for i in self.insects if i.caste == 'queen'])
        workers = total - queens
        larvae = len([i for i in self.insects if i.growth_stage == 'larva'])
        
        adults = [i for i in self.insects if i.growth_stage == 'adult']
        if adults:
            avg_age = sum(i.age for i in adults) / len(adults)
            max_ages = [i.max_age for i in adults]
            avg_lifespan = sum(max_ages) / len(max_ages)
        else:
            avg_age = 0
            avg_lifespan = 0
        
        active_insects = adults[:5] if adults else self.insects[:5]
        avg_inr = 0
        avg_tor = 0
        if active_insects:
            avg_inr = sum(i.inr_pathway.inr_activation for i in active_insects) / len(active_insects)
            avg_tor = sum(i.inr_pathway.tor_activation for i in active_insects) / len(active_insects)
        
        self.history['population'].append(total)
        self.history['nutrition'].append(self.nutrition_pool)
        self.history['queen_count'].append(queens)
        self.history['worker_count'].append(workers)
        self.history['larva_count'].append(larvae)
        self.history['avg_lifespan'].append(avg_lifespan)
        self.history['inr_activation'].append(avg_inr)
        self.history['tor_activation'].append(avg_tor)
        
        max_history = 500
        for key in self.history:
            if len(self.history[key]) > max_history:
                self.history[key] = self.history[key][-max_history:]
    
    def get_status(self):
        total = len(self.insects)
        queens = len([i for i in self.insects if i.caste == 'queen'])
        workers = total - queens
        larvae = len([i for i in self.insects if i.growth_stage == 'larva'])
        pupae = len([i for i in self.insects if i.growth_stage == 'pupa'])
        adults = len([i for i in self.insects if i.growth_stage == 'adult'])
        
        if self.insects:
            avg_inr = sum(i.inr_pathway.inr_activation for i in self.insects[-10:]) / min(10, len(self.insects))
            avg_tor = sum(i.inr_pathway.tor_activation for i in self.insects[-10:]) / min(10, len(self.insects))
        else:
            avg_inr = 0
            avg_tor = 0
        
        return {
            'total': total,
            'queens': queens,
            'workers': workers,
            'larvae': larvae,
            'pupae': pupae,
            'adults': adults,
            'nutrition': self.nutrition_pool,
            'nutrition_input': self.nutrition_input_rate,
            'temperature': self.temperature,
            'avg_inr': avg_inr,
            'avg_tor': avg_tor
        }


class BioSimulatorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("InR基因通路生物调控模拟器")
        self.root.geometry("1400x900")
        
        self.colony = None
        self.simulation_running = False
        self.simulation_thread = None
        self.speed = 1.0
        self.generation = 0
        
        self.create_gui()
        self.setup_colony('fly')
    
    def create_gui(self):
        control_frame = ttk.LabelFrame(self.root, text="控制面板", padding=10)
        control_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)
        
        colony_frame = ttk.Frame(control_frame)
        colony_frame.pack(side=tk.LEFT, padx=10)
        
        ttk.Label(colony_frame, text="选择种群类型:").pack(side=tk.LEFT)
        self.colony_type = tk.StringVar(value='fly')
        ttk.Radiobutton(colony_frame, text="蝇群", variable=self.colony_type, value='fly', command=self.switch_colony).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(colony_frame, text="蜂群", variable=self.colony_type, value='bee', command=self.switch_colony).pack(side=tk.LEFT, padx=5)
        
        control_buttons_frame = ttk.Frame(control_frame)
        control_buttons_frame.pack(side=tk.LEFT, padx=20)
        
        self.start_btn = ttk.Button(control_buttons_frame, text="开始模拟", command=self.toggle_simulation)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(control_buttons_frame, text="重置", command=self.reset_simulation).pack(side=tk.LEFT, padx=5)
        
        ttk.Label(control_buttons_frame, text="速度:").pack(side=tk.LEFT, padx=5)
        self.speed_var = tk.DoubleVar(value=1.0)
        speed_combo = ttk.Combobox(control_buttons_frame, textvariable=self.speed_var, values=[0.5, 1.0, 2.0, 5.0], width=5)
        speed_combo.pack(side=tk.LEFT, padx=5)
        
        nutrition_frame = ttk.LabelFrame(self.root, text="营养输入调节", padding=10)
        nutrition_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)
        
        ttk.Label(nutrition_frame, text="营养输入速率:").grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)
        self.nutrition_scale = ttk.Scale(nutrition_frame, from_=0.0, to=1.0, orient=tk.HORIZONTAL, value=0.3, command=self.update_nutrition)
        self.nutrition_scale.grid(row=0, column=1, padx=5, pady=5, sticky=tk.EW)
        self.nutrition_label = ttk.Label(nutrition_frame, text="30%")
        self.nutrition_label.grid(row=0, column=2, padx=5, pady=5)
        
        ttk.Label(nutrition_frame, text="环境温度:").grid(row=1, column=0, padx=5, pady=5, sticky=tk.W)
        self.temp_scale = ttk.Scale(nutrition_frame, from_=15.0, to=35.0, orient=tk.HORIZONTAL, value=25.0, command=self.update_temperature)
        self.temp_scale.grid(row=1, column=1, padx=5, pady=5, sticky=tk.EW)
        self.temp_label = ttk.Label(nutrition_frame, text="25.0°C")
        self.temp_label.grid(row=1, column=2, padx=5, pady=5)
        
        hint_text = "提示: 营养过剩(>70%)会导致TOR过度激活，加速衰老导致短寿；营养匮乏(<20%)会导致生殖停滞。保持动态平衡是关键！"
        hint_label = ttk.Label(nutrition_frame, text=hint_text, foreground='dark blue', wraplength=800)
        hint_label.grid(row=2, column=0, columnspan=3, padx=5, pady=10)
        
        nutrition_frame.columnconfigure(1, weight=1)
        
        main_content = ttk.Frame(self.root)
        main_content.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        status_frame = ttk.LabelFrame(main_content, text="种群状态", padding=10)
        status_frame.pack(side=tk.LEFT, fill=tk.Y, padx=5)
        
        self.status_labels = {}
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
            ttk.Label(status_frame, text=label_text).grid(row=i, column=0, sticky=tk.W, padx=5, pady=2)
            self.status_labels[key] = ttk.Label(status_frame, text="0", font=('Arial', 10, 'bold'))
            self.status_labels[key].grid(row=i, column=1, sticky=tk.E, padx=5, pady=2)
        
        self.generation_label = ttk.Label(status_frame, text="世代: 0", font=('Arial', 12, 'bold'))
        self.generation_label.grid(row=len(status_items), column=0, columnspan=2, pady=10)
        
        self.alerts_text = tk.Text(status_frame, width=30, height=8, state=tk.DISABLED)
        self.alerts_text.grid(row=len(status_items)+1, column=0, columnspan=2, pady=5)
        
        graphs_frame = ttk.Frame(main_content)
        graphs_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        self.fig = Figure(figsize=(10, 8), dpi=100)
        
        self.ax1 = self.fig.add_subplot(2, 2, 1)
        self.ax1.set_title("种群数量变化")
        self.ax1.set_ylabel("个体数")
        self.ax1.set_xlabel("时间步")
        
        self.ax2 = self.fig.add_subplot(2, 2, 2)
        self.ax2.set_title("营养与InR通路状态")
        self.ax2.set_ylabel("激活水平")
        self.ax2.set_xlabel("时间步")
        
        self.ax3 = self.fig.add_subplot(2, 2, 3)
        self.ax3.set_title("阶级分布")
        self.ax3.set_ylabel("数量")
        self.ax3.set_xlabel("时间步")
        
        self.ax4 = self.fig.add_subplot(2, 2, 4)
        self.ax4.set_title("InR通路信号级联")
        self.ax4.set_ylabel("激活水平")
        self.ax4.set_xlabel("时间步")
        
        self.fig.tight_layout()
        
        self.canvas = FigureCanvasTkAgg(self.fig, master=graphs_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        pathway_frame = ttk.LabelFrame(self.root, text="InR通路可视化", padding=10)
        pathway_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=5)
        
        self.pathway_canvas = tk.Canvas(pathway_frame, width=1200, height=150, bg='white')
        self.pathway_canvas.pack(fill=tk.X)
        
        self.draw_pathway_diagram()
    
    def draw_pathway_diagram(self):
        self.pathway_canvas.delete("all")
        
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
        
        self.pathway_indicators = {}
        for name, x, y, key in components:
            rect = self.pathway_canvas.create_rectangle(x-40, y-20, x+40, y+20, fill='lightgray', outline='black')
            text = self.pathway_canvas.create_text(x, y, text=name, font=('Arial', 9))
            indicator = self.pathway_canvas.create_oval(x-5, y+25, x+5, y+35, fill='gray', outline='black')
            self.pathway_indicators[key] = (rect, indicator)
        
        arrows = [
            (140, 75, 210, 75, 'activate'),
            (290, 75, 360, 75, 'activate'),
            (440, 75, 510, 75, 'activate'),
            (550, 60, 700, 50, 'activate'),
            (550, 90, 700, 100, 'inhibit'),
            (700, 40, 810, 40, 'activate'),
            (700, 110, 810, 110, 'inhibit')
        ]
        
        self.arrow_items = []
        for x1, y1, x2, y2, atype in arrows:
            color = 'green' if atype == 'activate' else 'red'
            arrow = self.pathway_canvas.create_line(x1, y1, x2, y2, arrow=tk.LAST, fill=color, width=2)
            self.arrow_items.append((arrow, atype, x1, y1, x2, y2))
    
    def update_pathway_visualization(self, status):
        pathway = None
        if self.colony and self.colony.insects:
            insect = self.colony.insects[-1]
            pathway = insect.inr_pathway.get_pathway_state()
        
        if pathway:
            levels = {
                'nutrition': status['nutrition'],
                'insulin': pathway['insulin'],
                'inr': pathway['inr'],
                'akt': pathway['akt'],
                'tor': pathway['tor'],
                'foxo': 1.0 - pathway['foxo_inhibited'],
                'growth': pathway['tor'],
                'longevity': 1.0 - pathway['tor']
            }
            
            for key, (rect, indicator) in self.pathway_indicators.items():
                level = levels.get(key, 0.5)
                if level > 0.6:
                    color = 'green'
                elif level > 0.3:
                    color = 'yellow'
                else:
                    color = 'red'
                self.pathway_canvas.itemconfig(indicator, fill=color)
                
                intensity = int(128 + 127 * level)
                if key in ['nutrition', 'insulin', 'inr', 'akt', 'tor', 'growth', 'longevity']:
                    hex_color = f'#{intensity:02x}{int(max(0, intensity-50)):02x}80'
                else:
                    hex_color = f'#80{intensity:02x}{intensity:02x}'
                self.pathway_canvas.itemconfig(rect, fill=hex_color)
    
    def update_nutrition(self, value):
        val = float(value)
        self.nutrition_label.config(text=f"{int(val*100)}%")
        if self.colony:
            self.colony.set_nutrition_input(val)
    
    def update_temperature(self, value):
        val = float(value)
        self.temp_label.config(text=f"{val:.1f}°C")
        if self.colony:
            self.colony.set_temperature(val)
    
    def switch_colony(self):
        colony_type = self.colony_type.get()
        self.setup_colony(colony_type)
        self.generation = 0
    
    def setup_colony(self, colony_type):
        initial_size = 30 if colony_type == 'fly' else 20
        self.colony = InsectColony(colony_type, initial_size)
        self.colony.set_nutrition_input(self.nutrition_scale.get())
        self.colony.set_temperature(self.temp_scale.get())
        self.update_display()
    
    def toggle_simulation(self):
        if self.simulation_running:
            self.simulation_running = False
            self.start_btn.config(text="开始模拟")
        else:
            self.simulation_running = True
            self.start_btn.config(text="暂停模拟")
            self.speed = self.speed_var.get()
            self.simulation_thread = threading.Thread(target=self.run_simulation, daemon=True)
            self.simulation_thread.start()
    
    def run_simulation(self):
        while self.simulation_running:
            if self.colony:
                self.colony.update()
                self.generation += 1
                
                self.root.after(0, self.update_display)
            
            delay = max(0.02, 0.1 / self.speed)
            time.sleep(delay)
    
    def reset_simulation(self):
        self.simulation_running = False
        self.start_btn.config(text="开始模拟")
        self.generation = 0
        self.switch_colony()
        self.clear_alerts()
    
    def update_display(self):
        if not self.colony:
            return
        
        status = self.colony.get_status()
        history = self.colony.history
        
        self.status_labels['total'].config(text=str(status['total']))
        self.status_labels['queens'].config(text=str(status['queens']))
        self.status_labels['workers'].config(text=str(status['workers']))
        self.status_labels['larvae'].config(text=str(status['larvae']))
        self.status_labels['pupae'].config(text=str(status['pupae']))
        self.status_labels['adults'].config(text=str(status['adults']))
        self.status_labels['nutrition'].config(text=f"{status['nutrition']:.2%}")
        self.status_labels['nutrition_input'].config(text=f"{status['nutrition_input']:.1%}")
        self.status_labels['temperature'].config(text=f"{status['temperature']:.1f}°C")
        self.status_labels['avg_inr'].config(text=f"{status['avg_inr']:.2%}")
        self.status_labels['avg_tor'].config(text=f"{status['avg_tor']:.2%}")
        
        self.generation_label.config(text=f"世代: {self.generation}")
        
        self.check_alerts(status)
        self.update_pathway_visualization(status)
        self.update_graphs(history)
    
    def check_alerts(self, status):
        alerts = []
        
        if status['nutrition_input'] > 0.7:
            alerts.append("警告: 营养过剩！TOR过度激活会加速衰老")
        elif status['nutrition_input'] < 0.2:
            alerts.append("警告: 营养匮乏！生殖将受到抑制")
        
        if status['avg_tor'] > 0.8:
            alerts.append("危险: TOR通路高度激活，种群寿命将缩短")
        elif status['avg_tor'] < 0.2:
            alerts.append("注意: TOR通路活性过低，生长繁殖受阻")
        
        if status['total'] == 0:
            alerts.append("种群已灭绝！请调整策略重新开始")
        
        if alerts:
            self.add_alerts(alerts)
    
    def add_alerts(self, alerts):
        self.alerts_text.config(state=tk.NORMAL)
        for alert in alerts:
            self.alerts_text.insert(tk.END, alert + "\n")
        self.alerts_text.see(tk.END)
        self.alerts_text.config(state=tk.DISABLED)
        
        lines = int(self.alerts_text.index('end-1c').split('.')[0])
        if lines > 20:
            self.alerts_text.config(state=tk.NORMAL)
            self.alerts_text.delete('1.0', '5.0')
            self.alerts_text.config(state=tk.DISABLED)
    
    def clear_alerts(self):
        self.alerts_text.config(state=tk.NORMAL)
        self.alerts_text.delete('1.0', tk.END)
        self.alerts_text.config(state=tk.DISABLED)
    
    def update_graphs(self, history):
        for ax in [self.ax1, self.ax2, self.ax3, self.ax4]:
            ax.clear()
        
        self.ax1.set_title("种群数量变化")
        self.ax1.set_ylabel("个体数")
        self.ax1.set_xlabel("时间步")
        if history['population']:
            self.ax1.plot(history['population'], 'b-', label='总种群')
            self.ax1.legend(loc='upper left')
            self.ax1.grid(True, alpha=0.3)
        
        self.ax2.set_title("营养与通路状态")
        self.ax2.set_ylabel("水平")
        self.ax2.set_xlabel("时间步")
        if history['nutrition']:
            self.ax2.plot(history['nutrition'], 'g-', label='营养储备')
            self.ax2.plot(history['inr_activation'], 'r-', label='InR激活')
            self.ax2.plot(history['tor_activation'], 'purple', label='TOR激活')
            self.ax2.legend(loc='upper left')
            self.ax2.set_ylim(0, 1.1)
            self.ax2.grid(True, alpha=0.3)
        
        self.ax3.set_title("阶级与发育阶段分布")
        self.ax3.set_ylabel("数量")
        self.ax3.set_xlabel("时间步")
        if history['queen_count']:
            x = list(range(len(history['queen_count'])))
            self.ax3.stackplot(x, 
                               history['larva_count'],
                               history['queen_count'],
                               history['worker_count'],
                               labels=['幼虫', '蜂王/母蝇', '工虫'],
                               colors=['#FFE4B5', '#FFB6C1', '#87CEEB'])
            self.ax3.legend(loc='upper left')
            self.ax3.grid(True, alpha=0.3)
        
        self.ax4.set_title("InR通路信号级联")
        self.ax4.set_ylabel("激活水平")
        self.ax4.set_xlabel("时间步")
        if history['inr_activation'] and len(history['inr_activation']) > 10:
            inr = history['inr_activation'][-100:]
            tor = history['tor_activation'][-100:]
            x = list(range(len(inr)))
            
            self.ax4.plot(x, inr, 'b-', label='InR受体', linewidth=2)
            self.ax4.plot(x, tor, 'r-', label='TOR复合物', linewidth=2)
            self.ax4.fill_between(x, inr, tor, alpha=0.2, color='purple')
            self.ax4.legend(loc='upper left')
            self.ax4.set_ylim(0, 1.1)
            self.ax4.grid(True, alpha=0.3)
        
        self.fig.tight_layout()
        self.canvas.draw()


def main():
    root = tk.Tk()
    app = BioSimulatorGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
