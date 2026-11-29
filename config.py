#===== IMPORTS =====

import os


#===== BOT TOKEN =====

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
TOKEN_FILE = BASE_DIR / "bot_token.txt"

BOT_TOKEN = TOKEN_FILE.read_text(encoding="utf-8").strip()

if not BOT_TOKEN:
    raise RuntimeError("Bot token is missing!")

#===== ADMIN IDS =====

ADMIN_IDS = [
    2079655933
]


#===== BASE DIRECTORY =====

BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)


#===== DATA FOLDER =====

DATA_FOLDER = os.path.join(
    BASE_DIR,
    "data"
)


#===== MAIN DATA FILES =====

PLAYERS_FILE = os.path.join(
    DATA_FOLDER,
    "players.json"
)

TOURNAMENTS_FILE = os.path.join(DATA_FOLDER, "tournaments.json")




TOURSETS_FOLDER = os.path.join(
    DATA_FOLDER,
    "toursets"
)

TEAMS_FILE = os.path.join(
    DATA_FOLDER,
    "teams.json"
)

AUCTION_FILE = os.path.join(
    DATA_FOLDER,
    "auction.json"
)

BIDS_FILE = os.path.join(
    DATA_FOLDER,
    "bids.json"
)

SOLD_FILE = os.path.join(
    DATA_FOLDER,
    "sold.json"
)

SETTINGS_FILE = os.path.join(
    DATA_FOLDER,
    "settings.json"
)


PLAYER_SETS_FOLDER = os.path.join(
    BASE_DIR,
    "data",
    "mega_auction_sets",
    "legends_auction_sets",
    "players_sets"
)


