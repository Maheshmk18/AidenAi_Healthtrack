"""HTTP routes for the configured patient and symptom logs."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status
from pymongo import ASCENDING
from pymongo.errors import PyMongoError

from app.database import get_patient_id, get_symptom_collection
from app.schemas import (
    PatientConfig,
    SymptomCreated,
    SymptomLog,
)

router = APIRouter(prefix="/api", tags=["healthtrack"])


@router.get("/patient", response_model=PatientConfig)
def get_patient_config() -> PatientConfig:
    """Return the single patient ID used by this tracker."""
    return PatientConfig(patient_id=get_patient_id())


@router.post(
    "/symptoms",
    response_model=SymptomCreated,
    status_code=status.HTTP_201_CREATED,
)
def create_symptom(symptom: SymptomLog) -> SymptomCreated:
    """Validate and save a symptom log for the configured patient."""
    if symptom.patient_id != get_patient_id():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This tracker is configured for a different patient ID.",
        )

    try:
        get_symptom_collection().insert_one(symptom.model_dump())
    except (PyMongoError, RuntimeError) as error:
        raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Symptom storage is unavailable. Check the database configuration.",
        ) from error
    return SymptomCreated(
        **symptom.model_dump(),
        message="Symptom log created successfully.",
    )


@router.get(
    "/patients/{patient_id}/symptoms",
    response_model=list[SymptomLog],
)
def get_patient_symptoms(
    patient_id: Annotated[str, Path(min_length=1, max_length=100)],
) -> list[SymptomLog]:
    """Return configured patient logs ordered from oldest to newest."""
    if patient_id != get_patient_id():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This tracker is configured for a different patient ID.",
        )

    try:
        documents = (
            get_symptom_collection()
            .find({"patient_id": patient_id})
            .sort("timestamp", ASCENDING)
        )
        return [
            SymptomLog.model_validate(
                {key: value for key, value in document.items() if key != "_id"}
            )
            for document in documents
        ]
    except (PyMongoError, RuntimeError) as error:
        raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Symptom storage is unavailable. Check the database configuration.",
        ) from error
