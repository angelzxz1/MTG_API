# MTG Commander Deck Builder API

FastAPI backend for building Commander (EDH) decks. Given a commander, a land count, and a budget, it returns a full 99-card deck with an automatic ramp package, EDHREC-sourced card recommendations, a mana curve analysis, land suggestions, and upgrade recommendations.

## Features

- **Automatic ramp package** — Sol Ring, Arcane Signet, and all signets/talismans for the commander's color identity pairs (e.g. an Esper commander gets 3 signets + 3 talismans). Ramp is always included and does not count against the budget.
- **EDHREC integration** — card recommendations pulled in synergy order from `json.edhrec.com`.
- **Budget-aware selection** — two-pass algorithm: first fills slots with the highest-synergy cards that fit the budget, then fills any remaining slots with the cheapest available cards to guarantee a full 99.
- **Budget split** — 25% of the budget goes to non-basic lands, 75% to the main deck.
- **Mana curve & color analysis** — CMC distribution and color-symbol ratios across the deck.
- **Land suggestions** — mix of non-basics (within the land budget, fetched from Scryfall) and basics proportioned by color demand.
- **Upgrade suggestions** — the top EDHREC synergy cards that didn't make the cut, shown in priority order for when you increase the budget.
- **Scryfall-backed commander search** — fuzzy name lookup with color identity, price, and image data.

## Requirements

- Python 3.10+
- Dependencies listed in `requirements.txt`

## Setup

```bash
# Create and activate a virtual environment (optional but recommended)
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the development server
uvicorn main:app --reload
```

The API will be available at `http://localhost:8000`.  
Interactive docs: `http://localhost:8000/docs`

## Endpoints

### `POST /api/v1/deck/build`

Builds a full Commander deck.

**Request body:**

```json
{
  "commander": "Raffine, Scheming Seer",
  "num_lands": 36,
  "budget_usd": 100.0
}
```

| Field | Type | Constraints | Description |
|---|---|---|---|
| `commander` | string | required | Exact or fuzzy commander name |
| `num_lands` | integer | 30–45 | Number of lands in the deck |
| `budget_usd` | float | > 0 | Budget in USD (excludes ramp package) |

**Response:** `DeckResponse` — commander info, ramp package, main deck cards, land suggestion, mana curve, budget summary, and upgrade suggestions.

---

### `GET /api/v1/commander/search?q={name}`

Looks up a commander by name (fuzzy match via Scryfall) and returns its card data including color identity, mana cost, type line, and price.

---

### `GET /health`

Returns `{"status": "ok"}`.

## Configuration

Settings are read from a `.env` file (all optional):

| Variable | Default | Description |
|---|---|---|
| `LAND_BUDGET_RATIO` | `0.25` | Fraction of budget allocated to non-basic lands |
| `REQUEST_TIMEOUT` | `30` | HTTP timeout in seconds for external API calls |

## External APIs

| Service | Usage |
|---|---|
| [Scryfall](https://scryfall.com/docs/api) | Card data, prices, images, fuzzy name search, land search |
| [EDHREC](https://edhrec.com) | Commander card recommendations (via `json.edhrec.com`) |

## Project Structure

```
MTG_API/
├── main.py              # FastAPI app + CORS middleware
├── config.py            # Settings (pydantic-settings)
├── requirements.txt
├── models/
│   ├── card.py          # CardInfo schema
│   └── deck.py          # DeckResponse, RampPackage, LandSuggestion, etc.
├── routers/
│   └── deck.py          # POST /deck/build, GET /commander/search
├── services/
│   ├── deck_builder.py  # Orchestrates the full deck-building pipeline
│   ├── edhrec.py        # EDHREC JSON scraper
│   ├── scryfall.py      # Scryfall API client (batch lookup, land search)
│   └── mana_curve.py    # CMC distribution + land ratio calculations
└── utils/
    └── color_utils.py   # Signet/talisman mappings, color symbol parsing
```
