"""/keys uç noktaları."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.schemas.auth import ApiPrincipalOut
from app.security.api_keys import ApiPrincipal
from app.security.deps import require_read_public

router = APIRouter(tags=["keys"])


@router.get("/keys/whoami", response_model=ApiPrincipalOut)
async def whoami(
    principal: Annotated[ApiPrincipal, Depends(require_read_public)],
) -> ApiPrincipalOut:
    return ApiPrincipalOut(scopes=sorted(principal.scopes))
