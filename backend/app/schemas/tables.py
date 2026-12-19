"""Masa şemaları."""

from datetime import date
from typing import Annotated

from pydantic import BaseModel, StringConstraints

TableName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]


class TableCreate(BaseModel):
    name: TableName


class TableOut(BaseModel):
    code: str
    name: str
    member_count: int
    is_owner: bool


class TableMemberRow(BaseModel):
    username: str
    total_score: float
    games: int
    rank: int
    is_me: bool
    is_owner: bool


class TableDetail(TableOut):
    week_start: date
    week_end: date
    revealed_sets: int
    members: list[TableMemberRow]
