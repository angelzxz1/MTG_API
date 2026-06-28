import asyncio
from typing import Any, Dict, List, Optional

import httpx

from config import settings
from models.card import CardInfo


class ScryfallClient:
    def __init__(self) -> None:
        self.base_url = settings.scryfall_base_url
        self.timeout = settings.request_timeout

    def _parse_card(self, data: Dict[str, Any]) -> CardInfo:
        prices = data.get("prices", {})
        price_usd: Optional[float] = None
        raw_price = prices.get("usd")
        if raw_price:
            try:
                price_usd = float(raw_price)
            except (ValueError, TypeError):
                pass

        # Image URL — handle double-faced cards
        image_url: Optional[str] = None
        if "image_uris" in data:
            image_url = data["image_uris"].get("normal")
        elif data.get("card_faces"):
            face = data["card_faces"][0]
            image_url = face.get("image_uris", {}).get("normal")

        # Mana cost — use front face for double-faced cards
        mana_cost: Optional[str] = data.get("mana_cost")
        if mana_cost is None and data.get("card_faces"):
            mana_cost = data["card_faces"][0].get("mana_cost")

        return CardInfo(
            name=data["name"],
            mana_cost=mana_cost,
            cmc=float(data.get("cmc", 0)),
            type_line=data.get("type_line"),
            oracle_text=data.get("oracle_text"),
            color_identity=data.get("color_identity", []),
            price_usd=price_usd,
            image_url=image_url,
            scryfall_uri=data.get("scryfall_uri"),
        )

    async def get_card_by_name(self, name: str) -> Optional[CardInfo]:
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.get(
                    f"{self.base_url}/cards/named",
                    params={"fuzzy": name},
                    timeout=self.timeout,
                )
                if resp.status_code == 200:
                    return self._parse_card(resp.json())
            except Exception:
                pass
        return None

    async def get_cards_by_names(self, names: List[str]) -> Dict[str, CardInfo]:
        """Batch-fetch cards via the /cards/collection endpoint (75 per request)."""
        results: Dict[str, CardInfo] = {}
        for i in range(0, len(names), 75):
            batch = names[i : i + 75]
            async with httpx.AsyncClient() as client:
                try:
                    resp = await client.post(
                        f"{self.base_url}/cards/collection",
                        json={"identifiers": [{"name": n} for n in batch]},
                        timeout=self.timeout,
                    )
                    if resp.status_code == 200:
                        for card_data in resp.json().get("data", []):
                            card = self._parse_card(card_data)
                            results[card.name] = card
                            results[card.name.lower()] = card
                except Exception:
                    pass
            await asyncio.sleep(0.1)
        return results

    async def search_lands(self, color_identity: List[str]) -> List[CardInfo]:
        """
        Search Scryfall for non-basic lands whose color identity is a subset
        of the commander's, sorted cheapest-first.
        """
        if not color_identity:
            return []

        color_str = "".join(color_identity)
        query = f"t:land id<={color_str} -t:basic -t:snow game:paper"

        cards: List[CardInfo] = []
        page = 1
        async with httpx.AsyncClient() as client:
            while len(cards) < 200:
                try:
                    resp = await client.get(
                        f"{self.base_url}/cards/search",
                        params={
                            "q": query,
                            "order": "usd",
                            "dir": "asc",
                            "unique": "cards",
                            "page": page,
                        },
                        timeout=self.timeout,
                    )
                    if resp.status_code != 200:
                        break
                    data = resp.json()
                    for card_data in data.get("data", []):
                        card = self._parse_card(card_data)
                        if card.price_usd is not None:
                            cards.append(card)
                    if not data.get("has_more"):
                        break
                    page += 1
                    await asyncio.sleep(0.1)
                except Exception:
                    break
        return cards


scryfall_client = ScryfallClient()
