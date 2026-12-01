import os
import json
import random
import uuid
import math

from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from config import (
    AUCTION_FILE,
    PLAYER_SETS_FOLDER,
    DATA_FOLDER,
)

from storage.json_manager import (
    load_json,
    save_json,
)

from utils.image_helper import resolve_search_player_image

from utils.image_helper import get_player_image_url


# ====== AUCTION HISTORY FILE ======

AUCTIONS_FILE = os.path.join(
    DATA_FOLDER,
    "auctions.json"
)


# ====== LIVE AUCTIONS FOLDER ======

LIVE_AUCTIONS_FOLDER = os.path.join(
    DATA_FOLDER,
    "live_auctions"
)

os.makedirs(
    LIVE_AUCTIONS_FOLDER,
    exist_ok=True
)


# ====== CURRENT CHAT CONTEXT ======

CURRENT_CHAT_ID = None


# ====== SET CHAT CONTEXT ======

def set_chat_context(chat_id):

    global CURRENT_CHAT_ID

    CURRENT_CHAT_ID = chat_id


# ====== GET LIVE AUCTION FILE ======

def get_live_auction_file(
    chat_id=None
):

    if chat_id is None:

        chat_id = CURRENT_CHAT_ID

    if chat_id is None:

        return AUCTION_FILE

    return os.path.join(
        LIVE_AUCTIONS_FOLDER,
        f"{chat_id}.json"
    )


# ====== CREATE AUCTION ======

def create_auction(
    chat_id,
    host_id,
    host_username,
    auction_type="mega"
):

    # =========================
    # SET GROUP CONTEXT
    # =========================

    set_chat_context(
        chat_id
    )

    # =========================
    # CHECK EXISTING AUCTION
    # =========================

    current = get_auction(
        chat_id
    )

    if current:

        if current.get(
            "status"
        ) not in [
            "ENDED",
            "CANCELLED"
        ]:

            return "already_exists"

    # =========================
    # CREATE AUCTION ID
    # =========================

    auction_id = (
        "AUC-"
        + uuid.uuid4().hex[:8].upper()
    )

    # =========================
    # CREATE LIVE AUCTION
    # =========================

    auction = {

        "auction_id": auction_id,

        "auction_name": (
            "Mega Auction"
        ),

        "auction_type": auction_type,

        "chat_id": chat_id,

        "host_id": host_id,

        "host_username": (
            host_username
        ),

        "status": "WAITING",

        "loaded_set": None,

        "current_set": None,

        "current_index": 0,

        "players": [],

        "current_player": None,

        "current_bid": 0,

        "leading_team": None,

        "leading_manager_id": None,

        "timer": 20,

        "timer_version": 0,

        "auction_message_id": None,

        "auction_chat_id": None,

        "skip_votes": [],

        "pending_bid": None,

        "teams": [],

        "sold_players": [],

        "unsold_players": [],
       
		#===== SQUAD SETTINGS =====
		
		"squad_min": None,
		"squad_max": None,
		"os_limit": None,
		
		"squad_settings_locked": False,
		"squad_setup_started": False,    
	}
			    
    # =========================
    # SAVE LIVE AUCTION
    # =========================

    save_auction(
        auction
    )

    # =========================
    # SAVE AUCTION HISTORY
    # =========================

    auctions = load_json(
        AUCTIONS_FILE
    )

    if not isinstance(
        auctions,
        list
    ):

        auctions = []

    auctions.append({

        "auction_id": auction_id,

        "auction_name": (
            "Mega Auction"
        ),

        "auction_type": auction_type,

        "chat_id": chat_id,

        "host_id": host_id,

        "host_username": (
            host_username
        ),

        "status": "WAITING",

        "players": [],

        "sold_players": [],

        "unsold_players": [],

        "teams": [],

        "created_at": None,

        "ended_at": None
    })

    save_json(
        AUCTIONS_FILE,
        auctions
    )

    return auction


#===== SQUAD LIMIT DEFAULTS =====

DEFAULT_MIN_SQUAD = 18
DEFAULT_MAX_SQUAD = 25
DEFAULT_OS_LIMIT = 8
SQUAD_SETUP_TIMEOUT = 45


# ====== GET LIVE AUCTION ======

def get_auction(
    chat_id=None
):

    file_path = (
        get_live_auction_file(
            chat_id
        )
    )

    auction = load_json(
        file_path
    )

    if not isinstance(
        auction,
        dict
    ):

        return None

    return auction


# ====== SAVE LIVE AUCTION ======

def save_auction(
    auction
):

    if not isinstance(
        auction,
        dict
    ):

        return False

    chat_id = auction.get(
        "chat_id"
    )

    if chat_id is None:

        return False

    file_path = (
        get_live_auction_file(
            chat_id
        )
    )

    save_json(
        file_path,
        auction
    )

    return True


# ====== GET AUCTION HISTORY ======

def get_auctions():

    auctions = load_json(
        AUCTIONS_FILE
    )

    if not isinstance(
        auctions,
        list
    ):

        return []

    return auctions
    
#===== SAVE RESTORE SNAPSHOT =====

def save_restore_snapshot(
    auction
):

    if not isinstance(
        auction,
        dict
    ):

        return False

    auctions = load_json(
        AUCTIONS_FILE
    )

    if not isinstance(
        auctions,
        list
    ):

        auctions = []

    import time

    snapshot = dict(
        auction
    )

    now = time.time()

    snapshot[
        "restore_saved_at"
    ] = now

    snapshot[
        "restore_available_until"
    ] = (
        now + (2 * 60 * 60)
    )

    snapshot[
        "status"
    ] = "ENDED"

    auction_id = snapshot.get(
        "auction_id"
    )

    if not auction_id:

        return False

    # Remove old snapshot
    auctions = [
        item
        for item in auctions
        if not isinstance(
            item,
            dict
        )
        or item.get(
            "auction_id"
        ) != auction_id
    ]

    # Save complete auction data
    auctions.append(
        snapshot
    )

    save_json(
        AUCTIONS_FILE,
        auctions
    )

    return True


#===== RESTORE AUCTION =====

def restore_auction(
    auction_id,
    host_id
):

    auctions = load_json(
        AUCTIONS_FILE
    )

    if not isinstance(
        auctions,
        list
    ):

        return "not_found"

    import time

    for snapshot in auctions:

        if not isinstance(
            snapshot,
            dict
        ):

            continue

        if snapshot.get(
            "auction_id"
        ) != auction_id:

            continue

        #===== ORIGINAL HOST ONLY =====

        if snapshot.get(
            "host_id"
        ) != host_id:

            return "not_host"

        #===== RESTORE TIME CHECK =====

        restore_until = snapshot.get(
            "restore_available_until"
        )

        if not restore_until:

            return "expired"

        try:

            restore_until = float(
                restore_until
            )

        except (
            TypeError,
            ValueError
        ):

            return "expired"

        if time.time() > restore_until:

            return "expired"

        #===== COPY COMPLETE AUCTION =====

        restored = dict(
            snapshot
        )

        #===== RESTORE STATUS =====

        restored[
            "status"
        ] = "WAITING"

        #===== REMOVE RESTORE METADATA =====

        restored.pop(
            "restore_saved_at",
            None
        )

        restored.pop(
            "restore_available_until",
            None
        )

        #===== SAVE LIVE AUCTION =====

        if not save_auction(
            restored
        ):

            return "save_error"

        return restored

    return "not_found"


#===== APPLY DEFAULT SQUAD LIMITS =====

def apply_default_squad_limits(
    chat_id
):

    auction = get_auction(
        chat_id
    )

    if not auction:
        return "no_auction"

    if auction.get(
        "squad_settings_locked",
        False
    ):
        return auction

    auction["squad_min"] = (
        DEFAULT_MIN_SQUAD
    )

    auction["squad_max"] = (
        DEFAULT_MAX_SQUAD
    )

    auction["os_limit"] = (
        DEFAULT_OS_LIMIT
    )

    auction["squad_settings_locked"] = True
    auction["squad_setup_started"] = True

    save_auction(
        auction
    )

    return auction


#===== GET SQUAD LIMITS =====

def get_squad_limits(
    chat_id
):

    auction = get_auction(
        chat_id
    )

    if not auction:
        return None

    return {
        "min": auction.get(
            "squad_min"
        ),

        "max": auction.get(
            "squad_max"
        ),

        "os": auction.get(
            "os_limit"
        ),

        "locked": auction.get(
            "squad_settings_locked",
            False
        )
    }


#===== CHECK PLAYER SQUAD LIMIT =====

def check_player_limits(
    team,
    player
):

    squad_max = team.get(
        "_squad_max"
    )

    os_limit = team.get(
        "_os_limit"
    )

    players = team.get(
        "players",
        []
    )

    if squad_max is not None:

        if len(players) >= int(
            squad_max
        ):

            return "squad_full"

    #===== CHECK OVERSEAS =====

    if player.get(
        "overseas",
        False
    ):

        overseas_count = 0

        for existing_player in players:

            if existing_player.get(
                "overseas",
                False
            ):

                overseas_count += 1

        if (
            os_limit is not None
            and overseas_count >= int(
                os_limit
            )
        ):

            return "os_full"

    return True
    
    
    
    
# ====== GET PLAYER SETS ======

def get_player_sets():

    sets = []

    if not os.path.exists(
        PLAYER_SETS_FOLDER
    ):

        return sets

    for file_name in os.listdir(
        PLAYER_SETS_FOLDER
    ):

        if file_name.endswith(
            ".json"
        ):

            sets.append(
                file_name[:-5]
            )

    return sorted(
        sets
    )





# ===== LOAD PLAYER SET =====

def load_player_set(set_name, chat_id):

    # ===== SET GROUP CONTEXT =====

    set_chat_context(chat_id)

    # ===== GET GROUP AUCTION =====

    auction = get_auction(chat_id)

    if not auction:
        return "no_auction"

    # ===== DON'T LOAD DURING AUCTION =====

    if auction.get("status") == "RUNNING":
        return "auction_running"

    # ===== DON'T LOAD CLOSED AUCTION =====

    if auction.get("status") in ["ENDED", "CANCELLED"]:
        return "auction_ended"

    # ===== NORMALIZE SET NAME =====

    set_name = str(set_name).strip().lower()

    if set_name.endswith(".json"):
        set_name = set_name[:-5]

    # ===== BOT DIRECTORY =====

    BOT_DIR = os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))
    )

    # ===== SELECT AUCTION PLAYER SETS =====

    auction_type = str(auction.get("auction_type", "mega")).strip().lower()

    if auction_type == "legends":
        PLAYER_SETS_PATH = os.path.join(
            BOT_DIR,
            "data",
            "legends_auction_sets",
            "players_sets"
        )
    elif auction_type == "mini":
        PLAYER_SETS_PATH = os.path.join(
            BOT_DIR,
            "data",
            "mini_auction_sets",
            "players_sets"
        )
    else:
        PLAYER_SETS_PATH = os.path.join(
            BOT_DIR,
            "data",
            "mega_auction_sets",
            "players_sets"
        )

    # ===== SET FILE =====

    file_path = os.path.join(
        PLAYER_SETS_PATH,
        f"{set_name}.json"
    )

    print("PLAYER SET FILE:", file_path)

    if not os.path.isfile(file_path):
        return False

    # ===== LOAD PLAYERS =====

    players = load_json(file_path)

    if not isinstance(players, list) or not players:
        return False

    # ===== LOADED SET HISTORY =====

    loaded_sets = auction.get("loaded_sets", [])

    if not isinstance(loaded_sets, list):
        loaded_sets = []

    # Normalize history for duplicate checking
    loaded_sets = [
        str(name).strip().lower().removesuffix(".json")
        for name in loaded_sets
    ]

    # ===== PREVENT DUPLICATE SET =====

    if set_name in loaded_sets:
        return "set_already_loaded"

    # ===== RANDOMIZE PLAYERS =====

    players = list(players)
    random.shuffle(players)

    # ===== MARK PLAYERS WITH SET NAME =====

    for player in players:
        if isinstance(player, dict):
            player["_auction_set"] = set_name

    # ===== SAVE LOADED SET HISTORY =====

    loaded_sets.append(set_name)
    auction["loaded_sets"] = loaded_sets

    # ===== CURRENT SET =====

    auction["loaded_set"] = set_name
    auction["current_set"] = set_name
    auction["current_index"] = 0

    # ===== SAVE CURRENT SET PLAYERS =====

    auction["current_set_players"] = [
        dict(player)
        for player in players
        if isinstance(player, dict)
    ]

    # ===== ADD PLAYERS TO AUCTION POOL =====

    existing_players = auction.get("players", [])

    if not isinstance(existing_players, list):
        existing_players = []

    existing_players.extend(players)
    auction["players"] = existing_players

    # ===== RESET CURRENT PLAYER =====

    auction["current_player"] = None
    auction["current_bid"] = 0
    auction["leading_team"] = None
    auction["leading_manager_id"] = None

    # ===== RESET TIMER =====

    auction["timer"] = 20

    auction["timer_version"] = (
        auction.get("timer_version", 0) + 1
    )

    # ===== RESET BID STATE =====

    auction["skip_votes"] = []
    auction["pending_bid"] = None

    # ===== WAITING =====

    auction["status"] = "WAITING"

    # ===== SAVE AUCTION =====

    save_auction(auction)

    return len(players)

# ====== START AUCTION ======

def start_auction(
    chat_id
):

    # =========================
    # GET GROUP AUCTION
    # =========================

    auction = get_auction(
        chat_id
    )

    if not auction:

        return "no_auction"

    # =========================
    # CHECK RUNNING
    # =========================

    if auction.get(
        "status"
    ) == "RUNNING":

        return "already_running"

    # =========================
    # GET REMAINING PLAYERS
    # =========================

    players = auction.get(
        "players",
        []
    )

    if not players:

        return "no_players"

    # =========================
    # SELECT NEXT PLAYER
    # =========================

    player = random.choice(
        players
    )

    # =========================
    # REMOVE SELECTED PLAYER
    # =========================

    players.remove(
        player
    )

    auction["players"] = players

    # =========================
    # START PLAYER AUCTION
    # =========================

    auction["status"] = "RUNNING"

    auction["current_player"] = (
        player
    )

    # =========================
    # SET BASE PRICE
    # =========================

    auction["current_bid"] = float(
        player.get(
            "base_price",
            0
        )
    )

    # =========================
    # RESET LEADING TEAM
    # =========================

    auction["leading_team"] = None

    auction["leading_manager_id"] = None

    # =========================
    # RESET TIMER
    # =========================

    auction["timer"] = 20

    auction["timer_version"] = (
        auction.get(
            "timer_version",
            0
        ) + 1
    )

    # =========================
    # RESET PLAYER STATE
    # =========================

    auction["skip_votes"] = []

    auction["pending_bid"] = None

    # =========================
    # UPDATE PLAYER INDEX
    # =========================

    auction["current_index"] = (
        auction.get(
            "current_index",
            0
        ) + 1
    )

    # =========================
    # SAVE
    # =========================

    save_auction(
        auction
    )

    return player


# ====== BUILD AUCTION TEXT ======

def build_auction_text(
    chat_id=None
):

    auction = get_auction(
        chat_id
    )

    if not auction:

        return "❌ No active auction."

    # =========================
    # CURRENT PLAYER
    # =========================

    player = auction.get(
        "current_player"
    )

    if not player:

        return "❌ No current player."

    # =========================
    # TEAMS
    # =========================

    teams = auction.get(
        "teams",
        []
    )

    # =========================
    # SKIP VOTES
    # =========================

    skip_votes = len(
        auction.get(
            "skip_votes",
            []
        )
    )

    # =========================
    # LEADING TEAM
    # =========================

    leading_team = auction.get(
        "leading_team"
    )

    if leading_team is None:

        leading_team = (
            "No Bids Yet"
        )

    # =========================
    # BUILD TEXT
    # =========================

    return (
        "🏏 <b>IPL MEGA AUCTION</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"

        f"👤 <b>Player:</b> "
        f"{player.get('name', 'Unknown')}\n"

        f"🏏 <b>Role:</b> "
        f"{player.get('role', 'Unknown')}\n"

        f"💰 <b>Base Price:</b> "
        f"₹{float(player.get('base_price', 0)):.2f} Cr\n\n"

        "━━━━━━━━━━━━━━━━━━━━\n\n"

        f"💰 <b>Current Price:</b> "
        f"₹{float(auction.get('current_bid', 0)):.2f} Cr\n"

        f"👥 <b>Leading Team:</b> "
        f"{leading_team}\n"

        f"⏳ <b>Time Left:</b> "
        f"{auction.get('timer', 0)} sec\n"

        f"⏭ <b>Skip Votes:</b> "
        f"{skip_votes}/{len(teams)}"
    )


# ====== ADD TEAM ======

def add_team(
    name,
    purse,
    manager_username=None,
    manager_id=None
):

    # ====== GET AUCTION ======

    auction = get_auction()

    if not auction:
        return False

    # ====== CHECK AUCTION STATUS ======

    if auction.get("status") in [
        "ENDED",
        "CANCELLED"
    ]:
        return False

    # ====== GET TEAMS ======

    teams = auction.get(
        "teams",
        []
    )

    # ====== CHECK DUPLICATE TEAM ======

    for team in teams:

        if team.get(
            "name",
            ""
        ).lower() == name.lower():

            return False

    # ====== CHECK DUPLICATE MANAGER ======

    if manager_id is not None:

        for team in teams:

            if team.get(
                "manager_id"
            ) == manager_id:

                return False

    # ====== CREATE TEAM ======

    team = {
        "name": name,
        "purse": float(purse),
        "manager_username": manager_username,
        "manager_id": manager_id,
        "players": []
    }

    # ====== ADD TEAM ======

    teams.append(
        team
    )

    auction["teams"] = teams

    # ====== SAVE AUCTION ======

    save_auction(
        auction
    )

    return True


# ====== GET TEAMS ======

def get_teams():

    auction = get_auction()

    if not auction:

        return []

    return auction.get(
        "teams",
        []
    )


# ====== REMOVE TEAM ======

def remove_team(
    team_name
):

    auction = get_auction()

    if not auction:

        return False

    # =========================
    # GET TEAMS
    # =========================

    teams = auction.get(
        "teams",
        []
    )

    # =========================
    # FIND TEAM
    # =========================

    for team in teams:

        if team.get(
            "name",
            ""
        ).lower() == team_name.lower():

            teams.remove(
                team
            )

            auction["teams"] = (
                teams
            )

            save_auction(
                auction
            )

            return True

    return False


# ====== PLACE BID LEGACY ======

def place_bid(
    increment
):

    auction = get_auction()

    if not auction:

        return False

    # =========================
    # CHECK RUNNING
    # =========================

    if auction.get(
        "status"
    ) != "RUNNING":

        return False

    # =========================
    # APPLY INCREMENT
    # =========================

    current_bid = float(
        auction.get(
            "current_bid",
            0
        )
    )

    auction["current_bid"] = (
        current_bid + float(
            increment
        )
    )

    # =========================
    # RESET TIMER
    # =========================

    auction["timer"] = 20

    auction["timer_version"] = (
        auction.get(
            "timer_version",
            0
        ) + 1
    )

    # =========================
    # SAVE
    # =========================

    save_auction(
        auction
    )

    return auction



# ====== MANAGER BID ======

def manager_bid(
    chat_id,
    user_id,
    bid_amount
):
    # =========================
    # GET GROUP AUCTION
    # =========================

    auction = get_auction(chat_id)

    if not auction:
        return "no_auction"

    try:
        if int(auction.get("chat_id")) != int(chat_id):
            return "no_auction"
    except (TypeError, ValueError):
        return "no_auction"

    # =========================
    # CHECK AUCTION STATUS
    # =========================

    if auction.get("status") == "PAUSED":
        return "auction_paused"

    if auction.get("status") != "RUNNING":
        return "not_running"

    # =========================
    # CHECK TIMER
    # =========================

    try:
        timer = float(auction.get("timer", 0))
    except (TypeError, ValueError):
        timer = 0

    if timer <= 0:
        return "time_over"

    # =========================
    # VALIDATE BID AMOUNT
    # =========================

    try:
        bid_amount = float(bid_amount)
    except (TypeError, ValueError):
        return "invalid_bid"

    if not math.isfinite(bid_amount) or bid_amount <= 0:
        return "invalid_bid"

    # =========================
    # GET CURRENT PLAYER
    # =========================

    current_player = auction.get("current_player")

    if not isinstance(current_player, dict):
        return "no_player"

    # =========================
    # FIND REGISTERED MANAGER
    # CHECK THIS BEFORE BID AMOUNT
    # =========================

    teams = auction.get("teams", [])

    if not isinstance(teams, list):
        return "not_manager"

    team = None

    try:
        normalized_user_id = int(user_id)
    except (TypeError, ValueError):
        return "not_manager"

    for current_team in teams:
        if not isinstance(current_team, dict):
            continue

        manager_id = current_team.get("manager_id")

        if manager_id is None:
            continue

        try:
            normalized_manager_id = int(manager_id)
        except (TypeError, ValueError):
            continue

        if normalized_manager_id == normalized_user_id:
            team = current_team
            break

    if team is None:
        return "not_manager"

    # =========================
    # GET CURRENT BID
    # =========================

    try:
        current_bid = float(auction.get("current_bid", 0))
    except (TypeError, ValueError):
        current_bid = 0.0

    # =========================
    # CHECK BID IS HIGHER
    # =========================

    if bid_amount <= current_bid:
        return "bid_too_low"

    # =========================
    # CHECK BASE PRICE
    # FIRST BID ONLY
    # =========================

    if current_bid <= 0:
        try:
            base_price = float(
                current_player.get("base_price", 0)
            )
        except (TypeError, ValueError):
            base_price = 0.0

        if bid_amount < base_price:
            return "below_base_price"

    # =========================
    # PREVENT BIDDING AGAINST SELF
    # =========================

    if auction.get("leading_team") == team.get("name"):
        return "already_leading"

    # =========================
    # CHECK SQUAD MAXIMUM
    # =========================

    squad = team.get("players", [])

    if not isinstance(squad, list):
        squad = []

    try:
        squad_max = int(auction.get("squad_max") or 25)
    except (TypeError, ValueError):
        squad_max = 25

    if len(squad) >= squad_max:
        return "squad_full"

    # =========================
    # CHECK OVERSEAS LIMIT
    # =========================

    player_is_overseas = (
        current_player.get("overseas", False) is True
    )

    if player_is_overseas:
        overseas_count = sum(
            1
            for squad_player in squad
            if isinstance(squad_player, dict)
            and squad_player.get("overseas", False) is True
        )

        try:
            os_limit = int(auction.get("os_limit") or 8)
        except (TypeError, ValueError):
            os_limit = 8

        if overseas_count >= os_limit:
            return "os_limit_reached"

    # =========================
    # CHECK TEAM PURSE
    # =========================

    try:
        purse = float(team.get("purse", 0))
    except (TypeError, ValueError):
        purse = 0.0

    if bid_amount > purse:
        return "insufficient_purse"

    # =========================
    # ACCEPT BID
    # =========================

    auction["current_bid"] = bid_amount
    auction["leading_team"] = team.get("name")
    auction["leading_manager_id"] = normalized_user_id

    # =========================
    # RESET TIMER
    # =========================

    auction["timer"] = 20
    auction["timer_version"] = (
        auction.get("timer_version", 0) + 1
    )

    # =========================
    # SAVE AUCTION
    # =========================

    if not save_auction(auction):
        return "save_error"

    # =========================
    # RETURN RESULT
    # =========================

    return {
        "success": True,
        "team": team.get("name"),
        "bid": bid_amount
    }


# ====== PAUSE AUCTION ======

def pause_auction(chat_id):

    auction = get_auction(chat_id)

    if not auction:
        return "no_auction"

    if auction.get("status") != "RUNNING":
        return "not_running"

    if not auction.get("current_player"):
        return "no_player"

    auction["status"] = "PAUSED"

    auction["timer_version"] = (
        auction.get("timer_version", 0) + 1
    )

    if not save_auction(auction):
        return "save_error"

    return auction
    
    
    

#===== RESUME AUCTION ========

def resume_auction(chat_id):

    auction = get_auction(
        chat_id
    )

    if not auction:
        return "no_auction"

    if auction.get("status") != "PAUSED":
        return "not_paused"

    if not auction.get("current_player"):
        return "no_player"

    timer = auction.get(
        "timer",
        0
    )

    if timer <= 0:
        return "time_over"

    auction["status"] = "RUNNING"

    auction["timer_version"] = (
        auction.get(
            "timer_version",
            0
        ) + 1
    )

    save_auction(
        auction
    )

    return auction

    
# ====== COMPLETE SOLD PLAYER ======

def complete_sold_player(chat_id):

    auction = get_auction(
        chat_id
    )

    if not auction:
        return "no_auction"

    player = auction.get(
        "current_player"
    )

    if not player:
        return "no_player"

    winning_team_name = auction.get(
        "leading_team"
    )

    if not winning_team_name:
        return "no_winner"

    bid_amount = float(
        auction.get(
            "current_bid",
            0
        )
    )

    teams = auction.get(
        "teams",
        []
    )

    winning_team = None

    for team in teams:

        if (
            str(
                team.get(
                    "name",
                    ""
                )
            ).lower()
            ==
            str(
                winning_team_name
            ).lower()
        ):

            winning_team = team
            break

    if winning_team is None:
        return "team_not_found"

    purse = float(
        winning_team.get(
            "purse",
            0
        )
    )

    if bid_amount > purse:
        return "insufficient_purse"

    # =========================
    # CREATE SQUAD PLAYER
    # =========================

    squad_player = {
        "id": player.get(
            "id"
        ),
        "name": player.get(
            "name",
            "Unknown"
        ),
        "country": player.get(
            "country",
            "Unknown"
        ),
        "overseas": player.get(
            "overseas",
            False
        ),
        "base_price": player.get(
            "base_price",
            0
        ),
        "sold_price": bid_amount,
        "price": bid_amount
    }

    # =========================
    # ADD TO SQUAD
    # =========================

    players = winning_team.get(
        "players",
        []
    )

    if not isinstance(
        players,
        list
    ):

        players = []

    players.append(
        squad_player
    )

    winning_team["players"] = (
        players
    )

    # =========================
    # DEDUCT PURSE
    # =========================

    winning_team["purse"] = (
        purse - bid_amount
    )

    # =========================
    # SOLD HISTORY
    # =========================

    sold_players = auction.get(
        "sold_players",
        []
    )

    if not isinstance(
        sold_players,
        list
    ):

        sold_players = []

    sold_players.append({
        "id": player.get(
            "id"
        ),
        "name": player.get(
            "name",
            "Unknown"
        ),
        "team": winning_team.get(
            "name",
            winning_team_name
        ),
        "price": bid_amount
    })

    auction["sold_players"] = (
        sold_players
    )

    auction["teams"] = teams

    # =========================
    # CLEAR CURRENT PLAYER
    # =========================

    auction["current_player"] = None

    auction["current_bid"] = 0

    auction["leading_team"] = None

    auction["leading_manager_id"] = None

    # =========================
    # SAVE
    # =========================

    save_auction(
        auction
    )

    return {
        "success": True,
        "team": winning_team.get(
            "name",
            winning_team_name
        ),
        "player": player.get(
            "name",
            "Unknown"
        ),
        "price": bid_amount,
        "remaining_purse": winning_team.get(
            "purse",
            0
        )
    }
    
                            
#===== GET TEAM SQUAD =====

def get_team_squad(chat_id, team_name):

    auction = get_auction(chat_id)

    if not auction:
        return None

    teams = auction.get(
        "teams",
        []
    )

    for team in teams:

        if team.get("name", "").lower() == team_name.lower():

            return team

    return None
    
            
#===== SET SQUAD LIMITS =====

def set_squad_limits(
    chat_id,
    min_squad,
    max_squad,
    os_limit
):

    auction = get_auction(
        chat_id
    )

    if not auction:
        return "no_auction"

    if auction.get("status") in [
        "ENDED",
        "CANCELLED"
    ]:
        return "auction_ended"

    if auction.get(
        "squad_settings_locked",
        False
    ):
        return "already_locked"

    try:

        min_squad = int(
            min_squad
        )

        max_squad = int(
            max_squad
        )

        os_limit = int(
            os_limit
        )

    except (
        TypeError,
        ValueError
    ):

        return "invalid"

    if min_squad < 1:
        return "invalid_min"

    if max_squad < min_squad:
        return "invalid_max"

    if os_limit < 0:
        return "invalid_os"

    if os_limit > max_squad:
        return "invalid_os"

    auction["squad_min"] = min_squad
    auction["squad_max"] = max_squad
    auction["os_limit"] = os_limit

    auction["squad_settings_locked"] = True
    auction["squad_setup_started"] = True

    save_auction(
        auction
    )

    return auction


#===== APPLY DEFAULT SQUAD LIMITS =====

def apply_default_squad_limits(
    chat_id
):

    auction = get_auction(
        chat_id
    )

    if not auction:
        return "no_auction"

    if auction.get(
        "squad_settings_locked",
        False
    ):
        return auction

    auction["squad_min"] = (
        DEFAULT_MIN_SQUAD
    )

    auction["squad_max"] = (
        DEFAULT_MAX_SQUAD
    )

    auction["os_limit"] = (
        DEFAULT_OS_LIMIT
    )

    auction["squad_settings_locked"] = True
    auction["squad_setup_started"] = True

    save_auction(
        auction
    )

    return auction


#===== GET SQUAD LIMITS =====

def get_squad_limits(
    chat_id
):

    auction = get_auction(
        chat_id
    )

    if not auction:
        return None

    return {
        "min": auction.get(
            "squad_min"
        ),

        "max": auction.get(
            "squad_max"
        ),

        "os": auction.get(
            "os_limit"
        ),

        "locked": auction.get(
            "squad_settings_locked",
            False
        )
    }


#===== CHECK PLAYER SQUAD LIMIT =====

def check_player_limits(
    team,
    player
):

    squad_max = team.get(
        "_squad_max"
    )

    os_limit = team.get(
        "_os_limit"
    )

    players = team.get(
        "players",
        []
    )

    if squad_max is not None:

        if len(players) >= int(
            squad_max
        ):

            return "squad_full"

    #===== CHECK OVERSEAS =====

    if player.get(
        "overseas",
        False
    ):

        overseas_count = 0

        for existing_player in players:

            if existing_player.get(
                "overseas",
                False
            ):

                overseas_count += 1

        if (
            os_limit is not None
            and overseas_count >= int(
                os_limit
            )
        ):

            return "os_full"

    return True

    # =========================
    # SAVE SOLD PLAYER HISTORY
    # =========================

    sold_players = auction.get(
        "sold_players",
        []
    )

    sold_players.append({

        "id": player.get(
            "id"
        ),

        "name": player.get(
            "name"
        ),

        "team": winning_team.get(
            "name"
        ),

        "price": bid_amount
    })

    auction["sold_players"] = (
        sold_players
    )

    # =========================
    # SAVE TEAMS
    # =========================

    auction["teams"] = teams

    # =========================
    # SAVE AUCTION
    # =========================

    save_auction(
        auction
    )

    # =========================
    # RETURN SOLD RESULT
    # =========================

    return {

        "success": True,

        "team": winning_team.get(
            "name"
        ),

        "player": player.get(
            "name"
        ),

        "price": bid_amount,

        "remaining_purse": (
            winning_team.get(
                "purse"
            )
        )
    }



#===== SAVE RESTORE SNAPSHOT =====

def save_restore_snapshot(
    auction
):

    if not isinstance(
        auction,
        dict
    ):

        return False

    auctions = load_json(
        AUCTIONS_FILE
    )

    if not isinstance(
        auctions,
        list
    ):

        auctions = []

    snapshot = dict(
        auction
    )

    snapshot["restore_saved_at"] = (
        __import__("time").time()
    )

    snapshot["restore_available_until"] = (
        __import__("time").time()
        + (2 * 60 * 60)
    )

    snapshot["status"] = "ENDED"

    auction_id = snapshot.get(
        "auction_id"
    )

    if not auction_id:

        return False

    # Remove old snapshot of same auction
    auctions = [
        item
        for item in auctions
        if not isinstance(item, dict)
        or item.get("auction_id") != auction_id
    ]

    auctions.append(
        snapshot
    )

    save_json(
        AUCTIONS_FILE,
        auctions
    )

    return True
    

#===== RESTORE AUCTION =====

def restore_auction(
    auction_id,
    host_id
):

    auctions = load_json(
        AUCTIONS_FILE
    )

    if not isinstance(
        auctions,
        list
    ):

        return "not_found"

    import time

    for snapshot in auctions:

        if not isinstance(
            snapshot,
            dict
        ):

            continue

        if snapshot.get(
            "auction_id"
        ) != auction_id:

            continue

        #===== ORIGINAL HOST ONLY =====

        if snapshot.get(
            "host_id"
        ) != host_id:

            return "not_host"

        #===== CHECK RESTORE WINDOW =====

        restore_until = snapshot.get(
            "restore_available_until"
        )

        if not restore_until:

            return "expired"

        if time.time() > float(
            restore_until
        ):

            return "expired"

        #===== RESTORE FULL DATA =====

        restored = dict(
            snapshot
        )

        restored["status"] = "WAITING"

        restored.pop(
            "restore_saved_at",
            None
        )

        restored.pop(
            "restore_available_until",
            None
        )

        #===== SAVE LIVE AUCTION =====

        save_auction(
            restored
        )

        return restored

    return "not_found"
    
        
                
        
                
#===== COMPLETE UNSOLD PLAYER =====

def complete_unsold_player(
    chat_id
):

    #===== GET AUCTION =====

    auction = get_auction(
        chat_id
    )

    if not auction:

        return "no_auction"

    #===== GET CURRENT PLAYER =====

    player = auction.get(
        "current_player"
    )

    if not player:

        return "no_player"

    #===== GET UNSOLD HISTORY =====

    unsold_players = auction.get(
        "unsold_players",
        []
    )

    if not isinstance(
        unsold_players,
        list
    ):

        unsold_players = []

    #===== SAVE UNSOLD PLAYER =====

    unsold_players.append({

        "id": player.get(
            "id"
        ),

        "name": player.get(
            "name",
            "Unknown"
        ),

        "base_price": player.get(
            "base_price",
            0
        )
    })

    auction["unsold_players"] = (
        unsold_players
    )

    #===== CLEAR CURRENT PLAYER =====

    auction["current_player"] = None

    auction["current_bid"] = 0

    auction["leading_team"] = None

    auction["leading_manager_id"] = None

    auction["timer"] = 0

    auction["skip_votes"] = []

    auction["pending_bid"] = None

    #===== WAIT FOR NEXT PLAYER =====

    auction["status"] = "WAITING"

    #===== SAVE AUCTION =====

    save_auction(
        auction
    )

    #===== RETURN RESULT =====

    return {

        "success": True,

        "player": player.get(
            "name",
            "Unknown"
        )
    }
    
# =====================================================
# SEARCH PLAYER HELPERS (MANAGER)
# =====================================================

MODS_GROUP = -1004412945197


def search_context_allowed(chat_id, chat_type):
    if chat_type == "private":
        return True
    return chat_type in ("group", "supergroup") and chat_id == MODS_GROUP


def _search_normalize_id(raw_id):
    if isinstance(raw_id, bool):
        return None
    if isinstance(raw_id, int):
        return raw_id
    if isinstance(raw_id, str) and raw_id.strip().isdigit():
        return int(raw_id.strip())
    return None


def normalize_search_mode(raw_mode):
    """
    Normalize user mode input to ('Mega', 'M', folder_path) or None.
    Accepts 'mega', 'legend', 'legends'.
    """
    cleaned = str(raw_mode or "").strip().casefold()
    if cleaned == "mega":
        return (
            "Mega",
            "M",
            os.path.join(DATA_FOLDER, "mega_auction_sets", "players_sets"),
        )
    if cleaned in ("legend", "legends"):
        return (
            "Legends",
            "L",
            os.path.join(DATA_FOLDER, "legends_auction_sets", "players_sets"),
        )
    return None


def search_players_in_mode(raw_query, raw_mode):
    """
    Search a single mode ('mega' or 'legends'/'legend') by exact numeric ID
    or partial case-insensitive name (min 4 characters).
    Returns: (mode_label, matches, error_message)
    """
    mode_info = normalize_search_mode(raw_mode)
    if not mode_info:
        return (
            None,
            [],
            "❌ Mode must be <code>mega</code> or <code>legends</code>.\n"
            "Usage: <code>/search &lt;name or id&gt; &lt;mega/legends&gt;</code>",
        )

    mode_label, mode_code, folder = mode_info
    query = (raw_query or "").strip()

    if not query:
        return (
            mode_label,
            [],
            "❌ Usage: <code>/search &lt;name or id&gt; &lt;mega/legends&gt;</code>",
        )

    is_id_query = query.isascii() and query.isdigit()
    target_id = int(query) if is_id_query else None

    if not is_id_query and len(query) < 4:
        return (
            mode_label,
            [],
            "❌ Name search requires at least <b>4 letters</b>.",
        )

    if not os.path.isdir(folder):
        return mode_label, [], f"❌ Sets folder not found for <b>{mode_label}</b>."

    name_part = query.casefold()

    try:
        filenames = sorted(
            [
                f
                for f in os.listdir(folder)
                if f.lower().endswith(".json")
                and os.path.isfile(os.path.join(folder, f))
            ],
            key=str.casefold,
        )
    except OSError as exc:
        return mode_label, [], f"❌ Could not read sets folder: {exc}"

    matches = []

    for filename in filenames:
        file_path = os.path.join(folder, filename)
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                players = json.load(file)
        except (OSError, json.JSONDecodeError):
            continue

        if not isinstance(players, list):
            continue

        set_name = os.path.splitext(filename)[0]

        for idx, player in enumerate(players):
            if not isinstance(player, dict):
                continue

            pid = _search_normalize_id(player.get("id"))
            pname = str(player.get("name", "")).strip()

            if is_id_query:
                matched = pid == target_id
            else:
                matched = name_part in pname.casefold()

            if matched:
                matches.append({
                    "mode": mode_label,
                    "mode_code": mode_code,
                    "set_name": set_name,
                    "index": idx,
                    "player": player,
                })

    return mode_label, matches, None


def search_results_keyboard(matches):
    buttons = []

    for item in matches[:15]:
        player = item["player"]
        pid = player.get("id", "?")
        name = str(player.get("name", "Unknown"))
        mode_code = item["mode_code"]
        set_name = item["set_name"]
        idx = item["index"]

        # Dedicated specific callback with mode_code, set_name, player_id, and row index
        callback_data = f"srchspecific:{mode_code}:{set_name}:{pid}:{idx}"
        if len(callback_data.encode("utf-8")) > 64:
            callback_data = f"srchspecific:{mode_code}:{pid}:{idx}"

        buttons.append([
            InlineKeyboardButton(
                text=f"#{pid} • {name} [{set_name}]",
                callback_data=callback_data,
            )
        ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_specific_player_card(mode_code, raw_id, set_name=None, row_index=None):
    """
    Dedicated lookup for a specific player by mode_code ('M'/'L'), ID,
    optional set_name, and optional row_index.
    Returns: formatted_card_text or None
    """
    mode_label = "Mega" if mode_code == "M" else "Legends"
    folder_name = "mega_auction_sets" if mode_code == "M" else "legends_auction_sets"
    sets_folder = os.path.join(DATA_FOLDER, folder_name, "players_sets")
    target_id = _search_normalize_id(raw_id)

    if target_id is None:
        return None

    if set_name:
        candidate_files = [f"{set_name}.json"]
    else:
        if not os.path.isdir(sets_folder):
            return None
        candidate_files = sorted(
            [
                f
                for f in os.listdir(sets_folder)
                if f.lower().endswith(".json")
                and os.path.isfile(os.path.join(sets_folder, f))
            ],
            key=str.casefold,
        )

    for filename in candidate_files:
        file_path = os.path.join(sets_folder, filename)
        if not os.path.isfile(file_path):
            continue

        try:
            with open(file_path, "r", encoding="utf-8") as file:
                players = json.load(file)
        except (OSError, json.JSONDecodeError):
            continue

        if not isinstance(players, list):
            continue

        actual_set = os.path.splitext(filename)[0]

        # Check exact row_index first when provided
        if isinstance(row_index, int) and 0 <= row_index < len(players):
            candidate = players[row_index]
            if isinstance(candidate, dict) and _search_normalize_id(candidate.get("id")) == target_id:
                return format_search_player_card(mode_label, actual_set, candidate)

        # Fallback scan by ID inside the file
        for player in players:
            if not isinstance(player, dict):
                continue
            if _search_normalize_id(player.get("id")) == target_id:
                return format_search_player_card(mode_label, actual_set, player)

    return None

def resolve_search_player_image(player):
    """
    Fetch image URL from URLS_JSON (data/urls.json) by player name.
    Falls back to player['image'] if present, otherwise 'None'.
    """
    if not isinstance(player, dict):
        return "None"

    player_name = player.get("name", "")
    json_url = get_player_image_url(player_name)
    if json_url:
        return json_url

    fallback_image = str(player.get("image") or "").strip()
    return fallback_image if fallback_image else "None"
    
    
def format_search_player_card(mode_label, set_name, player):
    pid = player.get("id", "N/A")
    name = player.get("name", "Unknown")
    role = player.get("role", "N/A")
    country = player.get("country", "N/A")
    overseas = player.get("overseas", "N/A")
    image_url_or_ref = resolve_search_player_image(player)

    raw_price = player.get("base_price")
    if isinstance(raw_price, (int, float)) and not isinstance(raw_price, bool):
        price_text = f"₹{float(raw_price):.2f} Cr"
    else:
        price_text = str(raw_price) if raw_price is not None else "N/A"

    return (
        "🔎 <b>PLAYER DETAILS</b>\n\n"
        f"🔢 ID: <code>{pid}</code>\n"
        f"👤 Name: <b>{name}</b>\n"
        f"🏏 Mode: <b>{mode_label}</b>\n"
        f"📦 Set: <b>{set_name}</b>\n"
        f"🎯 Role: <b>{role}</b>\n"
        f"💰 Base price: <b>{price_text}</b>\n"
        f"🌎 Nationality: <b>{country}</b>\n"
        f"🌍 Overseas: <b>{overseas}</b>\n"
        f"🖼 Image: {image_url_or_ref}"
    )
    
    
#===================================
#=========MINI AUCTION 27=========
#===================================


# =====================================================
# MINI AUCTION 2027 (10 TEAMS & BUTTON SELECTION)
# =====================================================

# =====================================================
# MINI AUCTION 2027 (10 TEAMS & BUTTON SELECTION)
# =====================================================

_BOT_ROOT_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

MINI_TEAMS_FILE = os.path.join(
    DATA_FOLDER,
    "mini_auction_details.json",
)

MINI_TEAMS_FOLDER = os.path.join(
    DATA_FOLDER,
    "mini_auction_details",
)

MINI_PLAYER_SETS_FOLDER = os.path.join(
    DATA_FOLDER,
    "mini_auction_sets",
    "players_sets",
)


def _resolve_mini_candidates():
    """
    Return candidate paths for mini_auction_details.json and mini_auction_details/
    checking both DATA_FOLDER and _BOT_ROOT_DIR/data.
    """
    fallback_data_dir = os.path.join(_BOT_ROOT_DIR, "data")
    files = [MINI_TEAMS_FILE]
    folders = [MINI_TEAMS_FOLDER]

    alt_file = os.path.join(fallback_data_dir, "mini_auction_details.json")
    alt_folder = os.path.join(fallback_data_dir, "mini_auction_details")

    if os.path.abspath(alt_file) != os.path.abspath(MINI_TEAMS_FILE):
        files.append(alt_file)
    if os.path.abspath(alt_folder) != os.path.abspath(MINI_TEAMS_FOLDER):
        folders.append(alt_folder)

    return files, folders


def _normalize_mini_team_entry(entry, fallback_code=""):
    if not isinstance(entry, dict):
        return None

    team_code = str(
        entry.get("team_code")
        or entry.get("code")
        or entry.get("name")
        or fallback_code
    ).strip().upper()
    if not team_code:
        return None

    full_name = str(entry.get("name") or team_code).strip()

    try:
        purse = float(entry.get("purse", 0))
    except (TypeError, ValueError):
        purse = 0.0

    raw_players = entry.get("players", [])
    players = []
    if isinstance(raw_players, list):
        for p in raw_players:
            if not isinstance(p, dict):
                continue
            try:
                sold_val = float(p.get("sold_price", p.get("price", 0)))
            except (TypeError, ValueError):
                sold_val = 0.0
            try:
                base_val = float(p.get("base_price", 0))
            except (TypeError, ValueError):
                base_val = 0.0

            players.append({
                "id": p.get("id"),
                "name": str(p.get("name", "Unknown")),
                "role": str(p.get("role", "N/A")),
                "country": str(p.get("country", "Unknown")),
                "overseas": bool(p.get("overseas", False)),
                "base_price": base_val,
                "sold_price": sold_val,
                "price": sold_val,
            })

    return {
        "team_code": team_code,
        "name": team_code,
        "full_name": full_name,
        "purse": purse,
        "manager_username": None,
        "manager_id": None,
        "players": players,
    }


def _extract_teams_from_json_payload(raw_data):
    teams = []
    if isinstance(raw_data, list):
        for idx, item in enumerate(raw_data, start=1):
            normalized = _normalize_mini_team_entry(item, fallback_code=f"TEAM{idx}")
            if normalized:
                teams.append(normalized)
    elif isinstance(raw_data, dict):
        if isinstance(raw_data.get("teams"), list):
            for idx, item in enumerate(raw_data["teams"], start=1):
                normalized = _normalize_mini_team_entry(item, fallback_code=f"TEAM{idx}")
                if normalized:
                    teams.append(normalized)
        else:
            for key in sorted(raw_data.keys(), key=str.casefold):
                normalized = _normalize_mini_team_entry(raw_data[key], fallback_code=str(key))
                if normalized:
                    teams.append(normalized)
    return teams


def load_mini_preset_teams():
    """
    Load Mini Auction 2027 teams from mini_auction_details.json
    (list of team dicts, {"teams": [...]}, or {code: team_dict}),
    with fallback to mini_auction_details/*.json.
    """
    candidate_files, candidate_folders = _resolve_mini_candidates()

    for file_path in candidate_files:
        if os.path.isfile(file_path):
            raw_data = load_json(file_path)
            preset_teams = _extract_teams_from_json_payload(raw_data)
            if preset_teams:
                return preset_teams

    for folder_path in candidate_folders:
        if not os.path.isdir(folder_path):
            continue

        preset_teams = []
        try:
            filenames = sorted(
                [
                    f
                    for f in os.listdir(folder_path)
                    if f.lower().endswith(".json")
                    and os.path.isfile(os.path.join(folder_path, f))
                ],
                key=str.casefold,
            )
        except OSError as exc:
            print("MINI TEAMS FOLDER ERROR:", repr(exc))
            continue

        for filename in filenames:
            file_path = os.path.join(folder_path, filename)
            data = load_json(file_path)
            fallback_code = os.path.splitext(filename)[0].upper()
            normalized = _normalize_mini_team_entry(data, fallback_code=fallback_code)
            if normalized:
                preset_teams.append(normalized)

        if preset_teams:
            return preset_teams

    return []


def mini_team_selection_keyboard(chat_id):
    """
    Build 2-column buttons for all Mini Auction teams + [NEXT ->] button.
    Selected teams show '<CODE> ✅'; unselected teams show '<CODE>'.
    """
    set_chat_context(chat_id)
    auction = get_auction(chat_id)
    registered_teams = auction.get("teams", []) if isinstance(auction, dict) else []

    claimed_codes = set()
    for t in registered_teams:
        if isinstance(t, dict):
            code = str(t.get("team_code") or t.get("name") or "").strip().upper()
            if code:
                claimed_codes.add(code)

    preset_teams = load_mini_preset_teams()
    rows = []
    current_row = []

    for team in preset_teams:
        code = team["team_code"]
        is_claimed = code in claimed_codes
        label = f"{code} ✅" if is_claimed else code

        current_row.append(
            InlineKeyboardButton(
                text=label,
                callback_data=f"minipick:{code}",
            )
        )

        if len(current_row) == 2:
            rows.append(current_row)
            current_row = []

    if current_row:
        rows.append(current_row)

    rows.append([
        InlineKeyboardButton(
            text="NEXT →",
            callback_data="minipick_next",
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=rows)


def select_mini_team_for_user(chat_id, user_id, username_or_name, team_code):
    """
    Assign `team_code` (with its preset purse and squad) to `user_id` in the live auction.
    Returns:
      - {"team_code": ..., "purse": ..., "squad_count": ...} on success
      - "no_auction" | "auction_ended" | "not_mini" | "invalid_team"
      - "already_claimed" | "already_has_team"
    """
    set_chat_context(chat_id)
    auction = get_auction(chat_id)
    if not auction:
        return "no_auction"

    if auction.get("status") in ("ENDED", "CANCELLED"):
        return "auction_ended"

    if auction.get("auction_type") != "mini":
        return "not_mini"

    target_code = str(team_code or "").strip().upper()
    preset_map = {
        t["team_code"].upper(): t
        for t in load_mini_preset_teams()
    }
    preset = preset_map.get(target_code)
    if not preset:
        return "invalid_team"

    teams = auction.get("teams", [])
    if not isinstance(teams, list):
        teams = []

    for existing in teams:
        if not isinstance(existing, dict):
            continue
        existing_code = str(existing.get("team_code") or existing.get("name") or "").strip().upper()
        if existing_code == target_code:
            return "already_claimed"
        if existing.get("manager_id") is not None:
            try:
                if int(existing.get("manager_id")) == int(user_id):
                    return "already_has_team"
            except (TypeError, ValueError):
                pass

    new_team = {
        "team_code": preset["team_code"],
        "name": preset["name"],
        "full_name": preset["full_name"],
        "purse": float(preset["purse"]),
        "manager_username": username_or_name,
        "manager_id": int(user_id),
        "players": [dict(p) for p in preset.get("players", [])],
    }

    teams.append(new_team)
    auction["teams"] = teams

    if not save_auction(auction):
        return "save_error"

    return {
        "team_code": new_team["team_code"],
        "purse": new_team["purse"],
        "squad_count": len(new_team["players"]),
    }
