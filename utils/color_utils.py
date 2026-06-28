import re
from itertools import combinations
from typing import Dict, List, Tuple


BASIC_LANDS: Dict[str, str] = {
    "W": "Plains",
    "U": "Island",
    "B": "Swamp",
    "R": "Mountain",
    "G": "Forest",
}

# Maps every 2-color pair to its signet
SIGNETS: Dict[frozenset, str] = {
    frozenset(["W", "U"]): "Azorius Signet",
    frozenset(["U", "B"]): "Dimir Signet",
    frozenset(["B", "R"]): "Rakdos Signet",
    frozenset(["R", "G"]): "Gruul Signet",
    frozenset(["G", "W"]): "Selesnya Signet",
    frozenset(["W", "B"]): "Orzhov Signet",
    frozenset(["U", "R"]): "Izzet Signet",
    frozenset(["B", "G"]): "Golgari Signet",
    frozenset(["R", "W"]): "Boros Signet",
    frozenset(["G", "U"]): "Simic Signet",
}

# Maps every 2-color pair to its talisman
TALISMANS: Dict[frozenset, str] = {
    frozenset(["W", "U"]): "Talisman of Progress",
    frozenset(["U", "B"]): "Talisman of Dominance",
    frozenset(["B", "R"]): "Talisman of Indulgence",
    frozenset(["R", "G"]): "Talisman of Impulse",
    frozenset(["G", "W"]): "Talisman of Unity",
    frozenset(["W", "B"]): "Talisman of Hierarchy",
    frozenset(["U", "R"]): "Talisman of Creativity",
    frozenset(["B", "G"]): "Talisman of Resilience",
    frozenset(["R", "W"]): "Talisman of Conviction",
    frozenset(["G", "U"]): "Talisman of Curiosity",
}

# Generic ramp alternatives offered as replacements
RAMP_REPLACEMENTS: List[str] = [
    "Fellwar Stone",
    "Mind Stone",
    "Thought Vessel",
    "Commander's Sphere",
    "Chromatic Lantern",
    "Darksteel Ingot",
    "Worn Powerstone",
    "Hedron Archive",
    "Gilded Lotus",
    "Thran Dynamo",
    "Prismatic Lens",
    "Everflowing Chalice",
    "Coalition Relic",
    "Wayfarer's Bauble",
]


def get_ramp_cards(color_identity: List[str]) -> Tuple[List[str], List[str]]:
    """Return (signet_names, talisman_names) for the given color identity."""
    pairs = [frozenset(p) for p in combinations(color_identity, 2)]
    signets = [SIGNETS[p] for p in pairs if p in SIGNETS]
    talismans = [TALISMANS[p] for p in pairs if p in TALISMANS]
    return signets, talismans


def parse_mana_symbols(mana_cost: str) -> Dict[str, float]:
    """Return a dict of color -> symbol count from a mana cost string."""
    symbols = re.findall(r"\{([^}]+)\}", mana_cost)
    counts: Dict[str, float] = {}
    for sym in symbols:
        if sym in ("W", "U", "B", "R", "G"):
            counts[sym] = counts.get(sym, 0) + 1
        elif "/" in sym:
            # Hybrid: give 0.5 credit to each color
            for part in sym.split("/"):
                if part in ("W", "U", "B", "R", "G"):
                    counts[part] = counts.get(part, 0) + 0.5
    return counts


def commander_name_to_edhrec_slug(name: str) -> str:
    """Convert a card name to EDHREC's URL slug format."""
    slug = name.lower()
    slug = re.sub(r"[',\.]", "", slug)
    slug = re.sub(r"\s+", "-", slug)
    slug = re.sub(r"[^a-z0-9-]", "", slug)
    slug = re.sub(r"-+", "-", slug)
    return slug.strip("-")
