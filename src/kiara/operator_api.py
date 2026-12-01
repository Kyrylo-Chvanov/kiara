from typing import Any

from fastapi import APIRouter, HTTPException

from kiara.escalation.tools import queue

router = APIRouter(prefix="/handoffs", tags=["operator"])


@router.get("")
def list_handoffs() -> list[dict[str, Any]]:
    return [handoff.model_dump(mode="json") for handoff in queue().list()]


@router.post("/{number}/attend")
def attend_handoff(number: str) -> dict[str, Any]:
    handoff = queue().attend(number)
    if handoff is None:
        raise HTTPException(status_code=404, detail=f"There is no handoff with number {number}")
    return handoff.model_dump(mode="json")
