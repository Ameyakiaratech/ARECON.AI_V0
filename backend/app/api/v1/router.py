from fastapi import APIRouter

from app.api.v1 import auth, bid_queries, pre_tender, question_bank, tenders

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(tenders.router)
api_router.include_router(question_bank.router)
api_router.include_router(pre_tender.router)
api_router.include_router(pre_tender.bank_router)
api_router.include_router(bid_queries.router)
