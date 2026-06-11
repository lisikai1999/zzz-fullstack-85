from fastapi import APIRouter
from schemas.equilibrium_schemas import (
    EquilibriumRequest, EquilibriumResponse, IceTable, StepInfo
)
from services.equilibrium_service import calculate_equilibrium

router = APIRouter()


@router.post("/equilibrium", response_model=EquilibriumResponse)
def equilibrium(req: EquilibriumRequest):
    result = calculate_equilibrium(
        req.equation, req.initial_concentrations, req.kc, req.temperature
    )

    if not result["success"]:
        ice = None
        if result.get("ice_table"):
            ice = IceTable(**result["ice_table"])
        return EquilibriumResponse(
            success=False,
            error=result.get("error", "计算失败"),
            ice_table=ice,
            steps=[StepInfo(**s) for s in result.get("steps", [])],
        )

    return EquilibriumResponse(
        success=True,
        equilibrium_concentrations=result["equilibrium_concentrations"],
        conversion_rate=result["conversion_rate"],
        ice_table=IceTable(**result["ice_table"]),
        steps=[StepInfo(**s) for s in result.get("steps", [])],
    )
