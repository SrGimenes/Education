from pydantic import BaseModel


class TicketOut(BaseModel):
    id: int
    line: str
    machine: str
    description: str
    priority: str
    status: str
    creator: str
    timestamp: str
    photos: list[str]


class TicketUpdateRequest(BaseModel):
    status: str
