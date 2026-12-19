"""İçerik baskısı (kart dili). Uçlar `?lang=tr|en` alır; verilmezse Türkçe baskı."""

from typing import Annotated, Literal

from fastapi import Query

Edition = Literal["tr", "en"]
EditionQuery = Annotated[Edition, Query(description="İçerik baskısı: tr ya da en")]
