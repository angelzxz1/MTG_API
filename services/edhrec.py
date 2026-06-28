from typing import List

import httpx

from config import settings
from utils.color_utils import commander_name_to_edhrec_slug


class EdhrecClient:
    def __init__(self) -> None:
        self.base_url = settings.edhrec_base_url
        self.timeout = settings.request_timeout

    async def get_commander_cards(self, commander_name: str) -> List[str]:
        """Return a list of recommended card names for the given commander."""
        slug = commander_name_to_edhrec_slug(commander_name)
        url = f"{self.base_url}/pages/commanders/{slug}.json"

        async with httpx.AsyncClient() as client:
            try:
                resp = await client.get(
                    url,
                    timeout=self.timeout,
                    follow_redirects=True,
                    headers={"User-Agent": "MTG-DeckBuilder-API/1.0"},
                )
                if resp.status_code != 200:
                    return []
                return self._extract_names(resp.json())
            except Exception as exc:
                print(f"[EDHREC] Error fetching {url}: {exc}")
                return []

    def _extract_names(self, data: dict) -> List[str]:
        names: List[str] = []

        # Primary path: container > json_dict > cardlists
        try:
            cardlists = (
                data.get("container", {})
                .get("json_dict", {})
                .get("cardlists", [])
            )
            for cardlist in cardlists:
                # Skip "new cards" sections — they have sparse data
                if "new" in cardlist.get("tag", "").lower():
                    continue
                for view in cardlist.get("cardviews", []):
                    name = view.get("name")
                    if name:
                        names.append(name)
        except Exception:
            pass

        # Fallback: top-level cardlist
        if not names:
            try:
                for item in data.get("cardlist", []):
                    if isinstance(item, dict):
                        name = item.get("name")
                        if name:
                            names.append(name)
            except Exception:
                pass

        # Deduplicate while preserving EDHREC ranking order
        seen: set = set()
        unique: List[str] = []
        for name in names:
            if name not in seen:
                seen.add(name)
                unique.append(name)
        return unique


edhrec_client = EdhrecClient()
