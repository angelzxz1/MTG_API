from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from models.deck import DeckResponse
from services.deck_builder import build_deck
from services.scryfall import scryfall_client

router = APIRouter(prefix="/api/v1", tags=["deck"])


class BuildDeckRequest(BaseModel):
    commander: str = Field(
        ...,
        description="Exact or fuzzy name of the commander card",
        examples=["Atraxa, Praetors' Voice"],
    )
    num_lands: int = Field(
        ...,
        ge=30,
        le=45,
        description="Number of lands to include (Commander standard: 35-38)",
        examples=[36],
    )
    budget_usd: float = Field(
        ...,
        gt=0,
        description="Total budget in USD (excludes ramp package)",
        examples=[100.0],
    )


@router.post(
    "/deck/build",
    response_model=DeckResponse,
    summary="Build a Commander deck",
    description=(
        "Builds a 100-card Commander deck for the specified commander. "
        "The ramp package (Sol Ring, Arcane Signet, signets, talismans) is always "
        "included and does NOT count against the budget. "
        "The budget covers the remaining non-land cards and non-basic lands."
    ),
)
async def build_commander_deck(request: BuildDeckRequest) -> DeckResponse:
    try:
        return await build_deck(
            commander_name=request.commander,
            num_lands=request.num_lands,
            budget_usd=request.budget_usd,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Deck building failed: {exc}")


@router.get(
    "/commander/search",
    summary="Search for a commander",
    description="Lookup a commander by name and return its color identity and details.",
)
async def search_commander(
    q: str = Query(..., description="Commander name (fuzzy search supported)"),
):
    card = await scryfall_client.get_card_by_name(q)
    if card is None:
        raise HTTPException(status_code=404, detail=f"Commander '{q}' not found.")
    return card
