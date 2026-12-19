from fastapi import APIRouter

from app.api.v1 import (
    admin,
    analytics,
    applicants,
    applications,
    auth,
    dashboard,
    ipos,
    portfolio,
    trackers,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)
api_router.include_router(ipos.router)
api_router.include_router(trackers.router)
api_router.include_router(applicants.router)
api_router.include_router(applications.router)
api_router.include_router(portfolio.router)
api_router.include_router(analytics.router)
api_router.include_router(admin.router)
