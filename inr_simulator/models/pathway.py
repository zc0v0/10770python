import math
from collections import deque
from dataclasses import dataclass
from typing import Dict, Deque


@dataclass
class PathwayState:
    insulin: float = 0.0
    inr: float = 0.0
    akt: float = 0.0
    tor: float = 0.0
    foxo_inhibited: float = 0.0


class InRPathway:
    ILP_DELAY_STEPS: int = 20
    INR_DELAY_STEPS: int = 15
    AKT_DELAY_STEPS: int = 10
    
    ILP_AVG_WINDOW: int = 5
    INR_AVG_WINDOW: int = 4
    AKT_AVG_WINDOW: int = 3
    
    INR_THRESHOLD: float = 0.3
    INR_STEEPNESS: float = 8.0
    
    AKT_THRESHOLD: float = 0.2
    AKT_STEEPNESS: float = 10.0
    
    TOR_THRESHOLD: float = 0.25
    TOR_STEEPNESS: float = 12.0
    
    TEMP_BASE: float = 25.0
    TEMP_COEFFICIENT: float = 0.02
    
    NUTRITION_TO_ILP_RATE: float = 0.3

    def __init__(self) -> None:
        self.state: PathwayState = PathwayState()
        
        self._delay_buffer_ilp: Deque[float] = deque(
            [0.0] * self.ILP_DELAY_STEPS, 
            maxlen=self.ILP_DELAY_STEPS
        )
        self._delay_buffer_inr: Deque[float] = deque(
            [0.0] * self.INR_DELAY_STEPS, 
            maxlen=self.INR_DELAY_STEPS
        )
        self._delay_buffer_akt: Deque[float] = deque(
            [0.0] * self.AKT_DELAY_STEPS, 
            maxlen=self.AKT_DELAY_STEPS
        )

    def update(self, nutrition_level: float, temperature: float = TEMP_BASE) -> None:
        temp_factor = self._calculate_temperature_factor(temperature)
        
        self._process_ilp_production(nutrition_level, temp_factor)
        self._process_inr_activation()
        self._process_akt_activation()
        self._process_tor_and_foxo()

    def _calculate_temperature_factor(self, temperature: float) -> float:
        return 1.0 + (temperature - self.TEMP_BASE) * self.TEMP_COEFFICIENT

    def _process_ilp_production(self, nutrition_level: float, temp_factor: float) -> None:
        ilp_production = nutrition_level * self.NUTRITION_TO_ILP_RATE * temp_factor
        self._delay_buffer_ilp.append(ilp_production)
        
        recent_ilp = list(self._delay_buffer_ilp)[-self.ILP_AVG_WINDOW:]
        self.state.insulin = sum(recent_ilp) / len(recent_ilp)

    def _process_inr_activation(self) -> None:
        inr_response = self._sigmoid_response(
            self.state.insulin,
            self.INR_THRESHOLD,
            self.INR_STEEPNESS
        )
        self._delay_buffer_inr.append(inr_response)
        
        recent_inr = list(self._delay_buffer_inr)[-self.INR_AVG_WINDOW:]
        self.state.inr = sum(recent_inr) / len(recent_inr)

    def _process_akt_activation(self) -> None:
        akt_response = self._sigmoid_response(
            self.state.inr,
            self.AKT_THRESHOLD,
            self.AKT_STEEPNESS
        )
        self._delay_buffer_akt.append(akt_response)
        
        recent_akt = list(self._delay_buffer_akt)[-self.AKT_AVG_WINDOW:]
        self.state.akt = sum(recent_akt) / len(recent_akt)

    def _process_tor_and_foxo(self) -> None:
        self.state.tor = self._sigmoid_response(
            self.state.akt,
            self.TOR_THRESHOLD,
            self.TOR_STEEPNESS
        )
        self.state.foxo_inhibited = self.state.akt

    @staticmethod
    def _sigmoid_response(x: float, threshold: float, steepness: float) -> float:
        denominator = 1.0 + math.exp(-steepness * (x - threshold))
        return 1.0 / denominator

    def get_pathway_state(self) -> Dict[str, float]:
        return {
            'insulin': self.state.insulin,
            'inr': self.state.inr,
            'akt': self.state.akt,
            'tor': self.state.tor,
            'foxo_inhibited': self.state.foxo_inhibited
        }
