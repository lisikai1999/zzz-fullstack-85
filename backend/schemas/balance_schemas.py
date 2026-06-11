from pydantic import BaseModel
from typing import Optional


class BalanceRequest(BaseModel):
    equation: str


class StepInfo(BaseModel):
    step: int
    title: str
    content: str
    matrix: Optional[list] = None


class BalanceResponse(BaseModel):
    success: bool
    balanced: Optional[str] = None
    coefficients: Optional[list[int]] = None
    species: Optional[list[str]] = None
    is_ionic: bool = False
    steps: list[StepInfo] = []
    error: Optional[str] = None
    detail: Optional[str] = None
