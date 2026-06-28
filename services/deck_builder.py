from typing import List

from config import settings
from models.card import CardInfo
from models.deck import BudgetSummary, DeckResponse, RampPackage, ReplacementSuggestions
from services.edhrec import edhrec_client
from services.mana_curve import calculate_mana_curve, suggest_lands
from services.scryfall import scryfall_client
from utils.color_utils import get_ramp_cards

ALWAYS_RAMP = ["Sol Ring", "Arcane Signet"]
BASIC_LAND_NAMES = {"Plains", "Island", "Swamp", "Mountain", "Forest", "Wastes"}


async def build_deck(
    commander_name: str,
    num_lands: int,
    budget_usd: float,
) -> DeckResponse:
    notes: List[str] = []

    # ------------------------------------------------------------------ #
    # 1. Commander lookup
    # ------------------------------------------------------------------ #
    commander = await scryfall_client.get_card_by_name(commander_name)
    if commander is None:
        raise ValueError(f"Commander '{commander_name}' not found on Scryfall.")

    color_identity = commander.color_identity

    # ------------------------------------------------------------------ #
    # 2. Ramp package
    # ------------------------------------------------------------------ #
    signet_names, talisman_names = get_ramp_cards(color_identity)
    all_ramp_names = ALWAYS_RAMP + signet_names + talisman_names

    ramp_data = await scryfall_client.get_cards_by_names(all_ramp_names)

    always_included = [ramp_data[n] for n in ALWAYS_RAMP if n in ramp_data]
    signets = [ramp_data[n] for n in signet_names if n in ramp_data]
    talismans = [ramp_data[n] for n in talisman_names if n in ramp_data]
    all_ramp_cards: List[CardInfo] = always_included + signets + talismans

    ramp_price = sum(c.price_usd or 0.0 for c in all_ramp_cards)
    ramp_package = RampPackage(
        always_included=always_included,
        signets=signets,
        talismans=talismans,
        total_cards=len(all_ramp_cards),
        total_price_usd=round(ramp_price, 2),
    )

    # ------------------------------------------------------------------ #
    # 3. Slot accounting
    # Commander occupies slot 0; remaining 99 = lands + ramp + main_deck
    # ------------------------------------------------------------------ #
    main_deck_slots = max(0, 99 - num_lands - len(all_ramp_cards))

    # ------------------------------------------------------------------ #
    # 4. EDHREC recommendations
    # ------------------------------------------------------------------ #
    edhrec_names = await edhrec_client.get_commander_cards(commander.name)
    if not edhrec_names:
        notes.append(
            "Could not retrieve EDHREC recommendations. "
            "Verify the commander name or try again later."
        )

    # Filter out commander, basics, and already-included ramp
    ramp_lower = {n.lower() for n in all_ramp_names}
    excluded_lower = {commander.name.lower()} | ramp_lower | {n.lower() for n in BASIC_LAND_NAMES}
    filtered_names = [n for n in edhrec_names if n.lower() not in excluded_lower]

    # Fetch extra cards to account for filtering losses
    fetch_names = filtered_names[: main_deck_slots * 4]

    # ------------------------------------------------------------------ #
    # 5. Batch price lookup
    # ------------------------------------------------------------------ #
    card_data = await scryfall_client.get_cards_by_names(fetch_names)

    def in_identity(card: CardInfo) -> bool:
        return all(c in color_identity for c in card.color_identity)

    def is_land(card: CardInfo) -> bool:
        return bool(card.type_line and "Land" in card.type_line)

    candidates: List[CardInfo] = []
    for name in fetch_names:
        card = card_data.get(name.lower())
        if card and in_identity(card) and not is_land(card):
            candidates.append(card)

    # ------------------------------------------------------------------ #
    # 6. Budget allocation and card selection
    # Budget split: (1 - land_budget_ratio) for deck, land_budget_ratio for lands
    # ------------------------------------------------------------------ #
    land_budget = budget_usd * settings.land_budget_ratio
    deck_budget = budget_usd - land_budget

    # First pass: keep EDHREC ranking order; skip cards that exceed remaining budget
    main_deck: List[CardInfo] = []
    deck_spent = 0.0
    for card in candidates:
        if len(main_deck) >= main_deck_slots:
            break
        price = card.price_usd or 0.0
        if deck_spent + price <= deck_budget:
            main_deck.append(card)
            deck_spent += price

    # Second pass: fill remaining slots with cheapest available EDHREC cards
    # so the deck always reaches 99 cards regardless of budget
    if len(main_deck) < main_deck_slots:
        selected_lower = {c.name.lower() for c in main_deck}
        cheap_fill = [c for c in candidates if c.name.lower() not in selected_lower]
        cheap_fill.sort(key=lambda c: c.price_usd or 0.0)
        for card in cheap_fill:
            if len(main_deck) >= main_deck_slots:
                break
            main_deck.append(card)
        notes.append(
            f"Budget of ${deck_budget:.2f} reached early; "
            f"remaining slots filled with the cheapest synergy cards from EDHREC."
        )

    # ------------------------------------------------------------------ #
    # 7. Mana curve
    # ------------------------------------------------------------------ #
    mana_curve = calculate_mana_curve(all_ramp_cards + main_deck)

    # ------------------------------------------------------------------ #
    # 8. Land suggestion
    # ------------------------------------------------------------------ #
    non_basic_candidates = await scryfall_client.search_lands(color_identity)
    land_suggestion = suggest_lands(
        color_identity=color_identity,
        num_lands=num_lands,
        non_basic_candidates=non_basic_candidates,
        mana_curve=mana_curve,
        land_budget=land_budget,
    )

    land_spent = sum(l.price_usd or 0.0 for l in land_suggestion.non_basics)

    # ------------------------------------------------------------------ #
    # 9. Replacement suggestions
    # Cards from EDHREC that didn't make the deck (too expensive or no slot).
    # Shown in original EDHREC synergy order so the best upgrades appear first.
    # ------------------------------------------------------------------ #
    selected_lower = {c.name.lower() for c in main_deck}
    upgrade_pool = [c for c in candidates if c.name.lower() not in selected_lower]
    replacements = ReplacementSuggestions(
        reason=(
            "Estas son las cartas más sinérgicas de EDHREC para este comandante "
            "que no entraron al mazo. Agrégalas si aumentas el presupuesto o "
            "quieres intercambiar alguna carta."
        ),
        alternatives=upgrade_pool[:12],
    )

    # ------------------------------------------------------------------ #
    # 10. Budget summary
    # ------------------------------------------------------------------ #
    total_spent = deck_spent + land_spent
    budget_summary = BudgetSummary(
        total_usd=round(budget_usd, 2),
        ramp_price_usd=round(ramp_price, 2),
        main_deck_used_usd=round(deck_spent, 2),
        lands_used_usd=round(land_spent, 2),
        total_used_usd=round(total_spent, 2),
        remaining_usd=round(budget_usd - total_spent, 2),
    )

    return DeckResponse(
        commander=commander,
        ramp_package=ramp_package,
        main_deck=main_deck,
        land_suggestion=land_suggestion,
        mana_curve=mana_curve,
        replacements=replacements,
        budget=budget_summary,
        total_non_land_cards=len(all_ramp_cards) + len(main_deck),
        notes=notes,
    )
