from contextlib import asynccontextmanager

from fastapi import FastAPI

from moneuxforge.api.routes import analytics, campaigns, render, review, ship, specs
from moneuxforge.db import init_db
from moneuxforge.ship.scheduler import create_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    scheduler = create_scheduler()
    scheduler.start()
    app.state.scheduler = scheduler
    yield
    scheduler.shutdown()


app = FastAPI(title="MoneuxForge", lifespan=lifespan)

app.include_router(campaigns.router)
app.include_router(specs.router)
app.include_router(review.router)
app.include_router(render.router)
app.include_router(ship.router)
app.include_router(analytics.router)
