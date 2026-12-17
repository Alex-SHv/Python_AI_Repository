from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .database import get_db
from ..services.ab_testing import assign_variant


router = APIRouter(
    prefix="/api/v1/experiments",
    tags=["A/B Testing Assignments"]
)


class AssignmentRequest(BaseModel):
    participant_id: str = Field(min_length=1, max_length=100)


class AssignmentResponse(BaseModel):
    experiment_id: int
    participant_id: str
    variant: str


@router.post(
    "/{experiment_id}/assignment",
    response_model=AssignmentResponse
)
def get_assignment(
    experiment_id: int,
    body: AssignmentRequest,
    db: Session = Depends(get_db)
):

    try:
        assignment = assign_variant(
            db=db,
            experiment_id=experiment_id,
            participant_id=body.participant_id
        )

        return AssignmentResponse(
            experiment_id=assignment.experiment_id,
            participant_id=assignment.participant_id,
            variant=assignment.variant
        )

    except ValueError as error:
        raise HTTPException(
            status_code=404 if str(error) == "Эксперимент не найден" else 409,
            detail=str(error)
        )