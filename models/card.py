from pydantic import BaseModel
from typing import Optional, List


class CardInfo(BaseModel):
    name: str
    mana_cost: Optional[str] = None
    cmc: float = 0.0
    type_line: Optional[str] = None
    oracle_text: Optional[str] = None
    color_identity: List[str] = []
    price_usd: Optional[float] = None
    image_url: Optional[str] = None
    scryfall_uri: Optional[str] = None
