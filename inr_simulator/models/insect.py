from enum import Enum, auto
from typing import Dict, Optional
import random

from .pathway import InRPathway


class GrowthStage(Enum):
    LARVA = auto()
    PUPA = auto()
    ADULT = auto()


class Caste(Enum):
    WORKER = auto()
    QUEEN = auto()


class InsectType(Enum):
    FLY = "fly"
    BEE = "bee"


class InsectConfig:
    BASE_LIFESPAN: Dict[InsectType, int] = {
        InsectType.FLY: 60,
        InsectType.BEE: 180
    }
    
    QUEEN_LIFESPAN_MULTIPLIER: Dict[InsectType, int] = {
        InsectType.FLY: 2,
        InsectType.BEE: 5
    }
    
    LARVAL_DURATION: Dict[InsectType, int] = {
        InsectType.FLY: 10,
        InsectType.BEE: 20
    }
    
    PUPAL_DURATION: Dict[InsectType, int] = {
        InsectType.FLY: 5,
        InsectType.BEE: 10
    }
    
    CRITICAL_WEIGHT: float = 0.6
    MAX_ENERGY: float = 1.0
    MIN_ENERGY: float = 0.0
    STARVATION_THRESHOLD: float = 0.1
    
    ENERGY_GAIN_RATE: float = 0.05
    ENERGY_LOSS_RATE: float = 0.02
    STARVATION_LOSS_RATE: float = 0.05
    
    TOR_AGING_FACTOR: float = 0.8
    FOXO_LONGEVITY_FACTOR: float = 0.3
    
    OVERNUTRITION_THRESHOLD: float = 0.7
    OVERNUTRITION_PENALTY: float = 2.0
    
    UNDERNUTRITION_THRESHOLD: float = 0.2
    UNDERNUTRITION_PENALTY: float = 3.0
    
    JH_GAIN_THRESHOLD: float = 0.3
    JH_GAIN_RATE: float = 0.02
    JH_LOSS_RATE: float = 0.03
    
    ECDYSONE_TRIGGER_TOR: float = 0.5
    ECDYSONE_TRIGGER_JH: float = 0.6
    ECDYSONE_GAIN_RATE: float = 0.02
    
    BEE_QUEEN_NUTRITION_THRESHOLD: float = 0.7
    BEE_QUEEN_JH_THRESHOLD: float = 0.7
    
    FLY_QUEEN_NUTRITION_THRESHOLD: float = 0.6
    FLY_QUEEN_CHANCE: float = 0.3
    
    REPRODUCTION_TOR_THRESHOLD: float = 0.4
    REPRODUCTION_NUTRITION_THRESHOLD: float = 0.4


class Insect:
    def __init__(self, insect_type: str = 'fly', caste: str = 'worker'):
        self.type: InsectType = InsectType(insect_type)
        self.caste: Caste = Caste[caste.upper()]
        
        self.age: int = 0
        self.max_age: int = self._calculate_initial_max_age()
        self.is_alive: bool = True
        self.reproductive_ready: bool = False
        self.energy_reserve: float = 0.5
        
        self.inr_pathway: InRPathway = InRPathway()
        
        self.growth_stage: GrowthStage = GrowthStage.LARVA
        self.larval_duration: int = InsectConfig.LARVAL_DURATION[self.type]
        self.pupal_duration: int = InsectConfig.PUPAL_DURATION[self.type]
        
        self.caste_determined: bool = self.caste != Caste.WORKER
        self.juvenile_hormone: float = 0.5
        self.ecdysone: float = 0.0

    def _calculate_initial_max_age(self) -> int:
        base = InsectConfig.BASE_LIFESPAN[self.type]
        if self.caste == Caste.QUEEN:
            return base * InsectConfig.QUEEN_LIFESPAN_MULTIPLIER[self.type]
        return base

    def update(self, nutrition_level: float, population_density: float = 1.0, 
               temperature: float = 25.0) -> None:
        if not self.is_alive:
            return
        
        self.age += 1
        self.inr_pathway.update(nutrition_level, temperature)
        
        self._update_energy_reserve(nutrition_level)
        
        if self.growth_stage == GrowthStage.LARVA:
            self._larval_development(nutrition_level)
        elif self.growth_stage == GrowthStage.PUPA:
            self._pupal_development()
        else:
            self._adult_physiology(nutrition_level)

    def _update_energy_reserve(self, nutrition_level: float) -> None:
        if nutrition_level > InsectConfig.JH_GAIN_THRESHOLD:
            gain = InsectConfig.ENERGY_GAIN_RATE * nutrition_level
            self.energy_reserve = min(InsectConfig.MAX_ENERGY, self.energy_reserve + gain)
        else:
            self.energy_reserve = max(InsectConfig.MIN_ENERGY, 
                                       self.energy_reserve - InsectConfig.ENERGY_LOSS_RATE)

    def _calculate_aging_rate(self, pathway_state: Dict[str, float]) -> float:
        tor_effect = pathway_state['tor']
        foxo_effect = 1.0 - pathway_state['foxo_inhibited']
        
        aging_rate = 1.0 + tor_effect * InsectConfig.TOR_AGING_FACTOR - \
                     foxo_effect * InsectConfig.FOXO_LONGEVITY_FACTOR
        
        return aging_rate

    def _larval_development(self, nutrition_level: float) -> None:
        if nutrition_level > InsectConfig.JH_GAIN_THRESHOLD:
            gain = InsectConfig.JH_GAIN_RATE * nutrition_level
            self.juvenile_hormone = min(1.0, self.juvenile_hormone + gain)
        else:
            self.juvenile_hormone = max(0.0, self.juvenile_hormone - InsectConfig.JH_LOSS_RATE)
        
        pathway = self.inr_pathway.get_pathway_state()
        if pathway['tor'] > InsectConfig.ECDYSONE_TRIGGER_TOR and \
           self.juvenile_hormone > InsectConfig.ECDYSONE_TRIGGER_JH:
            self.ecdysone += InsectConfig.ECDYSONE_GAIN_RATE
        
        if self.age >= self.larval_duration:
            if self.energy_reserve >= InsectConfig.CRITICAL_WEIGHT:
                self._metamorphose_to_pupa(nutrition_level)
            elif self.age > self.larval_duration * 1.5:
                self.is_alive = False

    def _metamorphose_to_pupa(self, nutrition_level: float) -> None:
        self.growth_stage = GrowthStage.PUPA
        
        if not self.caste_determined:
            self._determine_caste(nutrition_level)

    def _determine_caste(self, nutrition_level: float) -> None:
        if self.type == InsectType.BEE:
            if nutrition_level > InsectConfig.BEE_QUEEN_NUTRITION_THRESHOLD and \
               self.juvenile_hormone > InsectConfig.BEE_QUEEN_JH_THRESHOLD:
                self.caste = Caste.QUEEN
                self.max_age *= InsectConfig.QUEEN_LIFESPAN_MULTIPLIER[InsectType.BEE]
        else:
            if nutrition_level > InsectConfig.FLY_QUEEN_NUTRITION_THRESHOLD and \
               random.random() < InsectConfig.FLY_QUEEN_CHANCE:
                self.caste = Caste.QUEEN
                self.max_age *= InsectConfig.QUEEN_LIFESPAN_MULTIPLIER[InsectType.FLY]
        
        self.caste_determined = True

    def _pupal_development(self) -> None:
        if self.age >= self.larval_duration + self.pupal_duration:
            self._emerge_as_adult()

    def _emerge_as_adult(self) -> None:
        self.growth_stage = GrowthStage.ADULT
        if self.caste == Caste.QUEEN or \
           (self.type == InsectType.FLY and random.random() < 0.1):
            self.reproductive_ready = True

    def _adult_physiology(self, nutrition_level: float) -> None:
        pathway = self.inr_pathway.get_pathway_state()
        aging_rate = self._calculate_aging_rate(pathway)
        
        overnutrition = max(0, nutrition_level - InsectConfig.OVERNUTRITION_THRESHOLD)
        aging_rate += overnutrition * InsectConfig.OVERNUTRITION_PENALTY
        
        if nutrition_level < InsectConfig.UNDERNUTRITION_THRESHOLD:
            self.energy_reserve -= InsectConfig.STARVATION_LOSS_RATE
            if self.energy_reserve < InsectConfig.STARVATION_THRESHOLD:
                self.is_alive = False
                return
        
        tor_effect = pathway['tor']
        foxo_effect = 1.0 - pathway['foxo_inhibited']
        
        survival_threshold = self.max_age * (0.5 + 0.5 * (1.0 - tor_effect * 0.3))
        
        if self.age >= survival_threshold:
            survival_chance = 1.0 - (self.age / self.max_age) * (1.0 + tor_effect * 0.5)
            survival_chance *= (1.0 + foxo_effect * InsectConfig.FOXO_LONGEVITY_FACTOR)
            
            if random.random() > max(0.1, survival_chance):
                self.is_alive = False
                return
        
        self._reproductive_physiology(nutrition_level, pathway)

    def _reproductive_physiology(self, nutrition_level: float, 
                                   pathway: Dict[str, float]) -> None:
        if self.caste == Caste.QUEEN:
            self.reproductive_ready = (
                pathway['tor'] > InsectConfig.REPRODUCTION_TOR_THRESHOLD and
                nutrition_level > InsectConfig.REPRODUCTION_NUTRITION_THRESHOLD
            )
        elif self.type == InsectType.FLY:
            self.reproductive_ready = (
                pathway['tor'] > 0.5 and
                nutrition_level > 0.5
            )
