from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from collections import defaultdict
import random

from .insect import Insect, GrowthStage, Caste, InsectType


@dataclass
class ColonyStatus:
    total: int = 0
    queens: int = 0
    workers: int = 0
    larvae: int = 0
    pupae: int = 0
    adults: int = 0
    nutrition: float = 0.0
    nutrition_input: float = 0.0
    temperature: float = 25.0
    avg_inr: float = 0.0
    avg_tor: float = 0.0


@dataclass
class ColonyHistory:
    population: List[int] = field(default_factory=list)
    nutrition: List[float] = field(default_factory=list)
    queen_count: List[int] = field(default_factory=list)
    worker_count: List[int] = field(default_factory=list)
    larva_count: List[int] = field(default_factory=list)
    avg_lifespan: List[float] = field(default_factory=list)
    inr_activation: List[float] = field(default_factory=list)
    tor_activation: List[float] = field(default_factory=list)


class ColonyConfig:
    INITIAL_SIZE: Dict[InsectType, int] = {
        InsectType.FLY: 30,
        InsectType.BEE: 20
    }
    
    MAX_HISTORY_LENGTH: int = 500
    
    NUTRITION_INPUT_RATE: float = 0.1
    NUTRITION_CONSUMPTION_PER_INSECT: float = 0.002
    
    DENSITY_THRESHOLD: int = 50
    
    MIN_NUTRITION_FOR_REPRODUCTION: float = 0.3
    EGG_NUTRITION_COST: float = 0.02
    
    BASE_EGGS_QUEEN: int = 2
    BASE_EGGS_WORKER: int = 1
    BEE_QUEEN_EGG_MULTIPLIER: int = 5
    
    REPRODUCTION_CHANCE: float = 0.3
    TOR_BOOST_THRESHOLD: float = 0.5


class InsectColony:
    def __init__(self, colony_type: str = 'fly', initial_size: Optional[int] = None):
        self.type: InsectType = InsectType(colony_type)
        self.insects: List[Insect] = []
        
        self.nutrition_pool: float = 0.5
        self._nutrition_input_rate: float = 0.3
        self._temperature: float = 25.0
        
        self.history: ColonyHistory = ColonyHistory()
        
        self._initialize_colony(initial_size)

    def _initialize_colony(self, initial_size: Optional[int]) -> None:
        size = initial_size if initial_size is not None else ColonyConfig.INITIAL_SIZE[self.type]
        
        for _ in range(size):
            insect = Insect(self.type.value, 'worker')
            insect.age = random.randint(20, 40)
            insect.growth_stage = GrowthStage.ADULT
            self.insects.append(insect)
        
        if self.type == InsectType.BEE:
            queen = Insect(self.type.value, 'queen')
            queen.age = 50
            queen.growth_stage = GrowthStage.ADULT
            queen.reproductive_ready = True
            self.insects.append(queen)

    @property
    def nutrition_input_rate(self) -> float:
        return self._nutrition_input_rate

    @nutrition_input_rate.setter
    def nutrition_input_rate(self, value: float) -> None:
        self._nutrition_input_rate = max(0.0, min(1.0, value))

    @property
    def temperature(self) -> float:
        return self._temperature

    @temperature.setter
    def temperature(self, value: float) -> None:
        self._temperature = max(15.0, min(35.0, value))

    def set_nutrition_input(self, rate: float) -> None:
        self.nutrition_input_rate = rate

    def set_temperature(self, temp: float) -> None:
        self.temperature = temp

    def update(self) -> None:
        self._update_nutrition_pool()
        
        effective_nutrition = self._calculate_effective_nutrition()
        
        self._update_all_insects(effective_nutrition)
        
        self._filter_dead_insects()
        
        self._reproduction()
        
        self._record_history()

    def _update_nutrition_pool(self) -> None:
        gain = self.nutrition_input_rate * ColonyConfig.NUTRITION_INPUT_RATE
        self.nutrition_pool = min(1.0, self.nutrition_pool + gain)
        
        consumption = len(self.insects) * ColonyConfig.NUTRITION_CONSUMPTION_PER_INSECT
        self.nutrition_pool = max(0.0, self.nutrition_pool - consumption)

    def _calculate_effective_nutrition(self) -> float:
        effective = self.nutrition_pool
        population = len(self.insects)
        
        if population > ColonyConfig.DENSITY_THRESHOLD:
            density_factor = ColonyConfig.DENSITY_THRESHOLD / population
            effective *= density_factor
        
        return effective

    def _update_all_insects(self, effective_nutrition: float) -> None:
        population_density = len(self.insects) / 100.0
        
        for insect in self.insects:
            insect.update(effective_nutrition, population_density, self.temperature)

    def _filter_dead_insects(self) -> None:
        self.insects = [insect for insect in self.insects if insect.is_alive]

    def _reproduction(self) -> None:
        reproducers = self._get_reproducers()
        
        if not reproducers:
            return
        
        for reproducer in reproducers:
            if self.nutrition_pool < ColonyConfig.MIN_NUTRITION_FOR_REPRODUCTION:
                continue
            
            egg_count = self._calculate_egg_count(reproducer)
            
            for _ in range(egg_count):
                if random.random() < ColonyConfig.REPRODUCTION_CHANCE:
                    self._hatch_egg()

    def _get_reproducers(self) -> List[Insect]:
        queens = [
            insect for insect in self.insects 
            if insect.caste == Caste.QUEEN and insect.reproductive_ready
        ]
        
        if self.type == InsectType.FLY:
            reproductive_workers = [
                insect for insect in self.insects 
                if insect.caste == Caste.WORKER and insect.reproductive_ready
            ]
            return queens + reproductive_workers
        
        return queens

    def _calculate_egg_count(self, reproducer: Insect) -> int:
        if reproducer.caste == Caste.QUEEN:
            base = ColonyConfig.BASE_EGGS_QUEEN
            if self.type == InsectType.BEE:
                base *= ColonyConfig.BEE_QUEEN_EGG_MULTIPLIER
        else:
            base = ColonyConfig.BASE_EGGS_WORKER
        
        pathway = reproducer.inr_pathway.get_pathway_state()
        if pathway['tor'] > ColonyConfig.TOR_BOOST_THRESHOLD:
            return int(base * (1.0 + pathway['tor']))
        
        return 0

    def _hatch_egg(self) -> None:
        new_insect = Insect(self.type.value, 'worker')
        self.insects.append(new_insect)
        self.nutrition_pool -= ColonyConfig.EGG_NUTRITION_COST

    def _record_history(self) -> None:
        counts = self._count_insects()
        
        avg_inr, avg_tor = self._calculate_avg_pathway()
        avg_lifespan = self._calculate_avg_lifespan()
        
        self.history.population.append(counts['total'])
        self.history.nutrition.append(self.nutrition_pool)
        self.history.queen_count.append(counts['queens'])
        self.history.worker_count.append(counts['workers'])
        self.history.larva_count.append(counts['larvae'])
        self.history.avg_lifespan.append(avg_lifespan)
        self.history.inr_activation.append(avg_inr)
        self.history.tor_activation.append(avg_tor)
        
        self._trim_history()

    def _count_insects(self) -> Dict[str, int]:
        total = len(self.insects)
        queens = sum(1 for i in self.insects if i.caste == Caste.QUEEN)
        
        return {
            'total': total,
            'queens': queens,
            'workers': total - queens,
            'larvae': sum(1 for i in self.insects if i.growth_stage == GrowthStage.LARVA),
            'pupae': sum(1 for i in self.insects if i.growth_stage == GrowthStage.PUPA),
            'adults': sum(1 for i in self.insects if i.growth_stage == GrowthStage.ADULT),
        }

    def _calculate_avg_pathway(self) -> tuple:
        if not self.insects:
            return 0.0, 0.0
        
        sample = self.insects[-10:] if len(self.insects) > 10 else self.insects
        n = len(sample)
        
        avg_inr = sum(insect.inr_pathway.state.inr for insect in sample) / n
        avg_tor = sum(insect.inr_pathway.state.tor for insect in sample) / n
        
        return avg_inr, avg_tor

    def _calculate_avg_lifespan(self) -> float:
        adults = [i for i in self.insects if i.growth_stage == GrowthStage.ADULT]
        
        if not adults:
            return 0.0
        
        return sum(insect.max_age for insect in adults) / len(adults)

    def _trim_history(self) -> None:
        max_len = ColonyConfig.MAX_HISTORY_LENGTH
        
        history_attrs = [
            'population', 'nutrition', 'queen_count', 'worker_count',
            'larva_count', 'avg_lifespan', 'inr_activation', 'tor_activation'
        ]
        
        for attr in history_attrs:
            data = getattr(self.history, attr)
            if len(data) > max_len:
                setattr(self.history, attr, data[-max_len:])

    def get_status(self) -> ColonyStatus:
        counts = self._count_insects()
        avg_inr, avg_tor = self._calculate_avg_pathway()
        
        return ColonyStatus(
            total=counts['total'],
            queens=counts['queens'],
            workers=counts['workers'],
            larvae=counts['larvae'],
            pupae=counts['pupae'],
            adults=counts['adults'],
            nutrition=self.nutrition_pool,
            nutrition_input=self.nutrition_input_rate,
            temperature=self.temperature,
            avg_inr=avg_inr,
            avg_tor=avg_tor
        )

    def get_history_dict(self) -> Dict[str, List[Any]]:
        return {
            'population': self.history.population,
            'nutrition': self.history.nutrition,
            'queen_count': self.history.queen_count,
            'worker_count': self.history.worker_count,
            'larva_count': self.history.larva_count,
            'avg_lifespan': self.history.avg_lifespan,
            'inr_activation': self.history.inr_activation,
            'tor_activation': self.history.tor_activation
        }
