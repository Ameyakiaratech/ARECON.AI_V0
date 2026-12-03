"""Bid Query API: contractor pre-bid query workbook (client queries follow the same pattern later).

The workbook is generated on each request and returned as a download. Nothing is stored on the server.
"""

from fastapi import APIRouter, Response

from app.api.deps import ContainerDep, CurrentUserDep
from app.schemas.bid_query import ContractorQueryRequest
from app.services.bid_queries.contractor import build_contractor_workbook, build_filename

router = APIRouter(prefix="/bid-queries", tags=["bid-queries"])

XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.post(
    "/contractor/workbook",
    response_class=Response,
    responses={200: {"content": {XLSX_MEDIA_TYPE: {}}, "description": "Filled pre-bid query workbook"}},
)
async def contractor_workbook(
    body: ContractorQueryRequest,
    container: ContainerDep,
    user: CurrentUserDep,
) -> Response:
    content = build_contractor_workbook(body)
    filename = build_filename(body.vendor_name)
    await container.audit.record(
        "bid_query.contractor_workbook",
        actor=user.username,
        payload={"vendor": body.vendor_name, "project": body.project_name, "queries": len(body.queries)},
    )
    return Response(
        content=content,
        media_type=XLSX_MEDIA_TYPE,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )
