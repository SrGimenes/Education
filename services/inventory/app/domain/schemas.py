from pydantic import BaseModel


class PartOut(BaseModel):
    part_no: str
    part_name: str
    supplier: str | None
    shelf: str | None
    total: int
    unit_cost: float
    inv_value: str
    reorder_limit: int
    status_icon: str
    attachments: str | None


class InventoryResponse(BaseModel):
    items: list[PartOut]
    grand_total: str


class StockUpdateRequest(BaseModel):
    action: str  # receive / use
    qty: int


class NewPartRequest(BaseModel):
    part_no: str
    part_name: str
    supplier: str | None = None
    shelf: str | None = None
    qty_received: int = 1
    qty_reorder: int = 0
    unit_cost: float = 0.0
