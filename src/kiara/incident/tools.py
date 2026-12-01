from functools import cache
from typing import Any

from pydantic import ValidationError

from kiara.incident.storage import Category, IncidentStore, NewIncident


@cache
def store() -> IncidentStore:
    return IncidentStore()


def create_incident(category: Category, description: str) -> dict[str, Any]:
    """Registers a customer incident in the BABI database and returns it.

    Args:
        category: The type of problem.
        description: Short summary of the problem, without card numbers, passwords or other personal data.

    Returns:
        The created incident with its number, or an error message if the data is not valid.
    """
    try:
        new = NewIncident(category=category, description=description)
    except ValidationError as error:
        return {"status": "error", "message": _summary(error)}
    incident = store().create(new)
    return {"status": "created", "incident": incident.model_dump(mode="json")}


def _summary(error: ValidationError) -> str:
    return "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors())
