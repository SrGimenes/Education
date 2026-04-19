from __future__ import annotations

from datetime import date
from pydantic import BaseModel


class LineOut(BaseModel):
    id: int
    name: str


class MachineOut(BaseModel):
    id: int
    name: str
    expired: bool


class TaskOut(BaseModel):
    id: int
    part: str
    activity: str
    frequency: int
    due_date: str
    is_expired: bool
    is_reported: bool


class CriticalTaskOut(BaseModel):
    id: int
    line: str
    machine: str
    part: str
    activity: str
    frequency: int
    due_date: str
    is_reported: bool


class ReportDoneRequest(BaseModel):
    pass  # task id comes from path


class CompleteTaskRequest(BaseModel):
    generate_word: bool = False


class HistoryOut(BaseModel):
    date: str
    line: str
    machine: str
    part: str
    activity: str


class AllMachinesMapOut(BaseModel):
    """line_name -> [machine_names]"""
    pass
