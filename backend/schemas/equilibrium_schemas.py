from pydantic import BaseModel
from typing import Optional


class EquilibriumRequest(BaseModel):
    equation: str
    initial_concentrations: dict[str, float]
    kc: float
    temperature: float = 298.15


class IceTable(BaseModel):
    headers: list[str]
    initial: list[float]
    change: list[str]
    equilibrium: list[str]


class StepInfo(BaseModel):
    step: int
    title: str
    content: str


class EquilibriumResponse(BaseModel):
    success: bool
    equilibrium_concentrations: Optional[dict[str, float]] = None
    conversion_rate: Optional[dict[str, float]] = None
    ice_table: Optional[IceTable] = None
    steps: list[StepInfo] = []
    error: Optional[str] = None
