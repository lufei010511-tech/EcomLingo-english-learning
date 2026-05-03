from fastapi import APIRouter

from app.api.v1 import (
    admin_sentences,
    admin_users,
    admin_stats,
    admin_words,
    admin_xhs_dialogues,
    auth,
    dialogues,
    exam,
    health,
    notebook,
    plan,
    public_words,
    speaking,
    study,
    xhs_login_qr,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(study.router)
api_router.include_router(notebook.router)
api_router.include_router(public_words.router)
api_router.include_router(plan.router)
api_router.include_router(exam.router)
api_router.include_router(speaking.router)
api_router.include_router(admin_stats.router)
api_router.include_router(admin_words.router)
api_router.include_router(admin_sentences.router)
api_router.include_router(admin_users.router)
api_router.include_router(admin_xhs_dialogues.router)
api_router.include_router(dialogues.router)
api_router.include_router(xhs_login_qr.router)
