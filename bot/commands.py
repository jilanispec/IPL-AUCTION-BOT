# ===== IMPORTS =====

import os
import time
import asyncio
import math
import random
import string
import uuid
import json
from html import escape

from aiogram import Bot, Router, F
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    FSInputFile,
)

from aiogram.filters import Command, CommandObject

# Only this group and private chats can use /add_pl
ADD_PLAYER_ALLOWED_GROUP_ID = 1001234567890


# ===== TOURNAMENT SET LIMIT STATES =====

class TournamentSetLimitState(StatesGroup):
    waiting_custom_size = State()
    waiting_base_price = State()


# ========↑^^^^^^^^

from auction.timer import (
    start_player_timer,
    cancel_player_timer,
)

from utils.image_helper import (
    prepare_player_image,
    LOGO_IMAGE_URL,
    RESUMED_IMAGE_URL,
    PAUSED_IMAGE_URL,
    SETS_IMAGE_URL,
    SQUADS_IPL_IMAGE_URL,
    AUCTION_STATUS_IMAGE_URL,
    HELP_CENTER_IMAGE_URL,
    NORMAL_AUCTION_IMAGE_URL,
    SQUAD_IMAGE_URL,
    SOLD_IMAGE_URL,
    UNSOLD_IMAGE_URL,
)

from storage.json_manager import (
    load_json,
    save_json,
)

from config import (
    AUCTION_FILE,
    DATA_FOLDER,
    TOURNAMENTS_FILE,
    TOURSETS_FOLDER,
)

from bot.keyboards import (
    start_keyboard,
    auction_keyboard,
    sets_home_keyboard,
    check_dm_keyboard,
    group_start_keyboard,
)

from auction.manager import (
    create_auction,
    add_team,
    get_auction,
    save_auction,
    get_teams,
    remove_team,
    load_player_set,
    start_auction,
    manager_bid,
    set_chat_context,
    pause_auction,
    resume_auction,
    get_team_squad,
    set_squad_limits,
    apply_default_squad_limits,
    get_squad_limits,
    DEFAULT_MIN_SQUAD,
    DEFAULT_MAX_SQUAD,
    DEFAULT_OS_LIMIT,
    SQUAD_SETUP_TIMEOUT,
    PLAYER_SETS_FOLDER,
    restore_auction,
    search_results_keyboard,
    format_search_player_card,
    get_specific_player_card,
    normalize_search_mode,
    search_context_allowed,
    search_players_in_mode,
    
        
)

from utils.helpers import (
    is_admin,
    is_group,
)




#===== FILES =====

USERS_FILE = os.path.join(
    DATA_FOLDER,
    "users.json"
)

CHATS_FILE = os.path.join(
    DATA_FOLDER,
    "chats.json"
)


START_GIF_PATH = os.path.join(
    
    "assets",
    "start.mp4"
)


#===== ROUTER =====

router = Router()


#===== SAVE USER =====

def save_user(message: Message):

    users = load_json(
        USERS_FILE
    )

    if not isinstance(
        users,
        list
    ):
        users = []

    for user in users:

        if user.get(
            "user_id"
        ) == message.from_user.id:

            return

    users.append({

        "user_id":
            message.from_user.id,

        "username":
            message.from_user.username,

        "first_name":
            message.from_user.first_name
    })

    save_json(
        USERS_FILE,
        users
    )


#===== SAVE CHAT =====

def save_chat(message: Message):

    chats = load_json(
        CHATS_FILE
    )

    if not isinstance(
        chats,
        list
    ):
        chats = []

    for chat in chats:

        if chat.get(
            "chat_id"
        ) == message.chat.id:

            return

    chats.append({

        "chat_id":
            message.chat.id,

        "title":
            message.chat.title,

        "type":
            message.chat.type
    })

    save_json(
        CHATS_FILE,
        chats
    )


print("COMMANDS.PY LOADED")




# ==========================================
# AUTO GROUP MESSAGE
# ==========================================

AUTO_MESSAGE_GROUP_ID = -1004412945197

AUTO_MESSAGE_TEXT = "/bett"


async def auto_message_loop(bot):

    print("AUTO MESSAGE TASK STARTED")

    while True:

        try:

            await bot.send_message(
                chat_id=AUTO_MESSAGE_GROUP_ID,
                text=AUTO_MESSAGE_TEXT,
                parse_mode="HTML"
            )

            print("AUTO MESSAGE SENT")

        except Exception as e:

            print("AUTO MESSAGE ERROR:", repr(e))

        await asyncio.sleep(13 * 60)

        
from html import escape
from aiogram.filters import Command
from aiogram.types import Message

#===== ID FINDING ======

@router.message(Command("id"))
async def id_command(message: Message):
    if message.reply_to_message and message.reply_to_message.from_user:
        replied_user = message.reply_to_message.from_user
        first_name = escape(replied_user.first_name or "User")
        await message.reply(
            f"🆔 User {first_name}'s   ID:- <code>{replied_user.id}</code>"
        )
        return

    await message.reply(
        f"🆔 This Chat ID :- <code>{message.chat.id}</code>"
    )
    
    
#===== START =====

@router.message(
    Command("start")
)
async def start_command(
    message: Message
):

    save_chat(
        message
    )

    save_user(
        message
    )


    #===== GROUP START =====

    if is_group(
        message
    ):

        text = (
            "🏏 <b>IPL AUCTION</b>\n\n"

            "Start an Auction\n\n"

            "Choose an auction type below."
        )

        try:

            await message.answer_photo(

                
            photo = NORMAL_AUCTION_IMAGE_URL,

                caption=text,

                reply_markup=
                    group_start_keyboard
            )

        except Exception as e:

            print(
                "START GROUP IMAGE FAILED:",
                e
            )

            await message.reply(

                text=text,

                reply_markup=
                    group_start_keyboard
            )

        return



    
    

    #===== PRIVATE START =====




    first_name = escape(
        message.from_user.first_name or "Cricket Fan"
)

    text = (
        "🏏 <b>IPL AUCTION BOT 🏆</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"

        f"<i>Hey, {first_name} 🫂</i>\n\n"

        "💖 <b>Welcome to the Auction Arena!</b>\n"
        "👑\n\n"

        "<blockquote>"
        "<b><i>“EVERY BID TELLS A STORY. EVERY "
        "PLAYER MAKES A DIFFERENCE. EVERY "
        "DECISION BRINGS YOU CLOSER TO "
        "GLORY.”</i></b>"
        "</blockquote>\n\n"
  
        "<i>🔥 Your squad. Your strategy. Your "
        "legacy.</i>\n\n"

        "<i>💰 Build your dream team, make "
        "smart bids, and experience the thrill "
        "of a real IPL-style mega auction — "
        "right inside Telegram!</i>\n\n"

        "<blockquote>"
        "🎮 <b>Modes:</b>\n"
        "⚡ <b>MEGA AUCTION</b>\n"
        "🦁 <b>LEGENDS AUCTION</b>"
        "</blockquote>\n\n"

        "<blockquote>"
        "<b>Features:</b>\n"
        "🔴 Live Auction\n"
        "❄️ Add Custom Name\n"
        "🔨 Real-time Bidding\n"
        "🌀 Squads on time\n"
        "♻️ Restore auctions\n"
        "👾 Desired Team"
        "</blockquote>\n\n"

        "━━━━━━━━━━━━━━━━━━━━\n\n"

        "🎯 <b>YOUR NEXT MOVE STARTS "
        "HERE 👇</b>"
    )

    #===== SEND START ANIMATION =====

    try:
        if (
            START_GIF_PATH
            and os.path.isfile(START_GIF_PATH)
        ):
            animation = FSInputFile(START_GIF_PATH)

            await message.answer_animation(
                animation=animation,
                caption=text,
                reply_markup=start_keyboard,
                parse_mode="HTML",
            )

        else:
            raise FileNotFoundError(
                f"Start animation not found: {START_GIF_PATH}"
            )

    except Exception as e:
        print("START ANIMATION FAILED:", repr(e))

        #===== FALLBACK: TEXT ONLY =====

        await message.answer(
            text,
            reply_markup=start_keyboard,
            parse_mode="HTML",
        )

         


#===== CREATE AUCTION =====

@router.message(
    Command("create_auction")
)
async def create_auction_command(
    message: Message
):

    save_chat(
        message
    )

    set_chat_context(
        message.chat.id
    )


    #===== GROUP ONLY =====

    if not is_group(
        message
    ):

        await message.reply(
            "❌ This command can only be used in Telegram groups."
        )

        return


    #===== ADMIN ONLY =====

    if not is_admin(
        message.from_user.id
    ):

        await message.reply(
            "❌ You are not authorized to use this command."
        )

        return


    #===== CREATE =====

    auction = create_auction(

        chat_id=
            message.chat.id,

        host_id=
            message.from_user.id,

        host_username=
            message.from_user.username
            or message.from_user.first_name
    )


    #===== ALREADY EXISTS =====

    if auction == "already_exists":

        await message.reply(
            "❌ An auction is already active in this group."
        )

        return


    #===== START SQUAD SETUP TIMER =====

    # Give the host a short window to configure
    # minimum/maximum squad size and overseas limit.
    start_squad_setup_timer(
        message.bot,
        message.chat.id
    )

    #===== SUCCESS =====

    await message.reply(

        "🏏 <b>Auction Created Successfully!</b>\n\n"

        f"🆔 Auction ID : "
        f"<code>{auction['auction_id']}</code>\n"

        f"👑 Host : "
        f"@{message.from_user.username or message.from_user.first_name}\n\n"

        "📣 Type : Mega Auction\n"

        "📌 Status : Waiting\n"

        "👤 Current Player : None\n"

        "💰 Current Bid : ₹0.00 Cr"
    )


#===== ADD TEAM =====

@router.message(Command("add_team"))
async def add_team_command(message: Message):
    save_chat(message)
    set_chat_context(message.chat.id)

    #===== GROUP ONLY =====
    if not is_group(message):
        await message.reply("❌ This command can only be used in Telegram groups.")
        return

    #===== HOST CHECK =====
    auction = get_auction(message.chat.id)
    if not auction:
        await message.reply("❌ No active auction found.")
        return

    if message.from_user.id != auction.get("host_id"):
        await message.reply("❌ Only the current auction host can add teams.")
        return
        
        

        if auction.get("auction_type") == "mini":
            await message.reply(
                "❌ Manual <code>/add_team</code> is disabled in <b>Mini Auction 27</b>.\n"
                "Members must select their team using the 10 team buttons."
            )
            return

    #===== COMMAND ARGUMENTS =====
    args = message.text.split()

    if len(args) < 3:
        await message.reply(
            "❌ <b>Invalid command.</b>\n\n"
            "🆔 User ID Mode:\n"
            "<code>/add_team TEAM PURSE USER_ID</code>\n\n"
            "↩️ Reply Mode:\n"
            "Reply to the manager's message with:\n"
            "<code>/add_team TEAM PURSE</code>"
        )
        return

    #===== TEAM NAME =====
    team_name = args[1].strip()
    if not team_name:
        await message.reply("❌ Team name cannot be empty.")
        return

    #===== PURSE =====
    try:
        purse = float(args[2].strip())
    except ValueError:
        await message.reply("❌ Purse must be a valid number.")
        return

    if purse <= 0:
        await message.reply("❌ Purse must be greater than 0.")
        return

    #===== MANAGER DETAILS =====
    manager_id = None
    manager_name = None

    #===== REPLY MODE =====
    if message.reply_to_message:
        replied_user = message.reply_to_message.from_user

        if not replied_user:
            await message.reply("❌ Could not identify the manager from the replied message.")
            return

        if replied_user.is_bot:
            await message.reply("❌ Bots cannot be assigned as team managers.")
            return

        manager_id = replied_user.id
        manager_name = replied_user.full_name or replied_user.first_name or "Unknown User"

    #===== USER ID MODE =====
    elif len(args) == 4 and args[3].isdigit():
        manager_id = int(args[3])

        try:
            verified_user = await message.bot.get_chat(manager_id)
        except Exception:
            await message.reply(
                "❌ <b>Could not verify this Telegram user ID.</b>\n\n"
                "Ask the manager to send a message in this group, "
                "then use Reply Mode."
            )
            return

        if getattr(verified_user, "is_bot", False):
            await message.reply("❌ Bots cannot be assigned as team managers.")
            return

        manager_name = (
            getattr(verified_user, "full_name", None)
            or getattr(verified_user, "first_name", None)
            or "Unknown User"
        )

        # Use the verified Telegram ID.
        manager_id = verified_user.id

    else:
        await message.reply(
            "❌ <b>Invalid manager details.</b>\n\n"
            "Use User ID Mode:\n"
            "<code>/add_team TEAM PURSE USER_ID</code>\n\n"
            "Or reply to the manager's message:\n"
            "<code>/add_team TEAM PURSE</code>"
        )
        return

    #===== CHECK EXISTING TEAMS =====
    teams = get_teams()

    for team in teams:
        if team.get("name", "").strip().lower() == team_name.lower():
            await message.reply("❌ A team with this name already exists.")
            return

        existing_manager_id = team.get("manager_id")
        if existing_manager_id is not None:
            try:
                if int(existing_manager_id) == int(manager_id):
                    await message.reply("❌ This manager is already assigned to a team.")
                    return
            except (ValueError, TypeError):
                pass

    #===== ADD TEAM =====
    result = add_team(
        team_name,
        purse,
        manager_username=None,
        manager_id=manager_id
    )

    if not result:
        await message.reply(
            "❌ Team already exists or auction cannot accept teams."
        )
        return

    #===== SUCCESS =====
    await message.reply(
        "✅ <b>Team Added Successfully!</b>\n\n"
        f"🏏 Team : <b>{team_name}</b>\n"
        f"💰 Purse : ₹{purse:.2f} Cr\n"
        f"👤 Manager : <b>{manager_name}</b>\n"
        f"🆔 ID : <code>{manager_id}</code>\n"
        "👥 Players : 0"
    )
    



#===== LIST TEAMS =====
@router.message(Command("list_teams"))
async def list_teams_command(message: Message):
    save_chat(message)
    set_chat_context(message.chat.id)

    if not is_group(message):
        await message.reply("❌ This command can only be used in Telegram groups.")
        return

    teams = get_teams()
    if not teams:
        await message.reply("📭 No teams have been added yet.")
        return

    text = "🏏 <b>IPL Teams</b>\n━━━━━━━━━━━━━━━━━━\n\n"

    for index, team in enumerate(teams, start=1):
        manager_id = team.get("manager_id")
        manager_display = team.get("manager_username", "Not Assigned")

        if manager_id:
            try:
                manager = await message.bot.get_chat(int(manager_id))
                first_name = manager.first_name or "Unknown"
                username = f" (@{manager.username})" if manager.username else ""
                manager_display = f"{first_name}{username}"
            except Exception as e:
                print("MANAGER PROFILE FETCH ERROR:", repr(e))

        players = team.get("players", [])

        text += (
            f"{index}. <b>{team.get('name', 'Unknown')}</b>\n"
            f"💰 Purse : ₹{float(team.get('purse', 0)):.2f} Cr\n"
            f"👤 Manager : {manager_display}\n"
            f"👥 Players : {len(players)}\n\n"
        )

    await message.reply(text)


#===== REMOVE TEAM =====

@router.message(
    Command("remove_team")
)
async def remove_team_command(
    message: Message
):

    save_chat(
        message
    )

    set_chat_context(
        message.chat.id
    )


    #===== GROUP ONLY =====

    if not is_group(
        message
    ):

        await message.reply(
            "❌ This command can only be used in Telegram groups."
        )

        return


    #===== CURRENT HOST ONLY =====

    auction = get_auction(
        message.chat.id
    )

    if not auction:
        await message.reply(
            "❌ No active auction found."
        )
        return

    if message.from_user.id != auction.get("host_id"):
        await message.reply(
            "❌ Only the current auction host can remove teams."
        )
        return


    #===== ARGUMENTS =====

    args = message.text.split()


    if len(args) != 2:

        await message.reply(

            "❌ Invalid Usage\n\n"

            "<code>/remove_team TEAM_NAME</code>\n\n"

            "Example:\n"

            "<code>/remove_team CSK</code>"
        )

        return


    team_name = args[1]


    #===== REMOVE =====

    result = remove_team(
        team_name
    )


    if result:

        await message.reply(

            f"✅ Team <b>{team_name}</b> "
            "removed successfully."
        )

    else:

        await message.reply(

            f"❌ Team <b>{team_name}</b> "
            "not found."
        )





#===== LOAD PLAYER SET COMMAND =====

@router.message(Command("load_set"))
async def load_set_command(message: Message):

    save_chat(message)
    set_chat_context(message.chat.id)

    #===== GROUP ONLY =====

    if not is_group(message):
        await message.reply(
            "❌ This command can only be used in Telegram groups."
        )
        return

    #===== GET GROUP AUCTION =====

    auction = get_auction(message.chat.id)

    if not auction:
        await message.reply(
            "❌ No auction room exists.\n\n"
            "Use <code>/start</code> → "
            "<b>MEGA AUCTION</b> → "
            "<b>Claim Host</b> first."
        )
        return

    #===== HOST OR BOT OWNER =====

    if (
        message.from_user.id != auction.get("host_id")
        and not is_admin(message.from_user.id)
    ):
        await message.reply(
            "❌ Only the auction host or bot owner "
            "can load a player set."
        )
        return

    #===== CHECK RUNNING =====

    if auction.get("status") == "RUNNING":
        await message.reply(
            "❌ A player is currently being auctioned.\n\n"
            "Wait until this player is SOLD/UNSOLD "
            "before loading another set."
        )
        return

    #===== CHECK ENDED =====

    if auction.get("status") in ["ENDED", "CANCELLED"]:
        await message.reply(
            "❌ This auction has already ended."
        )
        return

    #===== AUCTION TYPE =====

    auction_type = str(auction.get("auction_type", "mega")).strip().lower()

    #===== PLAYER SET FOLDER =====

    if auction_type == "legends":
        player_sets_folder = os.path.join(
            DATA_FOLDER,
            "legends_auction_sets",
            "players_sets"
        )
        mode_name = "👑 LEGENDS AUCTION"
    elif auction_type == "mini":
        player_sets_folder = os.path.join(
            DATA_FOLDER,
            "mini_auction_sets",
            "players_sets"
        )
        mode_name = "⚡ MINI AUCTION 27"
    else:
        player_sets_folder = os.path.join(
            DATA_FOLDER,
            "mega_auction_sets",
            "players_sets"
        )
        mode_name = "🔨 MEGA AUCTION"

    #===== ARGUMENTS =====

    args = (message.text or "").split()

    #===== SHOW SET STATUS =====

    if len(args) == 1:

        try:
            files = sorted(
                [
                    filename
                    for filename in os.listdir(player_sets_folder)
                    if filename.lower().endswith(".json")
                ],
                key=str.lower
            )
        except Exception as e:
            print("PLAYER SET LIST ERROR:", e)
            await message.reply(
                "❌ Could not read player sets."
            )
            return

        if not files:
            await message.reply(
                "❌ No player sets found."
            )
            return

        # Read loaded set history
        loaded_sets = auction.get("loaded_sets", [])

        if not isinstance(loaded_sets, list):
            loaded_sets = []

        # Normalize names, including accidental .json suffixes
        loaded_sets = {
            str(name).strip().lower().removesuffix(".json")
            for name in loaded_sets
        }

        # Show every set with its status
        sets_text = "\n".join(
            (
                f"✅ <code>{filename[:-5]}</code>"
                if filename[:-5].lower() in loaded_sets
                else f"❌ <code>{filename[:-5]}</code>"
            )
            for filename in files
        )

        await message.reply(
            f"📦 <b>{mode_name}</b>\n\n"
            f"{sets_text}\n\n"
            "✅ Loaded\n"
            "❌ Not loaded\n\n"
            "Use:\n"
            "<code>/load_set SET_NAME</code>"
        )
        return

    #===== VALIDATE ARGUMENTS =====

    if len(args) != 2:
        await message.reply(
            "❌ Invalid Usage\n\n"
            "Use:\n"
            "<code>/load_set SET_NAME</code>"
        )
        return

    #===== SET NAME =====

    set_name = args[1].strip().lower()

    if set_name.endswith(".json"):
        set_name = set_name[:-5]

    #===== LOAD SET =====

    result = load_player_set(
        set_name,
        message.chat.id
    )

    #===== RESULT HANDLING =====

    if result == "auction_running":
        await message.reply(
            "❌ A player is currently being auctioned.\n\n"
            "Wait until this player is SOLD/UNSOLD "
            "before loading another set."
        )
        return

    if result == "no_auction":
        await message.reply("❌ No auction room exists.")
        return

    if result == "auction_ended":
        await message.reply("❌ This auction has already ended.")
        return

    if result == "set_already_loaded":
        await message.reply(
            f"❌ Player set <b>{set_name}</b> is already loaded.\n\n"
            "Use /load_set to view all set statuses."
        )
        return

    if result is False:
        await message.reply(
            f"❌ Player set <b>{set_name}</b> not found."
        )
        return

    #===== SUCCESS =====

    await message.reply(
        "✅ <b>Player Set Loaded</b>\n\n"
        f"📦 Set: <b>{set_name.replace('_', ' ').title()}</b>\n"
        f"👥 Players: <b>{result}</b>\n\n"
        "🎲 Player order has been randomized.\n\n"
        "Use 1/start_auction to begin."
    )



#===== LOAD SET BUTTON =====

@router.callback_query(
    F.data.startswith("loadset:")
)
async def load_set_button(
    callback: CallbackQuery
):

    set_name = callback.data.split(
        ":",
        1
    )[1]

    chat_id = callback.message.chat.id

    auction = get_auction(
        chat_id
    )

    if not auction:

        await callback.answer(
            "❌ No auction room exists.",
            show_alert=True
        )

        return

    if (
        callback.from_user.id
        != auction.get("host_id")
        and not is_admin(
            callback.from_user.id
        )
    ):

        await callback.answer(
            "❌ Only the auction host or bot owner can load a set.",
            show_alert=True
        )

        return

    result = load_player_set(
        set_name,
        chat_id
    )

    if result is False:

        await callback.answer(
            "❌ Player set not found.",
            show_alert=True
        )

        return

    if result == "set_already_loaded":

        await callback.answer(
            "❌ This set is already loaded.",
            show_alert=True
        )

        return

    if result == "auction_running":

        await callback.answer(
            "❌ Auction is currently running.",
            show_alert=True
        )

        return

    if result == "auction_ended":

        await callback.answer(
            "❌ This auction has ended.",
            show_alert=True
        )

        return

    await callback.answer(
        "✅ Player set loaded."
    )

    await callback.message.edit_text(

        "✅ <b>Player Set Loaded</b>\n\n"

        f"📦 Set : "
        f"<b>{set_name.replace('_', ' ').title()}</b>\n"

        f"👥 Players : <b>{result}</b>\n\n"

        "🎲 Player order has been randomized.\n\n"

        "Use <code>/start_auction</code> "
        "to begin."
    )
    
    
    
    
#===== SEND AUCTION PLAYER =====

async def send_auction_player(
    bot,
    chat_id,
    player,
    auction
):

    name = player.get(
        "name",
        "Unknown"
    )

    player_id = player.get(
        "id",
        "-"
    )

    country = player.get(
        "country",
        "Unknown"
    )

    overseas = player.get(
        "overseas",
        False
    )

    base_price = player.get(
        "base_price",
        0
    )

    #===== COUNTRY =====

    if overseas:

        overseas_text = "🌍 Overseas"

    else:

        overseas_text = "🇮🇳 Indian"

    #===== PLAYER IMAGE =====

    image_path = prepare_player_image(
        image_url=None,
        image_name=player.get("image"),
        player_name=name,
        country=country,
        base_price=base_price
    )

    #===== VERIFY IMAGE =====

    if image_path:

        if not os.path.isfile(
            image_path
        ):

            print(
                "PLAYER IMAGE NOT FOUND:",
                image_path
            )

            image_path = None

    #===== AUCTION MODE =====

    auction_type = str(
        auction.get(
            "auction_type",
            "mega"
        )
    ).strip().lower()

    if auction_type == "legends":

        auction_title = "👑 IPL LEGENDS AUCTION"

    elif auction_type == "mini":

        auction_title = "⚡ IPL MINI AUCTION 27"

    else:

        auction_title = "🏏 IPL MEGA AUCTION"

    #===== CAPTION =====

    caption = (

        f"{auction_title}\n"

        "━━━━━━━━━━━━━━━━━━━━\n\n"

        f"👤 <b>{name}</b>\n\n"

        f"🆔 ID : <code>{player_id}</code>\n"

        f"🌎 Nationality : "
        f"<b>{country}</b>\n"

        f"{overseas_text}\n\n"

        f"💰 <b>Base Price : "
        f"₹{float(base_price):.2f} Cr</b>\n\n"

        "━━━━━━━━━━━━━━━━━━━━\n\n"

        f"💰 Current Bid : "
        f"<b>₹"
        f"{float(auction.get('current_bid', 0)):.2f}"
        f" Cr</b>\n"

        "👥 Leading Team : "
        "<b>No Bids Yet</b>\n"

        f"⏳ Time Left : "
        f"<b>{auction.get('timer', 20)} sec</b>\n\n"

        "📢 <b>Managers can now bid.</b>"
    )

    #===== SEND PLAYER =====

    if image_path:

        photo = FSInputFile(
            image_path
        )

        sent_message = await bot.send_photo(
            chat_id=chat_id,
            photo=photo,
            caption=caption
        )

    else:

        sent_message = await bot.send_message(
            chat_id=chat_id,
            text=caption
        )

    #===== SAVE MESSAGE =====

    auction["auction_message_id"] = (
        sent_message.message_id
    )

    auction["auction_chat_id"] = (
        chat_id
    )

    save_auction(
        auction
    )

    return sent_message


#===== START AUCTION =====

@router.message(
    Command("start_auction")
)
async def start_auction_command(
    message: Message
):

    save_chat(
        message
    )

    set_chat_context(
        message.chat.id
    )


    #===== GROUP ONLY =====

    if not is_group(
        message
    ):

        await message.reply(
            "❌ This command can only be used in Telegram groups."
        )

        return


    #===== GET GROUP AUCTION =====

    auction = get_auction(
        message.chat.id
    )


    if not auction:

        await message.reply(

            "❌ No auction room exists.\n\n"

            "Claim a host and create an auction first."
        )

        return


    #===== HOST ONLY =====

    if message.from_user.id != auction.get(
        "host_id"
    ):

        await message.reply(
            "❌ Only the auction host can start the auction."
        )

        return


    #===== CHECK STATUS =====

    if auction.get(
        "status"
    ) == "RUNNING":

        await message.reply(
            "❌ Auction is already running."
        )

        return


    if auction.get(
        "status"
    ) in [
        "ENDED",
        "CANCELLED"
    ]:

        await message.reply(
            "❌ This auction has already ended."
        )

        return


    #===== CHECK PLAYERS =====

    if not auction.get(
        "players"
    ):

        await message.reply(

            "❌ No player set loaded.\n\n"

            "Use <code>/load_set SET_NAME</code> first."
        )

        return


    #===== START PLAYER =====

    player = start_auction(
        message.chat.id
    )


    if player == "no_auction":

        await message.reply(
            "❌ No auction room exists."
        )

        return


    if player == "already_running":

        await message.reply(
            "❌ Auction is already running."
        )

        return


    if player == "no_players":

        await message.reply(
            "❌ No players available."
        )

        return


    #===== RELOAD AUCTION =====

    auction = get_auction(
        message.chat.id
    )


    if not auction:

        await message.reply(
            "❌ Auction data could not be loaded."
        )

        return


    #===== SEND PLAYER =====

    await send_auction_player(

        message.bot,

        message.chat.id,

        player,

        auction
    )


    #===== START TIMER =====

    start_player_timer(

        message.bot,

        message.chat.id
    )


#===== UPDATE AUCTION MESSAGE =====

async def update_auction_message(
    bot,
    auction
):

    message_id = auction.get(
        "auction_message_id"
    )

    chat_id = auction.get(
        "auction_chat_id"
    )

    player = auction.get(
        "current_player"
    )


    if (
        not message_id
        or not chat_id
        or not player
    ):

        return


    name = player.get(
        "name",
        "Unknown"
    )

    player_id = player.get(
        "id",
        "-"
    )

    country = player.get(
        "country",
        "Unknown"
    )

    overseas = player.get(
        "overseas",
        False
    )

    base_price = player.get(
        "base_price",
        0
    )


    #===== COUNTRY =====

    if overseas:

        overseas_text = "🌍 Overseas"

    else:

        overseas_text = "🇮🇳 Indian"


    #===== LEADING TEAM =====

    leading_team = auction.get(
        "leading_team"
    )


    if not leading_team:

        leading_team = "No Bids Yet"


    #===== AUCTION MODE =====

    auction_type = str(
        auction.get(
            "auction_type",
            "mega"
        )
    ).strip().lower()

    if auction_type == "legends":

        auction_title = "👑 <b>IPL LEGENDS AUCTION</b>"

    elif auction_type == "mini":

        auction_title = "⚡ <b>IPL MINI AUCTION 27</b>"

    else:

        auction_title = "🏏 <b>IPL MEGA AUCTION</b>"


    #===== CAPTION =====

    caption = (

        f"{auction_title}\n"

        "━━━━━━━━━━━━━━━━━━━━\n\n"

        f"👤 <b>{name}</b>\n\n"

        f"🆔 ID : <code>{player_id}</code>\n"

        f"🌎 Nationality : "
        f"<b>{country}</b>\n"

        f"{overseas_text}\n\n"

        f"💰 <b>Base Price : "
        f"₹{float(base_price):.2f} Cr</b>\n\n"

        "━━━━━━━━━━━━━━━━━━━━\n\n"

        f"💰 Current Bid : "
        f"<b>₹"
        f"{float(auction.get('current_bid', 0)):.2f}"
        f" Cr</b>\n"

        f"👥 Leading Team : "
        f"<b>{leading_team}</b>\n"

        f"⏳ Time Left : "
        f"<b>{auction.get('timer', 0)} sec</b>\n\n"

        "📢 <b>Managers can now bid.</b>"
    )


    #===== EDIT MESSAGE =====

    try:

        await bot.edit_message_caption(

            chat_id=chat_id,

            message_id=message_id,

            caption=caption
        )

    except Exception as e:

        error_text = str(
            e
        )

        if "message is not modified" not in (
            error_text.lower()
        ):

            print(
                "AUCTION MESSAGE UPDATE ERROR:",
                e
            )


#===== BID =====

@router.message(
    Command("bid")
)
async def bid_command(
    message: Message
):

    save_chat(
        message
    )

    set_chat_context(
        message.chat.id
    )


    #===== GROUP ONLY =====

    if not is_group(
        message
    ):

        await message.reply(
            "❌ Bidding is only available in groups."
        )

        return

    #==================================================
    #===== NORMAL AUCTION =============================
    #==================================================


    #===== GET GROUP AUCTION =====

    auction = get_auction(
        message.chat.id
    )


    if not auction:

        await message.reply(
            "❌ No active auction."
        )

        return


    #===== CHECK RUNNING =====

    if auction.get(
        "status"
    ) != "RUNNING":

        await message.reply(
            "❌ Auction is not currently running."
        )

        return


    #===== CHECK TIMER =====

    if auction.get(
        "timer",
        0
    ) <= 0:

        await message.reply(
            "❌ Bidding time is over."
        )

        return
    #===== NOT MANAGER =====

    if result == "not_manager":

        await message.reply(
            "❌ Only registered team managers can bid."
        )

        return
        


    #===== COMMAND ARGUMENTS =====

    args = message.text.split()


    if len(args) != 2:

        await message.reply(

            "❌ Invalid bid.\n\n"

            "Use:\n"

            "<code>/bid 2.50</code>"
        )

        return


    #===== BID AMOUNT =====

    try:

        bid_amount = float(
            args[1]
        )

    except ValueError:

        await message.reply(
            "❌ Bid amount must be a number."
        )

        return


    #===== MANAGER BID =====

    result = manager_bid(

        message.chat.id,

        message.from_user.id,

        bid_amount
    )


    #===== NO AUCTION =====

    if result == "no_auction":

        await message.reply(
            "❌ No active auction."
        )

        return


    #===== NOT RUNNING =====

    if result == "not_running":

        await message.reply(
            "❌ Auction is not currently running."
        )

        return


    #===== TIME OVER =====

    if result == "time_over":

        await message.reply(
            "❌ Bidding time is over."
        )

        return


    

    #===== INVALID BID =====

    if result == "invalid_bid":

        await message.reply(
            "❌ Invalid bid amount."
        )

        return


    #===== ALREADY LEADING =====

    if result == "already_leading":

        await message.reply(
            "❌ Your team is already the highest bidder."
        )

        return


    #===== BID TOO LOW =====

    if result == "bid_too_low":

        current_auction = get_auction(
            message.chat.id
        )

        current_bid = float(
            current_auction.get(
                "current_bid",
                0
            )
        )

        await message.reply(

            f"❌ Bid must be higher than "
            f"₹{current_bid:.2f} Cr."
        )

        return


    #===== INSUFFICIENT PURSE =====

    if result == "insufficient_purse":

        await message.reply(
            "❌ Your team does not have enough purse."
        )

        return


    #===== SUCCESS =====

    await message.reply(

        "🔨 <b>BID ACCEPTED!</b>\n\n"

        f"🏏 Team : "
        f"<b>{result['team']}</b>\n"

        f"💰 Bid : "
        f"<b>₹{result['bid']:.2f} Cr</b>\n"

        "⏳ Timer reset to <b>20 sec</b>."
    )


    #===== GET UPDATED AUCTION =====

    auction = get_auction(
        message.chat.id
    )


    #===== UPDATE AUCTION MESSAGE =====

    await update_auction_message(

        message.bot,

        auction
    )








#===== PAUSE AUCTION COMMAND =====

@router.message(
    Command("pause_auction")
)
async def pause_auction_command(
    message: Message
):

    #===== CURRENT HOST CHECK =====

    auction = get_auction(
        message.chat.id
    )

    if not auction:
        await message.reply(
            "❌ No auction found."
        )
        return

    if message.from_user.id != auction.get("host_id"):
        await message.reply(
            "❌ Only the current auction host can pause the auction."
        )
        return

    #===== PAUSE AUCTION =====

    result = pause_auction(
        message.chat.id
    )

    if not result:
        return

    if isinstance(result, dict):

        current_player = result.get(
            "current_player"
        )

        if current_player:

            text = (
                "⏸️ <b>Auction Paused</b>\n\n"
                f"👤 Player: <b>{current_player.get('name', 'Unknown')}</b>\n"
                f"💰 Current Bid: <b>{result.get('current_bid', 0)} Cr</b>\n\n"
                "⏱️ Timer has been paused.\n"
                "▶️ Use /resume_auction to continue."
            )

        else:

            text = (
                "⏸️ <b>Auction Paused</b>\n\n"
                "⏱️ Timer has been paused.\n"
                "▶️ Use /resume_auction to continue."
            )

        try:

            await message.answer_photo(
                photo=PAUSED_IMAGE_URL,
                caption=text
            )

        except Exception as e:

            print(
                "PAUSE IMAGE FAILED:",
                repr(e)
            )

            await message.reply(
                text
            )

    else:

        messages = {
            "no_auction":
                "❌ No auction found.",
            "not_running":
                "❌ Auction is not running.",
            "no_player":
                "❌ No current player.",
        }

        await message.reply(
            messages.get(
                result,
                "❌ Unable to pause the auction."
            )
        )


#===== RESUME AUCTION COMMAND =====

@router.message(
    Command("resume_auction")
)
async def resume_auction_command(
    message: Message
):

    #===== CURRENT HOST CHECK =====

    auction = get_auction(
        message.chat.id
    )

    if not auction:
        await message.reply(
            "❌ No auction found."
        )
        return

    if message.from_user.id != auction.get("host_id"):
        await message.reply(
            "❌ Only the current auction host can resume the auction."
        )
        return

    #===== RESUME AUCTION =====

    result = resume_auction(
        message.chat.id
    )

    if not result:
        return

    if isinstance(result, dict):

        from auction.timer import start_player_timer

        start_player_timer(
            message.bot,
            message.chat.id
        )

        current_player = result.get(
            "current_player"
        )

        if current_player:

            text = (
                "▶️ <b>Auction Resumed</b>\n\n"
                f"👤 Player: <b>{current_player.get('name', 'Unknown')}</b>\n"
                f"💰 Current Bid: <b>{result.get('current_bid', 0)} Cr</b>\n\n"
                "⏱️ Timer has resumed."
            )

        else:

            text = (
                "▶️ <b>Auction Resumed</b>\n\n"
                "⏱️ Timer has resumed."
            )

        try:

            await message.answer_photo(
                photo=RESUMED_IMAGE_URL,
                caption=text
            )

        except Exception as e:

            print(
                "RESUME IMAGE FAILED:",
                repr(e)
            )

            await message.reply(
                text
            )

    else:

        messages = {
            "no_auction":
                "❌ No auction found.",
            "not_paused":
                "❌ Auction is not paused.",
            "no_player":
                "❌ No current player.",
            "time_over":
                "❌ Timer has already ended.",
        }

        await message.reply(
            messages.get(
                result,
                "❌ Unable to resume the auction."
            )
        )


#===== END AUCTION =====

@router.message(
    Command("end_auction")
)
async def end_auction_command(
    message: Message
):

    save_chat(
        message
    )

    set_chat_context(
        message.chat.id
    )


    #===== GROUP ONLY =====

    if not is_group(
        message
    ):

        await message.reply(
            "❌ This command can only be used in Telegram groups."
        )

        return


    #===== GET GROUP AUCTION =====

    auction = get_auction(
        message.chat.id
    )


    if not auction:

        await message.reply(
            "❌ No active auction found."
        )

        return


    #===== CHECK STATUS =====

    if auction.get(
        "status"
    ) in [
        "ENDED",
        "CANCELLED"
    ]:

        await message.reply(
            "❌ This auction has already ended."
        )

        return


    #===== HOST / BOT OWNER CHECK =====

    if (
        message.from_user.id
        != auction.get("host_id")
        and not is_admin(
            message.from_user.id
        )
    ):

        await message.reply(
            "❌ Only the auction host or bot owner can end the auction."
        )

        return


    #===== END CONFIRMATION =====

    keyboard = InlineKeyboardMarkup(

        inline_keyboard=[

            [

                InlineKeyboardButton(

                    text="✅ Yes, End Auction",

                    callback_data=
                        "confirm_end_auction"
                )
            ],

            [

                InlineKeyboardButton(

                    text="❌ Cancel",

                    callback_data=
                        "cancel_end_auction"
                )
            ]
        ]
    )


    await message.reply(

        "⚠️ <b>End Auction?</b>\n\n"

        f"🆔 Auction ID: "
        f"<code>{auction['auction_id']}</code>\n\n"

        "This will close the current auction room.\n"

        "You can create a new auction after it ends.",

        reply_markup=keyboard
    )



#===== HOST CHANGE REQUESTS =====

host_change_requests = {}


#===== CHANGE HOST =====

@router.message(
    Command("changehost")
)
async def changehost_command(
    message: Message
):

    save_chat(
        message
    )

    set_chat_context(
        message.chat.id
    )

    #===== GROUP ONLY =====

    if not is_group(
        message
    ):

        await message.reply(
            "❌ This command can only be used in Telegram groups."
        )

        return

    #===== GET AUCTION =====

    auction = get_auction(
        message.chat.id
    )

    if not auction:

        await message.reply(
            "❌ No active auction found."
        )

        return

    if auction.get(
        "status"
    ) in [
        "ENDED",
        "CANCELLED"
    ]:

        await message.reply(
            "❌ This auction has already ended."
        )

        return

    #===== FIND TARGET USER =====

    target_user = None

    #===== REPLY METHOD =====

    if message.reply_to_message:
        target_user = message.reply_to_message.from_user

    #===== USERNAME METHOD =====

    else:
        args = message.text.split(maxsplit=1)

        if len(args) < 2:
            await message.reply(
                "❌ Please mention a user or reply to their message.\n\n"
                "Use:\n"
                "<code>/changehost @username</code>\n\n"
                "Or reply to a user's message with:\n"
                "<code>/changehost</code>"
            )
            return

        username = args[1].strip()

        if not username.startswith("@"):
            username = "@" + username

        try:
            members = await message.chat.get_administrators()

            for member in members:
                user = member.user

                if (
                    user.username
                    and "@" + user.username.lower()
                    == username.lower()
                ):
                    target_user = user
                    break

        except Exception as e:
            print("CHANGEHOST USER LOOKUP ERROR:", e)

    #===== VALIDATE TARGET USER =====

    if target_user is None:
        await message.reply(
            "❌ Could not find that user.\n\n"
            "Reply to their message and use "
            "<code>/changehost</code> instead."
        )
        return

    #===== BOTS NOT ALLOWED =====

    if target_user.is_bot:
        await message.reply(
            "❌ Bots cannot be assigned as auction host."
        )
        return

    #===== CHECK TARGET IS DIFFERENT =====

    if target_user.id == auction.get(
        "host_id"
    ):

        await message.reply(
            "❌ That user is already the auction host."
        )

        return

    #===== GET AUCTION MEMBERS / MANAGERS =====

    teams = auction.get(
        "teams",
        []
    )

    if not isinstance(
        teams,
        list
    ):

        teams = []

    member_ids = set()

    for team in teams:

        if not isinstance(
            team,
            dict
        ):

            continue

        manager_id = team.get(
            "manager_id"
        )

        if manager_id is not None:

            member_ids.add(
                int(manager_id)
            )

    #===== REQUESTER =====

    member_ids.add(
        int(message.from_user.id)
    )

    total_members = len(
        member_ids
    )

    if total_members <= 0:

        await message.reply(
            "❌ No auction members found."
        )

        return

    #===== REQUIRED VOTES =====

    required_votes = math.ceil(
        total_members / 2
    )

    request_key = str(
        message.chat.id
    )

    #===== PREVENT DUPLICATE REQUEST =====

    existing = host_change_requests.get(
        request_key
    )

    if existing:

        await message.reply(
            "❌ A host change vote is already active."
        )

        return

    #===== CREATE REQUEST =====

    host_change_requests[request_key] = {

        "chat_id": message.chat.id,

        "target_id": target_user.id,

        "target_username": (
            target_user.username
            or target_user.full_name
        ),

        "requested_by": (
            message.from_user.id
        ),

        "member_ids": list(
            member_ids
        ),

        "votes": [],

        "required_votes": required_votes
    }

    #===== VOTE BUTTON =====

    keyboard = InlineKeyboardMarkup(

        inline_keyboard=[

            [

                InlineKeyboardButton(

                    text=(
                        f"✅ Approve 0/"
                        f"{required_votes}"
                    ),

                    callback_data=(
                        "hostvote:"
                        + request_key
                    )
                )
            ]
        ]
    )

    await message.reply(

        "👑 <b>HOST CHANGE REQUEST</b>\n\n"

        f"👤 New Host : "
        f"<b>{target_user.full_name}</b>\n"

        f"🙋 Requested By : "
        f"<b>{message.from_user.full_name}</b>\n\n"

        "━━━━━━━━━━━━━━━━━━━━\n\n"

        "Vote for the new auction host.\n\n"

        f"📊 Votes : <b>0/{required_votes}</b>\n"

        f"👥 Auction Members : "
        f"<b>{total_members}</b>\n\n"

        "🎯 Required : <b>50%</b> of members"
        " (rounded up)",

        reply_markup=keyboard
    )


#===== HOST CHANGE VOTE =====

@router.callback_query(
    F.data.startswith("hostvote:")
)
async def host_change_vote(
    callback: CallbackQuery
):

    request_key = (
        callback.data.split(
            ":",
            1
        )[1]
    )

    request = host_change_requests.get(
        request_key
    )

    if not request:

        try:

            await callback.answer(
                "❌ This vote has expired.",
                show_alert=True
            )

        except Exception:

            pass

        return

    chat_id = request.get(
        "chat_id"
    )

    voter_id = int(
        callback.from_user.id
    )

    member_ids = set(
        request.get(
            "member_ids",
            []
        )
    )

    #===== MEMBER CHECK =====

    if voter_id not in member_ids:

        try:

            await callback.answer(
                "❌ Only auction members can vote.",
                show_alert=True
            )

        except Exception:

            pass

        return

    votes = request.get(
        "votes",
        []
    )

    #===== DUPLICATE VOTE =====

    if voter_id in votes:

        try:

            await callback.answer(
                "❌ You have already voted.",
                show_alert=True
            )

        except Exception:

            pass

        return

    #===== ADD VOTE =====

    votes.append(
        voter_id
    )

    request["votes"] = votes

    vote_count = len(
        votes
    )

    required_votes = int(
        request.get(
            "required_votes",
            1
        )
    )

    #===== HOST CHANGE APPROVED =====

    if vote_count >= required_votes:

        auction = get_auction(
            chat_id
        )

        if not auction:

            host_change_requests.pop(
                request_key,
                None
            )

            try:

                await callback.answer(
                    "❌ Auction no longer exists.",
                    show_alert=True
                )

            except Exception:

                pass

            return

        target_id = request.get(
            "target_id"
        )

        target_username = request.get(
            "target_username"
        )

        auction["host_id"] = target_id

        auction["host_username"] = (
            target_username
        )

        save_auction(
            auction
        )

        host_change_requests.pop(
            request_key,
            None
        )

        try:

            await callback.message.edit_text(

                "👑 <b>HOST CHANGED</b>\n\n"

                f"👤 New Host : "
                f"<b>{target_username}</b>\n\n"

                f"✅ Approved by "
                f"<b>{vote_count}/{required_votes}</b> "
                "members.\n\n"

                "🏏 The auction continues normally."
            )

        except Exception as e:

            print(
                "HOST CHANGE MESSAGE ERROR:",
                e
            )

        try:

            await callback.answer(
                "👑 Host changed successfully."
            )

        except Exception:

            pass

        return

    #===== UPDATE VOTE BUTTON =====

    keyboard = InlineKeyboardMarkup(

        inline_keyboard=[

            [

                InlineKeyboardButton(

                    text=(
                        f"✅ Approve "
                        f"{vote_count}/"
                        f"{required_votes}"
                    ),

                    callback_data=(
                        "hostvote:"
                        + request_key
                    )
                )
            ]
        ]
    )

    try:

        await callback.message.edit_reply_markup(
            reply_markup=keyboard
        )

    except Exception as e:

        error_text = str(
            e
        ).lower()

        if (
            "message is not modified"
            not in error_text
        ):

            print(
                "HOST VOTE UPDATE ERROR:",
                e
            )

    try:

        await callback.answer(
            "✅ Vote recorded."
        )

    except Exception:

        pass
        
        
#===== SHOW TEAM SQUAD =====

@router.message(
    Command("squad")
)
async def squad_command(
    message: Message
):

    save_chat(
        message
    )

    set_chat_context(
        message.chat.id
    )

    #===== GROUP ONLY =====

    if not is_group(
        message
    ):

        await message.reply(
            "❌ This command can only be used in Telegram groups."
        )

        return

    #===== TEAM NAME / CODE =====

    args = message.text.split(
        maxsplit=1
    )

    if len(args) != 2:

        await message.reply(
            "❌ Invalid Usage\n\n"
            "<code>/squad TEAM_CODE</code>\n\n"
            "Example:\n"
            "<code>/squad PB</code>"
        )

        return

    team_identifier = args[1].strip()

    #===== FIND TEAM =====

    team = get_team_squad(
        message.chat.id,
        team_identifier
    )

    if team is None:

        await message.reply(
            f"❌ Team <b>{team_identifier}</b> not found."
        )

        return

    players = team.get(
        "players",
        []
    )

    text = (
        f"🏏 <b>{team['name']} SQUAD</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👤 Manager : "
        f"<b>{team.get('manager_username', 'Not Assigned')}</b>\n"
        f"💰 Purse : "
        f"<b>₹{float(team.get('purse', 0)):.2f} Cr</b>\n"
        f"👥 Players : "
        f"<b>{len(players)}</b>\n\n"
    )

    if not players:

        text += (
            "📭 No players bought yet."
        )

    else:

        for index, player in enumerate(
            players,
            start=1
        ):

            text += (
                f"{index}. "
                f"<b>{player.get('name') or player.get('display_name') or player.get('first_name') or player.get('player_name') or 'Unknown'}</b>\n"
                f"   💰 ₹"
                f"{float(player.get('sold_price', 0)):.2f} Cr\n\n"
            )

    try:

        await message.answer_photo(
            photo=SQUAD_IMAGE_URL,
            caption=text
        )

    except Exception as e:

        print(
            "SQUAD IMAGE FAILED:",
            e
        )

        await message.reply(
            text
        )
    
   
    
#===== VIEW TEAM SQUAD =====

@router.callback_query(F.data.startswith("squad:"))
async def view_team_squad(callback: CallbackQuery):

    chat_id = callback.message.chat.id

    set_chat_context(
        chat_id
    )

    team_name = callback.data.split(
        ":",
        1
    )[1]

    team = get_team_squad(
        chat_id,
        team_name
    )

    if team is None:

        await callback.answer(
            "❌ Team not found.",
            show_alert=True
        )

        return

    players = team.get(
        "players",
        []
    )

    text = (
        f"🏏 <b>{team['name']} SQUAD</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👤 Manager : "
        f"<b>{team.get('manager_username', 'Not Assigned')}</b>\n"
        f"💰 Purse : "
        f"<b>₹{float(team.get('purse', 0)):.2f} Cr</b>\n"
        f"👥 Players : <b>{len(players)}</b>\n\n"
    )

    if not players:

        text += "📭 No players bought yet."

    else:

        for index, player in enumerate(
            players,
            start=1
        ):

            text += (
                f"{index}. "
                f"<b>{player.get('name', 'Unknown')}</b>\n"
                f"   💰 ₹"
                f"{float(player.get('sold_price', 0)):.2f} Cr\n\n"
            )

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔙 All Squads",
                    callback_data="squads"
                )
            ]
        ]
    )

    await callback.message.edit_caption(
        caption=text,
        reply_markup=keyboard
    )

    await callback.answer()
    
         
              
                        
#===== SHOW ALL SQUADS =====

@router.message(
    Command("squads")
)
async def squads_command(
    message: Message
):

    save_chat(
        message
    )

    set_chat_context(
        message.chat.id
    )

    #===== GROUP ONLY =====

    if not is_group(
        message
    ):

        await message.reply(
            "❌ This command can only be used in Telegram groups."
        )

        return

    #===== FIND TEAMS =====

    teams = get_teams()

    if not teams:

        await message.reply(
            "📭 No teams have been added yet."
        )

        return

    buttons = []
    row = []

    for team in teams:

        name = team.get(
            "name",
            "Unknown"
        )

        row.append(
            InlineKeyboardButton(
                text=f"🏏 {name}",
                callback_data=f"squad:{name}"
            )
        )

        if len(row) == 2:

            buttons.append(
                row
            )

            row = []

    if row:

        buttons.append(
            row
        )

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=buttons
    )

    text = (
        "🏆 <b>AUCTION SQUADS</b>\n\n"
        "Select a team to view its squad:"
    )

    try:

        await message.answer_photo(
            photo=SQUAD_IMAGE_URL,
            caption=text,
            reply_markup=keyboard
        )

    except Exception as e:

        print(
            "SQUADS IMAGE FAILED:",
            e
        )

        await message.reply(
            text,
            reply_markup=keyboard
        )

    

                                    
           



#===== SQUAD SETUP TASKS =====

squad_setup_tasks = {}

                                    
                                                      
#===== START SQUAD SETUP TIMER =====

def start_squad_setup_timer(
    bot,
    chat_id
):

    old_task = squad_setup_tasks.get(
        chat_id
    )

    if (
        old_task
        and not old_task.done()
    ):

        old_task.cancel()

    task = asyncio.create_task(
        squad_setup_timeout(
            bot,
            chat_id
        )
    )

    squad_setup_tasks[chat_id] = task

    return task


#===== SQUAD SETUP TIMEOUT =====

async def squad_setup_timeout(
    bot,
    chat_id
):

    try:

        await asyncio.sleep(
            SQUAD_SETUP_TIMEOUT
        )

        auction = get_auction(
            chat_id
        )

        if not auction:
            return

        if auction.get(
            "squad_settings_locked",
            False
        ):
            return

        result = apply_default_squad_limits(
            chat_id
        )

        if isinstance(
            result,
            dict
        ):

            await bot.send_message(
                chat_id,

                "⏰ <b>Squad Setup Time Over!</b>\n\n"

                "Default limits have been applied:\n\n"

                f"👥 Minimum Squad: "
                f"<b>{DEFAULT_MIN_SQUAD}</b>\n"

                f"👥 Maximum Squad: "
                f"<b>{DEFAULT_MAX_SQUAD}</b>\n"

                f"🌍 Overseas Limit: "
                f"<b>{DEFAULT_OS_LIMIT}</b>\n\n"

                "✅ Auction will continue with "
                "these limits."
            )

    except asyncio.CancelledError:

        return

    except Exception as e:

        print(
            "SQUAD SETUP TIMER ERROR:",
            e
        )

    finally:

        squad_setup_tasks.pop(
            chat_id,
            None
        )
        

                                                                                        #===== SET SQUAD LIMITS =====

@router.message(
    Command("set_limits")
)
async def set_limits_command(
    message: Message
):

    save_chat(
        message
    )

    set_chat_context(
        message.chat.id
    )

    #===== GROUP ONLY =====

    if not is_group(
        message
    ):

        await message.reply(
            "❌ This command can only be used in a group."
        )

        return

    #===== GET AUCTION =====

    auction = get_auction(
        message.chat.id
    )

    if not auction:

        await message.reply(
            "❌ No auction found."
        )

        return

    #===== HOST ONLY =====

    if message.from_user.id != auction.get(
        "host_id"
    ):

        await message.reply(
            "❌ Only the auction host can set squad limits."
        )

        return

    #===== CHECK LOCK =====

    if auction.get(
        "squad_settings_locked",
        False
    ):

        await message.reply(
            "❌ Squad limits are already locked."
        )

        return

    #===== ARGUMENTS =====

    args = message.text.split()

    if len(args) != 4:

        await message.reply(
            "❌ <b>Invalid Usage</b>\n\n"

            "Use:\n"
            "<code>/set_limits MIN MAX OS</code>\n\n"

            "Example:\n"
            "<code>/set_limits 18 25 8</code>"
        )

        return

    try:

        min_squad = int(
            args[1]
        )

        max_squad = int(
            args[2]
        )

        os_limit = int(
            args[3]
        )

    except ValueError:

        await message.reply(
            "❌ All limits must be numbers."
        )

        return

    result = set_squad_limits(
        message.chat.id,
        min_squad,
        max_squad,
        os_limit
    )

    if result == "invalid_min":

        await message.reply(
            "❌ Minimum squad must be at least 1."
        )

        return

    if result == "invalid_max":

        await message.reply(
            "❌ Maximum squad cannot be lower than minimum squad."
        )

        return

    if result == "invalid_os":

        await message.reply(
            "❌ Overseas limit cannot exceed maximum squad."
        )

        return

    if result in [
        "invalid",
        "no_auction"
    ]:

        await message.reply(
            "❌ Invalid squad settings."
        )

        return

    if result == "already_locked":

        await message.reply(
            "❌ Squad settings are already locked."
        )

        return

    #===== STOP SETUP TIMER =====

    task = squad_setup_tasks.get(
        message.chat.id
    )

    if (
        task
        and not task.done()
    ):

        task.cancel()

    await message.reply(

        "✅ <b>Squad Settings Saved!</b>\n\n"

        f"👥 Minimum Squad: "
        f"<b>{min_squad}</b>\n"

        f"👥 Maximum Squad: "
        f"<b>{max_squad}</b>\n"

        f"🌍 Overseas Limit: "
        f"<b>{os_limit}</b>\n\n"

        "🔒 Settings locked for this auction."
    )
                                                            
#===== PING =====

@router.message(
    Command("ping")
)
async def ping_command(
    message: Message
):

    save_chat(
        message
    )


    start = time.perf_counter()


    sent = await message.reply(
        "🏓 Pinging..."
    )


    latency = (
        time.perf_counter()
        - start
    ) * 1000


    await sent.edit_text(

        f"🏓 <b>Pong!</b>\n\n"

        "🟢 Status: Online\n"

        f"⚡ Latency: "
        f"<code>{latency:.2f} ms</code>"
    )




#===== RESTORE AUCTION =====

@router.message(
    Command("restore")
)
async def restore_command(
    message: Message
):

    print(
        "RESTORE COMMAND RECEIVED:",
        message.text
    )

    save_chat(
        message
    )

    set_chat_context(
        message.chat.id
    )

    #===== GROUP ONLY =====

    if not is_group(
        message
    ):

        await message.reply(
            "❌ This command can only be used in Telegram groups."
        )

        return

    #===== ARGUMENT =====

    args = message.text.split()

    if len(args) != 2:

        await message.reply(
            "❌ Invalid Usage\n\n"
            "<b>Format:</b>\n"
            "<code>/restore AUCTION_ID</code>\n\n"
            "Example:\n"
            "<code>/restore AUC-1234ABCD</code>"
        )

        return

    auction_id = (
        args[1].strip().upper()
    )

    #===== CURRENT AUCTION CHECK =====

    current = get_auction(
        message.chat.id
    )

    if current:

        if current.get(
            "status"
        ) not in [
            "ENDED",
            "CANCELLED"
        ]:

            await message.reply(
                "❌ This group already has an active auction."
            )

            return

    #===== RESTORE =====

    result = restore_auction(
        auction_id,
        message.from_user.id
    )

    #===== NOT FOUND =====

    if result == "not_found":

        await message.reply(
            "❌ Auction not found."
        )

        return

    #===== NOT HOST =====

    if result == "not_host":

        await message.reply(
            "❌ Only the original auction host "
            "can restore this auction."
        )

        return

    #===== EXPIRED =====

    if result == "expired":

        await message.reply(
            "❌ Restore window expired.\n\n"
            "⏱️ Auctions can only be restored "
            "within 2 hours of ending."
        )

        return

    #===== SAVE ERROR =====

    if result == "save_error":

        await message.reply(
            "❌ Failed to save the restored auction."
        )

        return

    #===== SUCCESS =====

    if isinstance(
        result,
        dict
    ):

        await message.reply(
            "♻️ <b>AUCTION RESTORED</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"🆔 Auction ID : "
            f"<code>{result.get('auction_id')}</code>\n\n"
            "✅ All auction data has been preserved.\n"
            "👥 Teams and squad rosters preserved.\n"
            "💰 Team purses preserved.\n"
            "📦 Player-set data preserved.\n\n"
            "📌 Auction status : <b>WAITING</b>"
        )

        return

    #===== UNKNOWN ERROR =====

    await message.reply(
        "❌ Restore failed."
    )
    
    
#===== SETS =====
@router.message(
    Command("sets")
)
async def list_sets_command(
    message: Message
):
    save_user(
        message
    )
    save_chat(
        message
    )
    #===== GROUP =====
    if is_group(
        message
    ):
        try:
            await message.bot.send_photo(
                chat_id=
                    message.from_user.id,
                photo=
                    SETS_IMAGE_URL,
                caption=(
                    "🏏 <b>IPL AUCTION</b>\n\n"
                    "Browse Available Player Sets\n\n"
                    "Select an auction type below."
                ),
                reply_markup=
                    sets_home_keyboard
            )
            await message.reply(
                "📩 <b>Check your DM</b>\n\n"
                "Tap the button below to open "
                "the player sets.",
                reply_markup=
                    check_dm_keyboard
            )
        except Exception as e:
            print(
                "SETS DM ERROR:",
                e
            )
            try:
                await message.bot.send_message(
                    chat_id=
                        message.from_user.id,
                    text=(
                        "🏏 <b>IPL AUCTION</b>\n\n"
                        "Browse Available Player Sets\n\n"
                        "Select an auction type below."
                    ),
                    reply_markup=
                        sets_home_keyboard
                )
                await message.reply(
                    "📩 <b>Check your DM</b>\n\n"
                    "Tap the button below to open "
                    "the player sets.",
                    reply_markup=
                        check_dm_keyboard
                )
            except Exception as dm_error:
                print(
                    "SETS DM FALLBACK ERROR:",
                    dm_error
                )
                await message.reply(
                    "❌ Please start the bot in DM first "
                    "using /start."
                )
        return
    #===== PRIVATE =====
    text = (
        "🏏 <b>IPL AUCTION</b>\n\n"
        "Browse Available Player Sets\n\n"
        "Select an auction type below."
    )
    try:
        await message.answer_photo(
            photo=
                SETS_IMAGE_URL,
            caption=
                text,
            reply_markup=
                sets_home_keyboard
        )
    except Exception as e:
        print(
            "SETS IMAGE FAILED:",
            e
        )
        await message.reply(
            text=
                text,
            reply_markup=
                sets_home_keyboard
        )

#===== BROADCAST =====

@router.message(
    Command("broadcast")
)
async def broadcast(
    message: Message
):

    save_chat(
        message
    )

    #===== ADMIN ONLY =====

    if not is_admin(
        message.from_user.id
    ):

        await message.reply(
            "❌ You are not the owner of this bot."
        )

        return

    users = load_json(
        USERS_FILE
    )

    chats = load_json(
        CHATS_FILE
    )

    if not isinstance(
        users,
        list
    ):

        users = []

    if not isinstance(
        chats,
        list
    ):

        chats = []

    success = 0
    failed = 0
    group_sent = 0

    #===== REPLY BROADCAST =====

    if message.reply_to_message:

        source = message.reply_to_message

        # Use Telegram's native FORWARD operation.
        # This preserves the original message, including
        # supported custom emoji, formatting and media,
        # and shows the original sender/source.

        for user in users:

            try:

                await message.bot.forward_message(
                    chat_id=user["user_id"],
                    from_chat_id=source.chat.id,
                    message_id=source.message_id
                )

                success += 1

            except Exception as e:

                print(
                    "USER BROADCAST ERROR:",
                    e
                )

                failed += 1

        for chat in chats:

            try:

                if chat.get(
                    "type"
                ) in [
                    "group",
                    "supergroup"
                ]:

                    await message.bot.forward_message(
                        chat_id=chat["chat_id"],
                        from_chat_id=source.chat.id,
                        message_id=source.message_id
                    )

                    group_sent += 1

            except Exception as e:

                print(
                    "GROUP BROADCAST ERROR:",
                    e
                )

                failed += 1

    #===== TEXT BROADCAST =====

    else:

        args = message.text.split(
            maxsplit=1
        )

        if len(args) < 2:

            await message.reply(

                "Usage:\n"

                "/broadcast Message\n\n"

                "OR\n"

                "Reply to any message with "
                "/broadcast"
            )

            return

        text = args[1]

        for user in users:

            try:

                await message.bot.send_message(
                    chat_id=user["user_id"],
                    text=text
                )

                success += 1

            except Exception as e:

                print(
                    "USER BROADCAST ERROR:",
                    e
                )

                failed += 1

        for chat in chats:

            try:

                if chat.get(
                    "type"
                ) in [
                    "group",
                    "supergroup"
                ]:

                    await message.bot.send_message(
                        chat_id=chat["chat_id"],
                        text=text
                    )

                    group_sent += 1

            except Exception as e:

                print(
                    "GROUP BROADCAST ERROR:",
                    e
                )

                failed += 1

    #===== RESULT =====

    await message.reply(

        "📢 <b>Broadcast Completed</b>\n\n"

        f"👤 Users : {success}\n"

        f"👥 Groups : {group_sent}\n"

        f"❌ Failed : {failed}"
    )


#===== BOT STATS =====

@router.message(
    Command("botstats")
)
async def botstats_command(
    message: Message
):

    save_chat(
        message
    )

    set_chat_context(
        message.chat.id
    )

    #===== ADMIN ONLY =====

    if not is_admin(
        message.from_user.id
    ):

        await message.reply(
            "❌ You are not the owner of this bot."
        )

        return

    #===== LOAD USERS =====

    users = load_json(
        USERS_FILE
    )

    if not isinstance(
        users,
        list
    ):

        users = []

    #===== LOAD CHATS =====

    chats = load_json(
        CHATS_FILE
    )

    if not isinstance(
        chats,
        list
    ):

        chats = []

    #===== COUNT GROUPS =====

    groups = 0

    for chat in chats:

        if chat.get(
            "type"
        ) in [
            "group",
            "supergroup"
        ]:

            groups += 1

    #===== COUNT AUCTIONS =====

    auctions_created = 0
    active_auctions = 0

    for chat in chats:

        chat_id = chat.get(
            "chat_id"
        )

        if chat_id is None:
            continue

        auction = get_auction(
            chat_id
        )

        if not auction:
            continue

        auctions_created += 1

        if auction.get(
            "status"
        ) == "RUNNING":

            active_auctions += 1

    #===== PLAYER SETS =====

    mega_sets = 0
    legends_sets = 0
    mini_sets = 0

    #===== MEGA AUCTION SETS =====

    try:

        mega_sets_folder = os.path.join(
            DATA_FOLDER,
            "mega_auction_sets",
            "players_sets"
        )

        mega_files = [
            filename
            for filename in os.listdir(
                mega_sets_folder
            )
            if filename.lower().endswith(
                ".json"
            )
        ]

        mega_sets = len(
            mega_files
        )

    except Exception as e:

        print(
            "MEGA SET COUNT ERROR:",
            e
        )

    #===== LEGENDS AUCTION SETS =====

    try:

        legends_sets_folder = os.path.join(
            DATA_FOLDER,
            "legends_auction_sets",
            "players_sets"
        )

        legends_files = [
            filename
            for filename in os.listdir(
                legends_sets_folder
            )
            if filename.lower().endswith(
                ".json"
            )
        ]

        legends_sets = len(
            legends_files
        )

    except Exception as e:

        print(
            "LEGENDS SET COUNT ERROR:",
            e
        )

    #===== MINI AUCTION 27 SETS =====

    try:

        mini_sets_folder = os.path.join(
            DATA_FOLDER,
            "mini_auction_sets",
            "players_sets"
        )

        mini_files = [
            filename
            for filename in os.listdir(
                mini_sets_folder
            )
            if filename.lower().endswith(
                ".json"
            )
        ]

        mini_sets = len(
            mini_files
        )

    except Exception as e:

        print(
            "MINI SET COUNT ERROR:",
            e
        )

    #===== STATS MESSAGE =====

    await message.reply(

        "📊 <b>BOT STATISTICS</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"

        f"👤 Users : <b>{len(users)}</b>\n"

        f"👥 Groups : <b>{groups}</b>\n"

        f"🏏 Auctions Created: "
        f"<b>{auctions_created}</b>\n"

        f"🏏 Active Auctions : "
        f"<b>{active_auctions}</b>\n"

        "📦 <b>Current Sets</b>\n"

        f"        - Mega Auction Sets : "
        f"<b>{mega_sets}</b>\n"

        f"        - Legends Auction Sets : "
        f"<b>{legends_sets}</b>\n"

        f"        - Mini Auction 27 Sets : "
        f"<b>{mini_sets}</b>\n"

        "━━━━━━━━━━━━━━━━━━━━\n"

        "🤖 Bot is running normally."
    )

    
                                                                                  

#===== AUCTION STATUS COMMAND =====

@router.message(
    Command("auc_status")
)
async def auc_status(
    message: Message
):

    auction = get_auction(
        message.chat.id
    )

    if not auction:

        await message.answer(
            "❌ No auction room exists.",
            parse_mode="HTML"
        )

        return

    #===== AUCTION ID =====

    auction_id = auction.get(
        "auction_id",
        "-"
    )

    #===== MODE =====

    mode = auction.get(
        "auction_type",
        auction.get(
            "mode",
            "MEGA"
        )
    )

    mode = str(
        mode
    ).upper()

    if "LEGEND" in mode:
        mode = "LEGENDS"
    elif "MINI" in mode:
        mode = "MINI 2027"
    else:
        mode = "MEGA"

    #===== AUCTION STATUS =====

    status = str(
        auction.get(
            "status",
            ""
        )
    ).upper()

    if status in [
        "ENDED",
        "CANCELLED"
    ]:
        status_text = (
            "🔴 <b>Auction Ended</b>"
        )
    else:
        status_text = (
            "🟢 <b>Auction Ongoing</b>"
        )

    #===== SOLD / UNSOLD =====

    sold_players = auction.get(
        "sold_players",
        []
    )

    unsold_players = auction.get(
        "unsold_players",
        []
    )

    if not isinstance(sold_players, list):
        sold_players = []

    if not isinstance(unsold_players, list):
        unsold_players = []

    sold_count = len(sold_players)
    unsold_count = len(unsold_players)

    #===== TEXT =====

    text = (
        "📊 <b>AUCTION STATUS</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🆔 Auc ID: <code>{auction_id}</code>\n"
        f"🏏 Mode: <b>{mode}</b>\n\n"
        f"{status_text}\n\n"
        f"💰 Players Sold: <b>{sold_count}</b>\n"
        f"❌ Unsold: <b>{unsold_count}</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "Choose an option below:"
    )

    #===== BUTTONS =====

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Sold",
                    callback_data="auc_sold_list"
                ),
                InlineKeyboardButton(
                    text="❌ Unsold",
                    callback_data="auc_unsold_list"
                )
            ],
            [
                InlineKeyboardButton(
                    text="💰 Purse",
                    callback_data="auc_purse_list"
                ),
                InlineKeyboardButton(
                    text="📦 Set Status",
                    callback_data="auc_set_status"
                )
            ]
        ]
    )

    #===== STATUS IMAGE =====

    try:
        await message.answer_photo(
            photo=AUCTION_STATUS_IMAGE_URL,
            caption=text,
            reply_markup=keyboard
        )

    except Exception as e:
        print(
            "AUCTION STATUS IMAGE FAILED:",
            repr(e)
        )

        await message.answer(
            text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )

    

# =====================================================
# ADD MISSING PLAYER FLOW
# =====================================================

# Set this to your actual Telegram group ID.
ADD_PLAYER_ALLOWED_GROUP_ID = -1001234567890


class AddPlayerState(StatesGroup):
    choosing_mode = State()
    waiting_id = State()
    choosing_set = State()
    waiting_name = State()
    waiting_role = State()
    waiting_image = State()
    waiting_base_price = State()
    waiting_country = State()
    choosing_overseas = State()


def add_player_context_allowed(chat_id, chat_type):
    if chat_type == "private":
        return True

    return (
        chat_type in ("group", "supergroup")
        and chat_id == ADD_PLAYER_ALLOWED_GROUP_ID
    )


def add_player_mode_folder(mode):
    if mode == "mega":
        return os.path.join(
            DATA_FOLDER, "mega_auction_sets", "players_sets"
        )

    if mode == "legends":
        return os.path.join(
            DATA_FOLDER, "legends_auction_sets", "players_sets"
        )

    return None


def add_player_mode_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🏏 Mega",
                    callback_data="addpl:mode:mega",
                ),
                InlineKeyboardButton(
                    text="👑 Legends",
                    callback_data="addpl:mode:legends",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="❌ Cancel",
                    callback_data="addpl:cancel",
                )
            ],
        ]
    )


def add_player_yes_no_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Yes",
                    callback_data="addpl:image:yes",
                ),
                InlineKeyboardButton(
                    text="❌ No",
                    callback_data="addpl:image:no",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="Cancel",
                    callback_data="addpl:cancel",
                )
            ],
        ]
    )


def add_player_overseas_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🌍 Overseas — True",
                    callback_data="addpl:os:true",
                )
            ],
            [
                InlineKeyboardButton(
                    text="🇮🇳 Indian — False",
                    callback_data="addpl:os:false",
                )
            ],
            [
                InlineKeyboardButton(
                    text="❌ Cancel",
                    callback_data="addpl:cancel",
                )
            ],
        ]
    )


def add_player_set_keyboard(sets):
    buttons = []

    for index, set_name in enumerate(sets):
        buttons.append([
            InlineKeyboardButton(
                text=f"📦 {set_name}",
                callback_data=f"addpl:set:{index}",
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="❌ Cancel",
            callback_data="addpl:cancel",
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def scan_player_ids(players_sets_folder):
    """
    Returns:
        used_ids: {integer_id: set_name}
        highest_id: highest integer ID or None
        error: error message or None

    If any JSON file cannot be read or is malformed,
    abort the scan rather than risk accepting a duplicate.
    """
    used_ids = {}
    highest_id = None

    try:
        filenames = sorted(os.listdir(players_sets_folder))
    except OSError as exc:
        return {}, None, f"Could not read player sets folder: {exc}"

    for filename in filenames:
        if not filename.lower().endswith(".json"):
            continue

        file_path = os.path.join(players_sets_folder, filename)

        if not os.path.isfile(file_path):
            continue

        try:
            with open(file_path, "r", encoding="utf-8") as file:
                players = json.load(file)
        except (OSError, json.JSONDecodeError) as exc:
            return {}, None, (
                f"Could not read {filename}. "
                f"Fix this JSON file before adding a player. ({exc})"
            )

        if not isinstance(players, list):
            return {}, None, (
                f"{filename} does not contain a JSON player list."
            )

        set_name = os.path.splitext(filename)[0]

        for player in players:
            if not isinstance(player, dict):
                continue

            player_id = player.get("id")

            # Accept integer IDs and digit-only strings from older files.
            if isinstance(player_id, bool):
                continue

            if isinstance(player_id, int):
                numeric_id = player_id
            elif isinstance(player_id, str) and player_id.isdigit():
                numeric_id = int(player_id)
            else:
                continue

            if numeric_id in used_ids:
                return {}, None, (
                    f"Existing duplicate ID {numeric_id} found in "
                    f"'{used_ids[numeric_id]}' and '{set_name}'. "
                    "Fix the duplicate before adding a player."
                )

            used_ids[numeric_id] = set_name

            if highest_id is None or numeric_id > highest_id:
                highest_id = numeric_id

    return used_ids, highest_id, None


async def add_player_ask_base_price(message, state):
    await state.set_state(AddPlayerState.waiting_base_price)

    await message.answer(
        "💰 Enter the player's base price in Cr.\n\n"
        "Example: <code>1.5</code>"
    )


# =====================================================
# /ADD_PL COMMAND
# =====================================================

@router.message(Command("add_pl"))
async def add_player_start(
    message: Message,
    state: FSMContext,
):
    if not message.from_user:
        return

    if not add_player_context_allowed(
        message.chat.id,
        message.chat.type,
    ):
        await message.reply(
            "❌ Use /add_pl in private chat or the configured group."
        )
        return

    if not is_admin(message.from_user.id):
        await message.reply(
            "❌ Only authorized bot admins can add players."
        )
        return

    await state.clear()
    await state.set_state(AddPlayerState.choosing_mode)

    await message.answer(
        "➕ <b>ADD MISSING PLAYER</b>\n\n"
        "First, choose the auction mode:",
        reply_markup=add_player_mode_keyboard(),
    )


# =====================================================
# CALLBACKS: MODE, SET, IMAGE, OVERSEAS, CANCEL
# =====================================================

@router.callback_query(F.data.startswith("addpl:"))
async def add_player_callbacks(
    callback: CallbackQuery,
    state: FSMContext,
):
    if not callback.message or not callback.from_user:
        await callback.answer()
        return

    if not add_player_context_allowed(
        callback.message.chat.id,
        callback.message.chat.type,
    ):
        await callback.answer(
            "This chat cannot use this command.",
            show_alert=True,
        )
        return

    if not is_admin(callback.from_user.id):
        await callback.answer(
            "Only authorized bot admins can do this.",
            show_alert=True,
        )
        return

    data = callback.data or ""

    # ---------------- CANCEL ----------------
    if data == "addpl:cancel":
        await state.clear()
        await callback.message.edit_text(
            "❌ Add-player process cancelled."
        )
        await callback.answer()
        return

    # ---------------- CHOOSE MODE ----------------
    if data.startswith("addpl:mode:"):
        mode = data.split(":")[2]

        if mode not in ("mega", "legends"):
            await callback.answer("Invalid mode.", show_alert=True)
            return

        folder = add_player_mode_folder(mode)

        if not folder or not os.path.isdir(folder):
            await callback.answer(
                "Player sets folder not found.",
                show_alert=True,
            )
            return

        sets = sorted(
            [
                os.path.splitext(filename)[0]
                for filename in os.listdir(folder)
                if filename.lower().endswith(".json")
                and os.path.isfile(os.path.join(folder, filename))
            ],
            key=str.casefold,
        )

        if not sets:
            await state.clear()
            await callback.message.edit_text(
                f"❌ No player sets found for {mode.title()}."
            )
            await callback.answer()
            return

        used_ids, highest_id, error = scan_player_ids(folder)

        if error:
            await state.clear()
            await callback.message.edit_text(
                f"❌ Cannot check player IDs safely.\n\n{error}"
            )
            await callback.answer()
            return

        highest_text = (
            str(highest_id) if highest_id is not None else "None yet"
        )

        await state.update_data(
            mode=mode,
            available_sets=sets,
            used_ids=used_ids,
        )
        await state.set_state(AddPlayerState.waiting_id)

        await callback.message.edit_text(
            f"🏏 Mode: <b>{mode.title()}</b>\n\n"
            f"📊 Highest existing ID across ALL {mode.title()} sets: "
            f"<code>{highest_text}</code>\n\n"
            "🔢 Enter the new player's ID.\n"
            "The ID is compulsory and must be a positive integer.\n"
            "If it already exists in any set, you must enter another ID."
        )
        await callback.answer()
        return

    # ---------------- CHOOSE SET ----------------
    if data.startswith("addpl:set:"):
        if await state.get_state() != AddPlayerState.choosing_set.state:
            await callback.answer(
                "This step has expired. Use /add_pl again.",
                show_alert=True,
            )
            return

        try:
            set_index = int(data.split(":")[2])
        except (ValueError, IndexError):
            await callback.answer("Invalid set.", show_alert=True)
            return

        stored = await state.get_data()
        sets = stored.get("available_sets", [])

        if not 0 <= set_index < len(sets):
            await callback.answer("Set not found.", show_alert=True)
            return

        set_name = sets[set_index]
        mode = stored.get("mode")

        await state.update_data(set_name=set_name)
        await state.set_state(AddPlayerState.waiting_name)

        await callback.message.edit_text(
            f"🏏 Mode: <b>{mode.title()}</b>\n"
            f"🔢 ID: <code>{stored['player_id']}</code>\n"
            f"📦 Set: <b>{set_name}</b>\n\n"
            "Send the player's full name."
        )
        await callback.answer()
        return

    # ---------------- IMAGE YES / NO ----------------
    if data in ("addpl:image:yes", "addpl:image:no"):
        if await state.get_state() != AddPlayerState.waiting_image.state:
            await callback.answer(
                "This step has expired.",
                show_alert=True,
            )
            return

        if data == "addpl:image:yes":
            await callback.message.edit_text(
                "🖼 Send the image filename, for example:\n"
                "<code>timseifert.jpg</code>\n\n"
                "Enter the filename used by your bot's player-image system."
            )
        else:
            await state.update_data(image=None)
            await add_player_ask_base_price(callback.message, state)
            await callback.message.edit_reply_markup(reply_markup=None)

        await callback.answer()
        return

    # ---------------- OVERSEAS TRUE / FALSE ----------------
    if data in ("addpl:os:true", "addpl:os:false"):
        if await state.get_state() != AddPlayerState.choosing_overseas.state:
            await callback.answer(
                "This step has expired.",
                show_alert=True,
            )
            return

        overseas = data.endswith("true")
        details = await state.get_data()

        mode = details.get("mode")
        set_name = details.get("set_name")
        folder = add_player_mode_folder(mode)

        if not folder or not set_name:
            await state.clear()
            await callback.message.edit_text(
                "❌ The selected set was lost. Run /add_pl again."
            )
            await callback.answer()
            return

        file_path = os.path.join(folder, f"{set_name}.json")

        # Re-scan every set immediately before saving.
        used_ids, _, scan_error = scan_player_ids(folder)

        if scan_error:
            await state.clear()
            await callback.message.edit_text(
                f"❌ Cannot safely save the player.\n\n{scan_error}"
            )
            await callback.answer()
            return

        player_id = details["player_id"]

        if player_id in used_ids:
            existing_set = used_ids[player_id]
            await state.set_state(AddPlayerState.waiting_id)
            await state.update_data(used_ids=used_ids)

            await callback.message.edit_text(
                f"❌ ID <code>{player_id}</code> is now being used in "
                f"<b>{existing_set}</b>.\n\n"
                "Please enter another positive integer ID."
            )
            await callback.answer()
            return

        try:
            with open(file_path, "r", encoding="utf-8") as file:
                players = json.load(file)
        except (OSError, json.JSONDecodeError) as exc:
            await state.clear()
            await callback.message.edit_text(
                f"❌ Could not read the selected set. No changes made.\n{exc}"
            )
            await callback.answer()
            return

        if not isinstance(players, list):
            await state.clear()
            await callback.message.edit_text(
                "❌ The selected JSON file is not a player list. "
                "No changes were made."
            )
            await callback.answer()
            return

        name = details["name"]

        if any(
            isinstance(player, dict)
            and str(player.get("name", "")).strip().casefold()
                == name.casefold()
            for player in players
        ):
            await state.clear()
            await callback.message.edit_text(
                f"⚠️ <b>{name}</b> already exists in <b>{set_name}</b>.\n"
                "No duplicate player was added."
            )
            await callback.answer()
            return

        player = {
            "id": player_id,
            "name": name,
            "role": details["role"],
            "country": details["country"],
            "overseas": overseas,
            "base_price": details["base_price"],
            "set": set_name,
            "image": details.get("image"),
        }

        players.append(player)

        try:
            save_json(file_path, players)
        except Exception as exc:
            print("ADD PLAYER SAVE ERROR:", repr(exc))
            await state.clear()
            await callback.message.answer(
                "❌ Failed to save the player. Check the bot logs."
            )
            await callback.answer()
            return

        await state.clear()

        await callback.message.edit_text(
            "✅ <b>PLAYER ADDED SUCCESSFULLY</b>\n\n"
            f"🔢 ID: <code>{player_id}</code>\n"
            f"👤 Name: <b>{name}</b>\n"
            f"🏏 Mode: <b>{mode.title()}</b>\n"
            f"📦 Set: <b>{set_name}</b>\n"
            f"🎯 Role: <b>{details['role']}</b>\n"
            f"💰 Base price: <b>₹{details['base_price']:.2f} Cr</b>\n"
            f"🌎 Nationality: <b>{details['country']}</b>\n"
            f"🌍 Overseas: <b>{overseas}</b>\n"
            f"🖼 Image: <code>{details.get('image') or 'None'}</code>"
        )
        await callback.answer("Player added.")
        return

    await callback.answer()


# =====================================================
# PLAYER ID
# =====================================================

@router.message(AddPlayerState.waiting_id)
async def add_player_get_id(
    message: Message,
    state: FSMContext,
):
    if not message.from_user:
        return

    if not add_player_context_allowed(message.chat.id, message.chat.type):
        await state.clear()
        return

    if not is_admin(message.from_user.id):
        await state.clear()
        return

    raw_id = (message.text or "").strip()

    if not raw_id.isascii() or not raw_id.isdigit():
        await message.reply(
            "❌ ID is compulsory and must contain digits only.\n"
            "Example: <code>251</code>"
        )
        return

    player_id = int(raw_id)

    if player_id <= 0:
        await message.reply("❌ ID must be greater than zero.")
        return

    details = await state.get_data()
    mode = details.get("mode")
    folder = add_player_mode_folder(mode)

    if not folder:
        await state.clear()
        await message.reply("❌ Auction mode was lost. Run /add_pl again.")
        return

    # Scan again for the most up-to-date duplicate check.
    used_ids, highest_id, error = scan_player_ids(folder)

    if error:
        await state.clear()
        await message.reply(
            f"❌ Cannot check IDs safely.\n\n{error}"
        )
        return

    if player_id in used_ids:
        await state.update_data(used_ids=used_ids)
        await message.reply(
            f"❌ ID <code>{player_id}</code> already exists in "
            f"<b>{used_ids[player_id]}</b>.\n\n"
            "Please enter a different ID."
        )
        return

    await state.update_data(
        player_id=player_id,
        used_ids=used_ids,
    )

    sets = details.get("available_sets", [])

    if not sets:
        await state.clear()
        await message.reply("❌ No sets found. Run /add_pl again.")
        return

    await state.set_state(AddPlayerState.choosing_set)

    highest_text = (
        str(highest_id) if highest_id is not None else "None yet"
    )

    await message.answer(
        f"✅ ID <code>{player_id}</code> is available.\n"
        f"📊 Current highest ID: <code>{highest_text}</code>\n\n"
        "Now choose the player set:",
        reply_markup=add_player_set_keyboard(sets),
    )


# =====================================================
# PLAYER NAME
# =====================================================

@router.message(AddPlayerState.waiting_name)
async def add_player_name(
    message: Message,
    state: FSMContext,
):
    if not message.from_user:
        return

    if not add_player_context_allowed(message.chat.id, message.chat.type):
        await state.clear()
        return

    if not is_admin(message.from_user.id):
        await state.clear()
        return

    name = (message.text or "").strip()

    if not name or name.startswith("/"):
        await message.reply("❌ Send a valid player name.")
        return

    await state.update_data(name=name)
    await state.set_state(AddPlayerState.waiting_role)

    await message.answer(
        "🎯 Enter the player's role.\n\n"
        "Example: <code>Batter</code>, <code>Bowler</code>, "
        "<code>All-Rounder</code>, <code>Wicket-Keeper</code>."
    )


# =====================================================
# PLAYER ROLE
# =====================================================

@router.message(AddPlayerState.waiting_role)
async def add_player_role(
    message: Message,
    state: FSMContext,
):
    if not message.from_user:
        return

    if not add_player_context_allowed(message.chat.id, message.chat.type):
        await state.clear()
        return

    if not is_admin(message.from_user.id):
        await state.clear()
        return

    role = (message.text or "").strip()

    if not role or role.startswith("/"):
        await message.reply("❌ Enter a valid player role.")
        return

    await state.update_data(role=role)
    await state.set_state(AddPlayerState.waiting_image)

    await message.answer(
        "🖼 Do you have an image filename for this player?",
        reply_markup=add_player_yes_no_keyboard(),
    )

    
# =====================================================
# PLAYER IMAGE FILENAME
# =====================================================
        
                
@router.message(AddPlayerState.waiting_image)
async def add_player_image(
    message: Message,
    state: FSMContext,
):
    if not message.from_user:
        return

    if not add_player_context_allowed(message.chat.id, message.chat.type):
        await state.clear()
        return

    if not is_admin(message.from_user.id):
        await state.clear()
        return

    image = (message.text or "").strip()

    if (
        not image
        or image.startswith("/")
        or "/" in image
        or "\\" in image
    ):
        await message.reply(
            "❌ Enter only the image filename, for example "
            "<code>timseifert.jpg</code>, or press No."
        )
        return

    await state.update_data(image=image)
    await add_player_ask_base_price(message, state)    
        

# =====================================================
# BASE PRICE
# =====================================================

@router.message(AddPlayerState.waiting_base_price)
async def add_player_base_price(
    message: Message,
    state: FSMContext,
):
    if not message.from_user:
        return

    if not add_player_context_allowed(message.chat.id, message.chat.type):
        await state.clear()
        return

    if not is_admin(message.from_user.id):
        await state.clear()
        return

    try:
        base_price = float((message.text or "").strip())
    except (TypeError, ValueError):
        await message.reply(
            "❌ Enter a number, for example <code>1.5</code>."
        )
        return

    if not math.isfinite(base_price) or base_price < 0:
        await message.reply("❌ Base price must be zero or greater.")
        return

    await state.update_data(base_price=base_price)
    await state.set_state(AddPlayerState.waiting_country)

    await message.answer(
        "🌎 Enter the player's nationality.\n\n"
        "Example: <code>India</code>, <code>Australia</code>."
    )
     
# =====================================================
# NATIONALITY
# =====================================================

@router.message(AddPlayerState.waiting_country)
async def add_player_country(
    message: Message,
    state: FSMContext,
):
    if not message.from_user:
        return

    if not add_player_context_allowed(message.chat.id, message.chat.type):
        await state.clear()
        return

    if not is_admin(message.from_user.id):
        await state.clear()
        return

    country = (message.text or "").strip()

    if not country or country.startswith("/"):
        await message.reply("❌ Enter a valid nationality.")
        return

    await state.update_data(country=country)
    await state.set_state(AddPlayerState.choosing_overseas)

    await message.answer(
        "🌍 Is this player an overseas player?",
        reply_markup=add_player_overseas_keyboard(),
    )     
     
   
   
# =====================================================
# REMOVE PLAYER FLOW
# =====================================================

REMOVE_PLAYER_ALLOWED_GROUP_ID =-1004412945197 


class RemovePlayerState(StatesGroup):
    choosing_mode = State()
    choosing_set = State()
    waiting_query = State()
    confirming_remove = State()


def remove_player_context_allowed(chat_id, chat_type):
    if chat_type == "private":
        return True

    return (
        chat_type in ("group", "supergroup")
        and chat_id == REMOVE_PLAYER_ALLOWED_GROUP_ID
    )


def remove_player_mode_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🏏 Mega",
                    callback_data="rmpl:mode:mega",
                ),
                InlineKeyboardButton(
                    text="👑 Legends",
                    callback_data="rmpl:mode:legends",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="❌ Cancel",
                    callback_data="rmpl:cancel",
                )
            ],
        ]
    )


def remove_player_set_keyboard(sets):
    buttons = []

    for index, set_name in enumerate(sets):
        buttons.append([
            InlineKeyboardButton(
                text=f"📦 {set_name}",
                callback_data=f"rmpl:set:{index}",
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="🔍 Search All Sets",
            callback_data="rmpl:set:all",
        )
    ])
    buttons.append([
        InlineKeyboardButton(
            text="❌ Cancel",
            callback_data="rmpl:cancel",
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def remove_player_confirm_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🗑 Confirm Remove",
                    callback_data="rmpl:confirm:yes",
                ),
                InlineKeyboardButton(
                    text="↩️ Keep Player",
                    callback_data="rmpl:confirm:no",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="❌ Cancel",
                    callback_data="rmpl:cancel",
                )
            ],
        ]
    )


def _normalize_player_id(raw_id):
    if isinstance(raw_id, bool):
        return None
    if isinstance(raw_id, int):
        return raw_id
    if isinstance(raw_id, str) and raw_id.strip().isdigit():
        return int(raw_id.strip())
    return None


def find_matching_players(folder, query, target_set=None):
    """
    Search one set or all JSON sets in `folder` by numeric ID or case-insensitive name.
    Returns: (matches, error_message)
      each match is a dict: {
          "set_name": str,
          "file_path": str,
          "index": int,
          "player": dict,
      }
    """
    cleaned = query.strip()
    if not cleaned:
        return [], "Empty search query."

    is_numeric_query = cleaned.isascii() and cleaned.isdigit()
    numeric_target = int(cleaned) if is_numeric_query else None
    name_target = cleaned.casefold()

    if target_set:
        filenames = [f"{target_set}.json"]
    else:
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
            return [], f"Could not read player sets folder: {exc}"

    matches = []

    for filename in filenames:
        file_path = os.path.join(folder, filename)
        if not os.path.isfile(file_path):
            continue

        try:
            with open(file_path, "r", encoding="utf-8") as file:
                players = json.load(file)
        except (OSError, json.JSONDecodeError) as exc:
            return [], f"Could not read {filename}: {exc}"

        if not isinstance(players, list):
            return [], f"{filename} does not contain a JSON player list."

        set_name = os.path.splitext(filename)[0]

        for idx, player in enumerate(players):
            if not isinstance(player, dict):
                continue

            pid = _normalize_player_id(player.get("id"))
            pname = str(player.get("name", "")).strip().casefold()

            matched = False
            if is_numeric_query and pid == numeric_target:
                matched = True
            elif not is_numeric_query and pname == name_target:
                matched = True

            if matched:
                matches.append({
                    "set_name": set_name,
                    "file_path": file_path,
                    "index": idx,
                    "player": player,
                })

    return matches, None


def _format_player_summary(mode, set_name, player):
    pid = player.get("id", "N/A")
    name = player.get("name", "Unknown")
    role = player.get("role", "N/A")
    country = player.get("country", "N/A")
    overseas = player.get("overseas", "N/A")
    image = player.get("image") or "None"

    raw_price = player.get("base_price")
    if isinstance(raw_price, (int, float)) and not isinstance(raw_price, bool):
        price_text = f"₹{float(raw_price):.2f} Cr"
    else:
        price_text = str(raw_price) if raw_price is not None else "N/A"

    return (
        f"🔢 ID: <code>{pid}</code>\n"
        f"👤 Name: <b>{name}</b>\n"
        f"🏏 Mode: <b>{mode.title()}</b>\n"
        f"📦 Set: <b>{set_name}</b>\n"
        f"🎯 Role: <b>{role}</b>\n"
        f"💰 Base price: <b>{price_text}</b>\n"
        f"🌎 Nationality: <b>{country}</b>\n"
        f"🌍 Overseas: <b>{overseas}</b>\n"
        f"🖼 Image: <code>{image}</code>"
    )


# =====================================================
# /REMOVE_PL COMMAND
# =====================================================

@router.message(Command("remove_pl"))
async def remove_player_start(
    message: Message,
    state: FSMContext,
):
    if not message.from_user:
        return

    if not remove_player_context_allowed(
        message.chat.id,
        message.chat.type,
    ):
        await message.reply(
            "❌ Use /remove_pl in private chat or the configured group."
        )
        return

    if not is_admin(message.from_user.id):
        await message.reply(
            "❌ Only authorized bot admins can remove players."
        )
        return

    await state.clear()
    await state.set_state(RemovePlayerState.choosing_mode)

    await message.answer(
        "🗑 <b>REMOVE PLAYER</b>\n\n"
        "First, choose the auction mode:",
        reply_markup=remove_player_mode_keyboard(),
    )


# =====================================================
# CALLBACKS: MODE, SET, CONFIRM, CANCEL
# =====================================================

@router.callback_query(F.data.startswith("rmpl:"))
async def remove_player_callbacks(
    callback: CallbackQuery,
    state: FSMContext,
):
    if not callback.message or not callback.from_user:
        await callback.answer()
        return

    if not remove_player_context_allowed(
        callback.message.chat.id,
        callback.message.chat.type,
    ):
        await callback.answer(
            "This chat cannot use this command.",
            show_alert=True,
        )
        return

    if not is_admin(callback.from_user.id):
        await callback.answer(
            "Only authorized bot admins can do this.",
            show_alert=True,
        )
        return

    data = callback.data or ""

    # ---------------- CANCEL ----------------
    if data == "rmpl:cancel":
        await state.clear()
        await callback.message.edit_text(
            "❌ Remove-player process cancelled."
        )
        await callback.answer()
        return

    # ---------------- CHOOSE MODE ----------------
    if data.startswith("rmpl:mode:"):
        mode = data.split(":")[2]

        if mode not in ("mega", "legends"):
            await callback.answer("Invalid mode.", show_alert=True)
            return

        folder = add_player_mode_folder(mode)

        if not folder or not os.path.isdir(folder):
            await callback.answer(
                "Player sets folder not found.",
                show_alert=True,
            )
            return

        sets = sorted(
            [
                os.path.splitext(filename)[0]
                for filename in os.listdir(folder)
                if filename.lower().endswith(".json")
                and os.path.isfile(os.path.join(folder, filename))
            ],
            key=str.casefold,
        )

        if not sets:
            await state.clear()
            await callback.message.edit_text(
                f"❌ No player sets found for {mode.title()}."
            )
            await callback.answer()
            return

        await state.update_data(
            mode=mode,
            available_sets=sets,
        )
        await state.set_state(RemovePlayerState.choosing_set)

        await callback.message.edit_text(
            f"🏏 Mode: <b>{mode.title()}</b>\n\n"
            "Choose the set containing the player, or search all sets:",
            reply_markup=remove_player_set_keyboard(sets),
        )
        await callback.answer()
        return

    # ---------------- CHOOSE SET ----------------
    if data.startswith("rmpl:set:"):
        if await state.get_state() != RemovePlayerState.choosing_set.state:
            await callback.answer(
                "This step has expired. Use /remove_pl again.",
                show_alert=True,
            )
            return

        raw_target = data.split(":")[2]
        stored = await state.get_data()
        mode = stored.get("mode")
        sets = stored.get("available_sets", [])

        if raw_target == "all":
            target_set = None
            set_label = "All Sets"
        else:
            try:
                set_index = int(raw_target)
            except ValueError:
                await callback.answer("Invalid set.", show_alert=True)
                return

            if not 0 <= set_index < len(sets):
                await callback.answer("Set not found.", show_alert=True)
                return

            target_set = sets[set_index]
            set_label = target_set

        await state.update_data(
            target_set=target_set,
            set_label=set_label,
        )
        await state.set_state(RemovePlayerState.waiting_query)

        await callback.message.edit_text(
            f"🏏 Mode: <b>{mode.title()}</b>\n"
            f"📦 Scope: <b>{set_label}</b>\n\n"
            "Send the <b>Player ID</b> (number) or <b>exact Player Name</b> "
            "to remove."
        )
        await callback.answer()
        return

    # ---------------- CONFIRM REMOVE ----------------
    if data in ("rmpl:confirm:yes", "rmpl:confirm:no"):
        if await state.get_state() != RemovePlayerState.confirming_remove.state:
            await callback.answer(
                "This step has expired. Use /remove_pl again.",
                show_alert=True,
            )
            return

        if data == "rmpl:confirm:no":
            await state.clear()
            await callback.message.edit_text(
                "↩️ Removal aborted. Player was kept in the set."
            )
            await callback.answer("Kept player.")
            return

        details = await state.get_data()
        mode = details.get("mode")
        file_path = details.get("file_path")
        set_name = details.get("set_name")
        expected_id = details.get("expected_id")
        expected_name = details.get("expected_name")

        if not file_path or not set_name:
            await state.clear()
            await callback.message.edit_text(
                "❌ Removal data expired. Run /remove_pl again."
            )
            await callback.answer()
            return

        try:
            with open(file_path, "r", encoding="utf-8") as file:
                players = json.load(file)
        except (OSError, json.JSONDecodeError) as exc:
            await state.clear()
            await callback.message.edit_text(
                f"❌ Could not read <b>{set_name}</b>. No changes made.\n{exc}"
            )
            await callback.answer()
            return

        if not isinstance(players, list):
            await state.clear()
            await callback.message.edit_text(
                "❌ Target JSON file is not a player list. No changes made."
            )
            await callback.answer()
            return

        # Locate player safely at save time rather than trusting stale index.
        remove_index = None
        removed_player = None

        for idx, item in enumerate(players):
            if not isinstance(item, dict):
                continue
            item_id = _normalize_player_id(item.get("id"))
            item_name = str(item.get("name", "")).strip()

            if expected_id is not None and item_id == expected_id:
                remove_index = idx
                removed_player = item
                break
            if expected_id is None and item_name.casefold() == str(expected_name).casefold():
                remove_index = idx
                removed_player = item
                break

        if remove_index is None or removed_player is None:
            await state.clear()
            await callback.message.edit_text(
                "⚠️ Player was already removed or no longer found in "
                f"<b>{set_name}</b>."
            )
            await callback.answer()
            return

        players.pop(remove_index)

        try:
            save_json(file_path, players)
        except Exception as exc:
            print("REMOVE PLAYER SAVE ERROR:", repr(exc))
            await state.clear()
            await callback.message.answer(
                "❌ Failed to save changes. Check the bot logs."
            )
            await callback.answer()
            return

        await state.clear()

        await callback.message.edit_text(
            "✅ <b>PLAYER REMOVED SUCCESSFULLY</b>\n\n"
            + _format_player_summary(mode, set_name, removed_player)
        )
        await callback.answer("Player removed.")
        return

    await callback.answer()


# =====================================================
# PLAYER QUERY (ID OR NAME)
# =====================================================

@router.message(RemovePlayerState.waiting_query)
async def remove_player_get_query(
    message: Message,
    state: FSMContext,
):
    if not message.from_user:
        return

    if not remove_player_context_allowed(message.chat.id, message.chat.type):
        await state.clear()
        return

    if not is_admin(message.from_user.id):
        await state.clear()
        return

    query = (message.text or "").strip()

    if not query or query.startswith("/"):
        await message.reply(
            "❌ Send a valid Player ID (e.g., <code>251</code>) "
            "or exact Player Name."
        )
        return

    details = await state.get_data()
    mode = details.get("mode")
    target_set = details.get("target_set")
    folder = add_player_mode_folder(mode)

    if not folder:
        await state.clear()
        await message.reply("❌ Auction mode was lost. Run /remove_pl again.")
        return

    matches, error = find_matching_players(folder, query, target_set=target_set)

    if error:
        await state.clear()
        await message.reply(f"❌ Could not search sets safely.\n\n{error}")
        return

    if not matches:
        await message.reply(
            f"❌ No player matching <code>{query}</code> found in "
            f"<b>{details.get('set_label') or mode.title()}</b>.\n"
            "Try another ID or exact name, or send /remove_pl to restart."
        )
        return

    if len(matches) > 1:
        found_lines = [
            f"• <b>{m['player'].get('name')}</b> "
            f"(ID: <code>{m['player'].get('id')}</code>) in <b>{m['set_name']}</b>"
            for m in matches[:10]
        ]
        await message.reply(
            f"⚠️ Found {len(matches)} matching players:\n\n"
            + "\n".join(found_lines)
            + "\n\nSend the exact <b>Player ID</b> to target a single player."
        )
        return

    match = matches[0]
    player = match["player"]
    pid = _normalize_player_id(player.get("id"))
    pname = str(player.get("name", "")).strip()

    await state.update_data(
        file_path=match["file_path"],
        set_name=match["set_name"],
        expected_id=pid,
        expected_name=pname,
    )
    await state.set_state(RemovePlayerState.confirming_remove)

    await message.answer(
        "⚠️ <b>CONFIRM PLAYER REMOVAL</b>\n\n"
        + _format_player_summary(mode, match["set_name"], player)
        + "\n\nRemove this player permanently from the JSON file?",
        reply_markup=remove_player_confirm_keyboard(),
    )
    
    
# =====================================================
# /SEARCH COMMAND (<name or id> <mega/legends>)
# =====================================================

@router.message(Command("search"))
async def search_player_command(
    message: Message,
    command: CommandObject,
):
    if not message.from_user:
        return

    if not search_context_allowed(message.chat.id, message.chat.type):
        await message.reply("❌ Use /search in private chat or the mods group.")
        return

    if not is_admin(message.from_user.id):
        await message.reply("❌ Only authorized bot admins can search players.")
        return

    raw_args = (command.args or "").strip()
    parts = raw_args.rsplit(maxsplit=1)

    if len(parts) != 2:
        await message.reply(
            "🔍 <b>SEARCH PLAYER</b>\n\n"
            "Syntax:\n"
            "<code>/search &lt;name or id&gt; &lt;mega/legends&gt;</code>\n\n"
            "Examples:\n"
            "• <code>/search 17 legends</code>\n"
            "• <code>/search dhoni legends</code> (min 4 letters for name)"
        )
        return

    query, raw_mode = parts[0].strip(), parts[1].strip()
    mode_label, matches, error = search_players_in_mode(query, raw_mode)

    if error:
        await message.reply(error)
        return

    if not matches:
        await message.reply(
            f"❌ No player found matching <code>{query}</code> in <b>{mode_label}</b>."
        )
        return

    if len(matches) == 1:
        only = matches[0]
        await message.reply(
            format_search_player_card(only["mode"], only["set_name"], only["player"])
        )
        return

    await message.reply(
        f"📋 Found {len(matches)} players matching {query}.\n"
        "Select a player:",
        reply_markup=search_results_keyboard(matches),
    )


# =====================================================
# SPECIFIC PLAYER LOOKUP COMMAND (/find_pl <mode> <id> [set])
# =====================================================

@router.message(Command("find_pl"))
async def find_specific_player_command(
    message: Message,
    command: CommandObject,
):
    if not message.from_user:
        return

    if not search_context_allowed(message.chat.id, message.chat.type):
        await message.reply("❌ Use /find_pl in private chat or the mods group.")
        return

    if not is_admin(message.from_user.id):
        await message.reply("❌ Only authorized bot admins can search players.")
        return

    tokens = (command.args or "").strip().split()
    if len(tokens) < 2:
        await message.reply(
            "🎯 <b>SPECIFIC PLAYER LOOKUP</b>\n\n"
            "Syntax:\n"
            "<code>/find_pl &lt;mega/legends&gt; &lt;id&gt; [set_name]</code>"
        )
        return

    mode_info = normalize_search_mode(tokens[0])
    if not mode_info:
        await message.reply("❌ Mode must be <code>mega</code> or <code>legends</code>.")
        return

    _, mode_code, _ = mode_info
    player_id = tokens[1]
    set_name = tokens[2] if len(tokens) >= 3 else None

    card = get_specific_player_card(mode_code, player_id, set_name=set_name)
    if not card:
        await message.reply(f"❌ Player ID <code>{player_id}</code> not found.")
        return

    await message.reply(card)

         

    

  
#===== GET CUSTOM EMOJI ID =====

@router.message(Command("getemoji"))
async def get_emoji_id(message: Message):
    if not message.reply_to_message:
        await message.reply(
            "❌ Reply to a message containing a custom emoji with:\n\n"
            "<code>/getemoji</code>",
            parse_mode="HTML"
        )
        return

    entities = message.reply_to_message.entities or []

    for entity in entities:
        if entity.type == "custom_emoji":
            await message.reply(
                f"✅ Custom Emoji ID:\n\n"
                f"<code>{entity.custom_emoji_id}</code>",
                parse_mode="HTML"
            )
            return

    await message.reply(
        "❌ No custom emoji found in the replied message."
    )

#===== HELP =====

@router.message(
    Command("help")
)
async def help_command(
    message: Message
):

    text = (
        "🏏 <b>IPL AUCTION BOT</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"

        "🎮 <b>AUCTION</b>\n"
        "/start — Choose Auction Type\n"
        "/create_auction — Create auction\n"
        "/load_set — Show available sets\n"
        "/load_set <code>SET_NAME</code> — Load player set\n"
        "/start_auction — Start auction\n"
        "/pause_auction — Pause auction\n"
        "/resume_auction — Resume auction\n"
        "/end_auction — End auction\n"
        "/restore <code>AUC-ID</code> — Restore auction\n\n"

        "💰 <b>BIDDING</b>\n"
        "/bid AMOUNT — Place a bid\n"
        "Example: /bid <code>2.50</code>\n\n"

        "👥 <b>TEAMS</b>\n"
        "/add_team — Add team\n"
        "/remove_team — Remove team\n"
        "/list_teams — List teams\n\n"

        "🏏 <b>SQUADS</b>\n"
        "/squad — View your squad\n"
        "/squads — View all squads\n\n"

        "📦 <b>PLAYER SETS</b>\n"
        "/sets — List player sets\n"
        "/load_set — Show available sets\n"
        "/load_set <code>SET_NAME</code> — Load a set\n\n"

        "📊 <b>RESULTS & STATS</b>\n"
        "/auc_status — View Sold, Unsold and Purse\n\n"

        "👑 <b>HOST</b>\n"
        "/changehost <code>@username</code> — Request host change\n\n"

        "⚙️ <b>OTHER</b>\n"
        "/ping — Check bot status\n"
        "/broadcast — Broadcast message\n"
        "/help — Show this help\n\n"

        "📋 <b>AUTO SQUAD LIMITS</b>\n"
        "Minimum : <b>18</b>\n"
        "Maximum : <b>25</b>\n"
        "Overseas : <b>8</b>\n\n"

        "━━━━━━━━━━━━━━━━━━━━"
    )

    try:

        await message.answer_photo(
            photo=HELP_CENTER_IMAGE_URL,
            caption=text
        )

    except Exception as e:

        print(
            "HELP IMAGE FAILED:",
            e
        )

        await message.reply(
            text=text
        )
