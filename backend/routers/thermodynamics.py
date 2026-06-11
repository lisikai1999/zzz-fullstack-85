from fastapi import APIRouter
from schemas.thermo_schemas import ThermoRequest, ThermoResponse, StepInfo
from services.thermo_service import calculate_thermodynamics

router = APIRouter()


@router.post("/thermodynamics", response_model=ThermoResponse)
def thermodynamics(req: ThermoRequest):
    result = calculate_thermodynamics(
        req.equation, req.method, req.temperature,
        req.bonds_broken, req.bonds_formed,
    )

    if not result["success"]:
        return ThermoResponse(
            success=False,
            error=result.get("error", "计算失败"),
            steps=[StepInfo(**s) for s in result.get("steps", [])],
            available_bonds=result.get("available_bonds"),
        )

    return ThermoResponse(
        success=True,
        delta_h=result.get("delta_h"),
        delta_s=result.get("delta_s"),
        delta_g=result.get("delta_g"),
        spontaneous=result.get("spontaneous"),
        steps=[StepInfo(**s) for s in result.get("steps", [])],
        available_bonds=result.get("available_bonds"),
    )
