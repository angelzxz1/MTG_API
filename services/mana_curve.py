from typing import Dict, List

from models.card import CardInfo
from models.deck import LandSuggestion, ManaCurve
from utils.color_utils import BASIC_LANDS, parse_mana_symbols


def calculate_mana_curve(cards: List[CardInfo]) -> ManaCurve:
    """
    Build a mana-curve summary from all non-land cards.
    Color symbol counts are used downstream to proportion basic lands.
    """
    distribution: Dict[str, int] = {}
    color_symbols: Dict[str, float] = {}
    total_cmc = 0.0
    card_count = 0

    for card in cards:
        if card.type_line and "Land" in card.type_line:
            continue

        bucket = str(int(card.cmc)) if card.cmc < 7 else "7+"
        distribution[bucket] = distribution.get(bucket, 0) + 1
        total_cmc += card.cmc
        card_count += 1

        if card.mana_cost:
            for color, count in parse_mana_symbols(card.mana_cost).items():
                color_symbols[color] = color_symbols.get(color, 0) + count

    avg_cmc = round(total_cmc / card_count, 2) if card_count else 0.0
    sorted_dist = dict(
        sorted(
            distribution.items(),
            key=lambda kv: int(kv[0].replace("+", "")) if kv[0] != "7+" else 7,
        )
    )

    return ManaCurve(
        distribution=sorted_dist,
        color_symbols={k: int(v) for k, v in color_symbols.items()},
        average_cmc=avg_cmc,
    )


def suggest_lands(
    color_identity: List[str],
    num_lands: int,
    non_basic_candidates: List[CardInfo],
    mana_curve: ManaCurve,
    land_budget: float,
) -> LandSuggestion:
    """
    Build a land suggestion:
      - Fill non-basics cheapest-first up to land_budget.
      - Distribute remaining slots as basic lands proportioned by color symbol demand.
    """
    # --- Non-basic selection ---
    # Keep at least one basic per color so the deck can always produce its colors
    min_basics = max(len(color_identity), 1)
    max_non_basics = num_lands - min_basics

    selected_non_basics: List[CardInfo] = []
    spent = 0.0
    for land in non_basic_candidates:
        if len(selected_non_basics) >= max_non_basics:
            break
        price = land.price_usd or 0.0
        if spent + price <= land_budget:
            selected_non_basics.append(land)
            spent += price

    num_basics = num_lands - len(selected_non_basics)

    # --- Color ratios from mana-symbol demand ---
    symbol_counts = mana_curve.color_symbols
    identity_symbols = {c: symbol_counts.get(c, 1) for c in color_identity}
    total_symbols = sum(identity_symbols.values()) or len(color_identity) or 1
    color_ratios = {c: identity_symbols[c] / total_symbols for c in color_identity}

    # --- Basic land distribution ---
    basics: Dict[str, int] = {}
    if not color_identity:
        basics["Wastes"] = num_basics
    else:
        colors = list(color_identity)
        remaining = num_basics
        for i, color in enumerate(colors):
            land_name = BASIC_LANDS.get(color, color)
            if i == len(colors) - 1:
                basics[land_name] = max(1, remaining)
            else:
                count = max(1, round(color_ratios[color] * num_basics))
                count = min(count, remaining - (len(colors) - i - 1))
                basics[land_name] = count
                remaining -= count

    return LandSuggestion(
        total_lands=num_lands,
        basics=basics,
        non_basics=selected_non_basics,
        total_non_basics=len(selected_non_basics),
        color_ratios={k: round(v, 3) for k, v in color_ratios.items()},
    )
