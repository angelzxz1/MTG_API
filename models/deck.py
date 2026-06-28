from pydantic import BaseModel
from typing import List, Dict, Optional
from models.card import CardInfo


class ManaCurve(BaseModel):
    distribution: Dict[str, int]
    color_symbols: Dict[str, int]
    average_cmc: float


class RampPackage(BaseModel):
    always_included: List[CardInfo]
    signets: List[CardInfo]
    talismans: List[CardInfo]
    total_cards: int
    total_price_usd: float


class LandSuggestion(BaseModel):
    total_lands: int
    basics: Dict[str, int]
    non_basics: List[CardInfo]
    total_non_basics: int
    color_ratios: Dict[str, float]


class BudgetSummary(BaseModel):
    total_usd: float
    ramp_price_usd: float
    main_deck_used_usd: float
    lands_used_usd: float
    total_used_usd: float
    remaining_usd: float


class ReplacementSuggestions(BaseModel):
    reason: str
    alternatives: List[CardInfo]


class DeckResponse(BaseModel):
    commander: CardInfo
    ramp_package: RampPackage
    main_deck: List[CardInfo]
    land_suggestion: LandSuggestion
    mana_curve: ManaCurve
    replacements: ReplacementSuggestions
    budget: BudgetSummary
    total_non_land_cards: int
    notes: List[str]
