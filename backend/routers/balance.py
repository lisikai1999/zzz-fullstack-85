from fastapi import APIRouter
from schemas.balance_schemas import BalanceRequest, BalanceResponse, StepInfo
from services.parser import parse_equation
from services.balancer import balance_equation

router = APIRouter()


@router.post("/balance", response_model=BalanceResponse)
def balance(req: BalanceRequest):
    try:
        parsed = parse_equation(req.equation)
    except ValueError as e:
        return BalanceResponse(success=False, error=f"解析错误: {str(e)}")

    result = balance_equation(parsed)

    if not result["success"]:
        return BalanceResponse(
            success=False,
            error=result["error"],
            detail=result.get("detail"),
            steps=[StepInfo(**s) for s in result["steps"]],
        )

    return BalanceResponse(
        success=True,
        balanced=result["balanced"],
        coefficients=result["coefficients"],
        species=result["species"],
        is_ionic=result["is_ionic"],
        steps=[StepInfo(**s) for s in result["steps"]],
    )
