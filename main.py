from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers.deck import router

app = FastAPI(
    title="MTG Commander Deck Builder API",
    description=(
        "Backend API for building Commander (EDH) decks. "
        "Provide a commander, number of lands, and a budget — "
        "get back a full deck with ramp package, EDHREC-sourced cards, "
        "mana curve analysis, and land suggestions."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/", tags=["health"])
async def root():
    return {
        "name": "MTG Commander Deck Builder API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
    }


@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok"}
