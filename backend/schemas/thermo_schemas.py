from pydantic import BaseModel
from typing import Optional


class ThermoRequest(BaseModel):
    equation: str
    method: str = "formation_enthalpy"
    temperature: float = 298.15
    bonds_broken: Optional[dict[str, int]] = None
    bonds_formed: Optional[dict[str, int]] = None


class StepInfo(BaseModel):
    step: int
    title: str
    content: str


class ThermoResponse(BaseModel):
    success: bool
    delta_h: Optional[float] = None
    delta_s: Optional[float] = None
    delta_g: Optional[float] = None
    spontaneous: Optional[bool] = None
    steps: list[StepInfo] = []
    error: Optional[str] = None
    available_bonds: Optional[dict[str, float]] = None
