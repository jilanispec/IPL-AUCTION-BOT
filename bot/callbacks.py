# ====== IMPORTS ======

import os
import json
import time

from aiogram import Router, F
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    Message,
)

from config import (
    DATA_FOLDER,
    TOURNAMENTS_FILE,
    TOURSETS_FOLDER,
)

from auction.manager import (
    create_auction,
    get_auction,
    save_auction,
    set_chat_context,
    save_restore_snapshot,
    get_teams,
    format_search_player_card,
    search_context_allowed,
    get_specific_player_card,
    search_context_allowed,
    mini_team_selection_keyboard,
    select_mini_team_for_user,
)

from storage.json_manager import (
    load_json,
    save_json,
)

from bot.commands import TournamentSetLimitState

from utils.helpers import is_admin, is_group

from bot.keyboards import (
    auction_keyboard,
    group_start_keyboard,
)

from auction.timer import start_player_timer
    
    
#===== SET STATUS REFRESH =====

SET_STATUS_REFRESH_COOLDOWN = 10

SET_STATUS_LAST_REFRESH = {}

# ====== ROUTER ======

router = Router()

#===== SET BUTTON SLOWDOWN =====

SET_BUTTON_COOLDOWN = 3

_last_set_click = {}


def set_button_allowed(
    user_id: int
) -> bool:

    now = time.monotonic()

    last_click = _last_set_click.get(
        user_id,
        0
    )

    if now - last_click < SET_BUTTON_COOLDOWN:

        return False

    _last_set_click[user_id] = now

    return True
    
    

    
# ====== GROUP START → MEGA AUCTION ======

@router.callback_query(
    F.data == "start_mega_auction"
)
async def start_mega_auction(
    callback: CallbackQuery
):

    await callback.message.edit_caption(

        caption=
            "🏏 <b>IPL MEGA AUCTION</b>\n\n"
            "Ready to start a Mega Auction?\n\n"
            "👑 Claim the host position below.",

        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="👑 Claim Host",
                        callback_data="claim_host:mega"
                    )
                ],
                [
                    InlineKeyboardButton(
                        text="🔙 Back",
                        callback_data="group_start"
                    )
                ]
            ]
        )
    )

    await callback.answer()


# ====== GROUP START → LEGENDS AUCTION ======

@router.callback_query(
    F.data == "start_legends_auction"
)
async def start_legends_auction(
    callback: CallbackQuery
):

    await callback.message.edit_caption(

        caption=
            "👑 <b>IPL LEGENDS AUCTION</b>\n\n"
            "Ready to start a Legends Auction?\n\n"
            "👑 Claim the host position below.",

        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="👑 Claim Host",
                        callback_data="claim_host:legends"
                    )
                ],
                [
                    InlineKeyboardButton(
                        text="🔙 Back",
                        callback_data="group_start"
                    )
                ]
            ]
        )
    )

    await callback.answer()
    
# ====== GROUP START → MINI AUCTION 27 ======

@router.callback_query(
    F.data == "start_mini_auction"
)
async def start_mini_auction(
    callback: CallbackQuery
):
    await callback.message.edit_caption(
        caption=(
            "⚡ <b>IPL MINI AUCTION 27</b>\n\n"
            "Ready to start a Mini Auction 2027?\n\n"
            "👑 Claim the host position below."
        ),
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="👑 Claim Host",
                        callback_data="claim_host:mini"
                    )
                ],
                [
                    InlineKeyboardButton(
                        text="🔙 Back",
                        callback_data="group_start"
                    )
                ]
            ]
        )
    )

    await callback.answer()


# ====== CLAIM MINI AUCTION 27 HOST ======

@router.callback_query(
    F.data == "claim_host:mini"
)
async def claim_mini_host(
    callback: CallbackQuery
):
    chat_id = callback.message.chat.id
    user = callback.from_user

    set_chat_context(chat_id)

    auction = create_auction(
        chat_id=chat_id,
        host_id=user.id,
        host_username=user.username or user.first_name,
        auction_type="mini"
    )

    if auction == "already_exists":
        await callback.answer(
            "❌ An auction is already active in this group.",
            show_alert=True
        )
        return

    auction["auction_name"] = "Mini Auction 2027"
    save_auction(auction)

    text = (
        "⚡ <b>IPL MINI AUCTION 27</b>\n\n"
        "👑 <b>Host Claimed!</b>\n\n"
        f"🆔 Auction ID : <code>{auction['auction_id']}</code>\n"
        f"👑 Host : <b>{user.first_name}</b>\n\n"
        "📌 Status : Waiting\n\n"
        "All members select their team below this message."
    )

    keyboard = mini_team_selection_keyboard(chat_id)

    try:
        await callback.message.edit_caption(
            caption=text,
            reply_markup=keyboard
        )
    except Exception:
        await callback.message.answer(
            text=text,
            reply_markup=keyboard
        )

    await callback.answer(
        "👑 You are now the Mini Auction 27 host!"
    )


# ====== MINI AUCTION TEAM SELECTION BUTTON ======

@router.callback_query(
    F.data.startswith("minipick:")
)
async def mini_team_pick_callback(
    callback: CallbackQuery
):
    if not callback.message or not callback.from_user:
        await callback.answer()
        return

    chat_id = callback.message.chat.id
    user = callback.from_user
    team_code = callback.data.split(":", 1)[1].strip().upper()
    manager_label = f"@{user.username}" if user.username else user.first_name

    result = select_mini_team_for_user(
        chat_id=chat_id,
        user_id=user.id,
        username_or_name=manager_label,
        team_code=team_code,
    )

    if result == "no_auction":
        await callback.answer("❌ No active auction found.", show_alert=True)
        return

    if result == "auction_ended":
        await callback.answer("❌ This auction has already ended.", show_alert=True)
        return

    if result == "not_mini":
        await callback.answer("❌ This is not a Mini Auction.", show_alert=True)
        return

    if result == "invalid_team":
        await callback.answer("❌ Invalid team selection.", show_alert=True)
        return

    if result == "already_claimed":
        await callback.answer(
            f"❌ {team_code} is already selected.",
            show_alert=True
        )
        return

    if result == "already_has_team":
        await callback.answer(
            "❌ You have already selected a team.",
            show_alert=True
        )
        return

    if result == "save_error":
        await callback.answer("❌ Could not save team selection.", show_alert=True)
        return

    updated_keyboard = mini_team_selection_keyboard(chat_id)

    try:
        await callback.message.edit_reply_markup(
            reply_markup=updated_keyboard
        )
    except Exception as e:
        print("MINI TEAM KEYBOARD UPDATE ERROR:", repr(e))

    await callback.answer(
        f"✅ Selected {result['team_code']} (Purse: ₹{result['purse']:.2f} Cr)"
    )


# ====== MINI AUCTION NEXT BUTTON ======

@router.callback_query(
    F.data == "minipick_next"
)
async def mini_team_next_callback(
    callback: CallbackQuery
):
    if not callback.message or not callback.from_user:
        await callback.answer()
        return

    chat_id = callback.message.chat.id
    set_chat_context(chat_id)
    auction = get_auction(chat_id)

    if not auction:
        await callback.answer("❌ No active auction found.", show_alert=True)
        return

    if callback.from_user.id != auction.get("host_id") and not is_admin(callback.from_user.id):
        await callback.answer(
            "❌ Only the auction host can proceed to the next step.",
            show_alert=True
        )
        return

    teams = auction.get("teams", [])
    if not isinstance(teams, list) or len(teams) < 1:
        await callback.answer(
            "❌ At least 1 team must be selected before continuing.",
            show_alert=True
        )
        return

    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass

    selected_summary = ", ".join(
        f"<b>{t.get('name')}</b>" for t in teams if isinstance(t, dict)
    )

    await callback.message.answer(
        "✅ <b>Team Selection Complete!</b>\n\n"
        f"🏏 Selected Teams ({len(teams)}): {selected_summary}\n\n"
        "Host can now use:\n"
        "<code>/load_set</code> (to view sets)\n"
        "<code>/load_set SET_NAME</code> (to load a set)"
    )

    await callback.answer("✅ Proceeding to set selection.")


# ====== CLAIM LEGENDS HOST ======

@router.callback_query(
    F.data == "claim_host:legends"
)
async def claim_legends_host(
    callback: CallbackQuery
):

    chat_id = callback.message.chat.id
    user = callback.from_user

    set_chat_context(
        chat_id
    )

    auction = create_auction(
        chat_id=chat_id,
        host_id=user.id,
        host_username=user.username or user.first_name,
        auction_type="legends"
    )

    #===== ALREADY ACTIVE =====

    if auction == "already_exists":

        await callback.answer(
            "❌ An auction is already active in this group.",
            show_alert=True
        )

        return

    #===== HOST CLAIMED =====

    
    text = (
        "👑 <b>IPL LEGENDS AUCTION</b>\n\n"
        "👑 <b>Host Claimed!</b>\n\n"
        f"🆔 Auction ID : "
        f"<code>{auction['auction_id']}</code>\n"
        f"👑 Host : <b>{user.first_name}</b>\n\n"
        "📌 Status : Waiting\n\n"
        "Host can now use:\n"
        "<code>/add_team TEAM PURSE @MANAGER</code>\n"
        "<code>/load_set SET_NAME</code>"
    )
    
    await callback.message.edit_caption(
        caption=text
    )

    await callback.answer(
        "👑 You are now the Legends auction host!"
    )

#====== GROUP START → BACK ======

@router.callback_query(
    F.data == "start_mega_auction"
)
async def start_mega_auction(
    callback: CallbackQuery
):

    await callback.message.edit_caption(

        caption=
            "🏏 <b>IPL MEGA AUCTION</b>\n\n"
            "Ready to start a Mega Auction?\n\n"
            "👑 Claim the host position below.",

        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="👑 Claim Host",
                        callback_data="claim_host:mega"
                    )
                ],
                [
                    InlineKeyboardButton(
                        text="🔙 Back",
                        callback_data="group_start"
                    )
                ]
            ]
        )
    )

    await callback.answer()
    
# ====== GROUP START → BACK ======

@router.callback_query(
    F.data == "group_start"
)
async def group_start(
    callback: CallbackQuery
):

    await callback.message.edit_caption(

        caption=
            "🏏 <b>IPL AUCTION</b>\n\n"
            "Start an Auction\n\n"
            "Choose an auction type below.",

        reply_markup=group_start_keyboard
    )

    await callback.answer()


# ====== CLAIM HOST ======

@router.callback_query(
    F.data == "claim_host:mega"
)
async def claim_host(
    callback: CallbackQuery
):

    chat_id = callback.message.chat.id
    user = callback.from_user

    set_chat_context(chat_id)

    auction = create_auction(
        chat_id=chat_id,
        host_id=user.id,
        host_username=user.username or user.first_name,
        auction_type="mega"
    )

    # =========================
    # ALREADY ACTIVE
    # =========================

    if auction == "already_exists":

        await callback.answer(
            "❌ An auction is already active in this group.",
            show_alert=True
        )

        return

    # =========================
    # HOST CLAIMED
    # =========================

    text=(
        "🏏 <b>IPL MEGA AUCTION</b>\n\n"
        "👑 <b>Host Claimed!</b>\n\n"
        f"🆔 Auction ID : "
        f"<code>{auction['auction_id']}</code>\n"
        f"👑 Host : <b>{user.first_name}</b>\n\n"
        "📌 Status : Waiting\n\n"
        "Host can now use:\n"
        "<code>/add_team TEAM PURSE @MANAGER</code>\n"
        "<code>/load_set SET_NAME</code>"
    )
    
    await callback.message.edit_caption(
        caption=text
    )

    await callback.answer(
        "👑 You are now the auction host!"
    )



#===== CONFIRM END AUCTION =====

@router.callback_query(
    F.data == "confirm_end_auction"
)
async def confirm_end_auction(
    callback: CallbackQuery
):

    #===== GET GROUP =====

    chat_id = (
        callback.message.chat.id
    )

    set_chat_context(
        chat_id
    )

    auction = get_auction(
        chat_id
    )

    #===== NO AUCTION =====

    if not auction:

        await callback.answer(
            "❌ No active auction found.",
            show_alert=True
        )

        return

    #===== HOST / BOT OWNER CHECK =====

    if (
        callback.from_user.id
        != auction.get("host_id")
        and not is_admin(
            callback.from_user.id
        )
    ):

        await callback.answer(
            "❌ Only the auction host or bot owner can end the auction.",
            show_alert=True
        )

        

        return

    #===== ALREADY ENDED =====

    if auction.get(
        "status"
    ) in [
        "ENDED",
        "CANCELLED"
    ]:

        await callback.answer(
            "❌ This auction has already ended.",
            show_alert=True
        )

        return

    #===== SAVE FULL RESTORE SNAPSHOT FIRST =====

    restore_saved = save_restore_snapshot(
        auction
    )

    if not restore_saved:

        await callback.answer(
            "❌ Could not save restore data.",
            show_alert=True
        )

        return

    #===== END AUCTION =====

    auction["status"] = "ENDED"

    auction["current_player"] = None

    auction["current_bid"] = 0

    auction["leading_team"] = None

    auction["leading_manager_id"] = None

    auction["timer"] = 0

    auction["skip_votes"] = []

    auction["pending_bid"] = None

    save_auction(
        auction
    )

    #===== EDIT END MESSAGE =====

    await callback.message.edit_text(
        "🏁 <b>Auction Ended</b>\n\n"
        f"🆔 Auction ID : "
        f"<code>{auction['auction_id']}</code>\n\n"
        "✅ This auction room is now closed.\n\n"
        "♻️ Restore available for <b>2 hours</b> "
        "using the Auction ID.\n\n"
        "You can create a new auction."
    )

    await callback.answer(
        "🏁 Auction ended."
    )

# ====== CANCEL END AUCTION ======

@router.callback_query(
    F.data == "cancel_end_auction"
)
async def cancel_end_auction(
    callback: CallbackQuery
):

    try:

        await callback.message.delete()

    except Exception as e:

        print(
            "CANCEL END MESSAGE ERROR:",
            e
        )

    await callback.answer(
        "❌ End auction cancelled."
    )


# ====== SETS HOME ======

@router.callback_query(
    F.data == "sets_home"
)
async def sets_home(
    callback: CallbackQuery
):

    await callback.message.edit_caption(
        caption=(
            "🏏 <b>IPL AUCTION</b>\n\n"
            "Browse Available Player Sets\n\n"
            "Select an auction type below."
        ),
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="📣 MEGA AUCTION",
                        callback_data="mega_auction"
                    )
                ],
                [
                    InlineKeyboardButton(
                        text="🦁 LEGENDS AUCTION",
                        callback_data="legends_auction"
                    )
                ],
                [
                    InlineKeyboardButton(
                        text="⚡ MINI AUCTION 27",
                        callback_data="mini_auction"
                    )
                ]
            ]
        ),
        parse_mode="HTML"
    )

# ====== MEGA AUCTION SETS ======

@router.callback_query(
    F.data == "mega_auction"
)
async def mega_auction(
    callback: CallbackQuery
):

    buttons = [

        [
            InlineKeyboardButton(
                text="👑 Marquee",
                callback_data="set:marquee"
            )
        ],

        [
            InlineKeyboardButton(
                text="🎖️ Set 1",
                callback_data="set:set1"
            ),
            InlineKeyboardButton(
                text="🏅 Set 2",
                callback_data="set:set2"
            )
        ],

        [
            InlineKeyboardButton(
                text="🥇 Set 3",
                callback_data="set:set3"
            ),
            InlineKeyboardButton(
                text="🎗️ Set 4",
                callback_data="set:set4"
            )
        ],

        [
            InlineKeyboardButton(
                text="🏏 Batters",
                callback_data="set:batters"
            ),
            InlineKeyboardButton(
                text="🔥 All Rounders",
                callback_data="set:allrounders"
            )
        ],

        [
            InlineKeyboardButton(
                text="🥎 Fast Bowlers",
                callback_data="set:fastbowlers"
            ),
            InlineKeyboardButton(
                text="🎩 Spinners",
                callback_data="set:spinners"
            )
        ],

        [
            InlineKeyboardButton(
                text="🔓 UC Batters",
                callback_data="set:uncapped_batters"
            ),
            InlineKeyboardButton(
                text="🔓 UC All Rounders",
                callback_data="set:uncapped_allrounders"
            )
        ],

        [
            InlineKeyboardButton(
                text="🔓 UC Fast Bowlers",
                callback_data="set:uncapped_fastbowlers"
            ),
            InlineKeyboardButton(
                text="🔓 UC Spinners",
                callback_data="set:uncapped_spinners"
            )
        ],

        [
            InlineKeyboardButton(
                text="🧤 Wicketkeepers",
                callback_data="set:wicketkeepers"
            )
        ],

        [
            InlineKeyboardButton(
                text="🔙 Back",
                callback_data="sets_home"
            )
        ]

    ]

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=buttons
    )

    text = (
        "🏏 <b>IPL MEGA AUCTION</b>\n\n"
        "Browse Available Player Sets\n\n"
        "Select a player set below."
    )

    await callback.message.edit_caption(
        caption=text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )

    await callback.answer()

# ====== LEGENDS AUCTION SETS ======

@router.callback_query(
    F.data == "legends_auction"
)
async def legends_auction(
    callback: CallbackQuery
):

    buttons = [

        [
            InlineKeyboardButton(
                text="👑 Marquee 1",
                callback_data="legends_set:marquee1"
            ),
            InlineKeyboardButton(
                text="👑 Marquee 2",
                callback_data="legends_set:marquee2"
            )
        ],

        [
            InlineKeyboardButton(
                text="🏏 IND Batters 1",
                callback_data="legends_set:indbatter1"
            ),
            InlineKeyboardButton(
                text="🏏 IND Batters 2",
                callback_data="legends_set:indbatter2"
            )
        ],

        [
            InlineKeyboardButton(
                text="🏏 IND Pace All-Rounder",
                callback_data="legends_set:indpacealr"
            )
        ],

        [
            InlineKeyboardButton(
                text="🥎 IND Pacers 1",
                callback_data="legends_set:indpacer1"
            ),
            InlineKeyboardButton(
                text="🥎 IND Pacers 2",
                callback_data="legends_set:indpacers2"
            )
        ],

        [
            InlineKeyboardButton(
                text="🎩 IND Spinners 1",
                callback_data="legends_set:indspin1"
            ),
            InlineKeyboardButton(
                text="🎩 IND Spinners 2",
                callback_data="legends_set:indspin2"
            )
        ],

        [
            InlineKeyboardButton(
                text="🔥 IND Spin All-Rounder",
                callback_data="legends_set:indspinalr"
            ),
            InlineKeyboardButton(
                text="🧤 IND WK",
                callback_data="legends_set:indwk"
            )
        ],

        [
            InlineKeyboardButton(
                text="🏏 Overseas Batters 1",
                callback_data="legends_set:obatter1"
            ),
            InlineKeyboardButton(
                text="🏏 Overseas Batters 2",
                callback_data="legends_set:obatter2"
            )
        ],

        [
            InlineKeyboardButton(
                text="🔥 Overseas Pace AR 1",
                callback_data="legends_set:opacealr1"
            ),
            InlineKeyboardButton(
                text="🔥 Overseas Pace AR 2",
                callback_data="legends_set:opacealr2"
            )
        ],

        [
            InlineKeyboardButton(
                text="🥎 Overseas Pacers 1",
                callback_data="legends_set:opacers1"
            ),
            InlineKeyboardButton(
                text="🥎 Overseas Pacers 2",
                callback_data="legends_set:opacers2"
            )
        ],

        [
            InlineKeyboardButton(
                text="🎩 Overseas Spin",
                callback_data="legends_set:ospin"
            ),
            InlineKeyboardButton(
                text="🔥 Overseas Spin AR",
                callback_data="legends_set:ospinallr"
            )
        ],

        [
            InlineKeyboardButton(
                text="🧤 Overseas WK",
                callback_data="legends_set:owk"
            )
        ],

        [
            InlineKeyboardButton(
                text="🔙 Back",
                callback_data="sets_home"
            )
        ]
    ]

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=buttons
    )

    text= (
        "🦁 <b>IPL LEGENDS AUCTION</b>\n\n"
        "Browse Available Legends Player Sets\n\n"
        "Select a player set below."
        
    )
    
    await callback.message.edit_caption(
        caption=text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )

    await callback.answer()


# ====== MINI AUCTION 27 SETS ======

@router.callback_query(
    F.data == "mini_auction"
)
async def mini_auction(
    callback: CallbackQuery
):

    mini_folder = os.path.join(
        DATA_FOLDER,
        "mini_auction_sets",
        "players_sets"
    )

    set_names = []
    if os.path.isdir(mini_folder):
        set_names = sorted(
            [
                os.path.splitext(filename)[0]
                for filename in os.listdir(mini_folder)
                if filename.lower().endswith(".json")
                and os.path.isfile(os.path.join(mini_folder, filename))
            ],
            key=str.casefold
        )

    if not set_names:
        await callback.answer(
            "❌ No Mini Auction 27 sets found.",
            show_alert=True
        )
        return

    buttons = []
    row = []

    for set_name in set_names:
        label = set_name.replace("_", " ").title()
        row.append(
            InlineKeyboardButton(
                text=f"📦 {label}",
                callback_data=f"mini_set:{set_name}"
            )
        )
        if len(row) == 2:
            buttons.append(row)
            row = []

    if row:
        buttons.append(row)

    buttons.append([
        InlineKeyboardButton(
            text="🔙 Back",
            callback_data="sets_home"
        )
    ])

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=buttons
    )

    text = (
        "⚡ <b>IPL MINI AUCTION 27</b>\n\n"
        "Browse Available Mini Auction Player Sets\n\n"
        "Select a player set below."
    )

    await callback.message.edit_caption(
        caption=text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )

    await callback.answer()


#===== MINI PLAYER SET =====

@router.callback_query(
    F.data.startswith("mini_set:")
)
async def mini_player_set(
    callback: CallbackQuery
):

    #===== SLOWDOWN CHECK =====

    if not set_button_allowed(
        callback.from_user.id
    ):

        await callback.answer(
            "⚠️ Please slow down."
        )

        return

    #===== GET SET NAME =====

    set_name = callback.data.split(
        ":",
        1
    )[1]

    await show_player_page(
        callback,
        set_name,
        0,
        "mini_auction_sets"
    )
    

#===== AUCTION STATUS MENU =====

@router.callback_query(
    F.data == "auc_sold_list"
)
async def auc_sold_list(
    callback: CallbackQuery
):

    auction = get_auction(
        callback.message.chat.id
    )

    if not auction:

        await callback.answer(
            "❌ No auction room exists.",
            show_alert=True
        )

        return

    sold_players = auction.get(
        "sold_players",
        []
    )

    if not isinstance(
        sold_players,
        list
    ):

        sold_players = []

    #===== BUILD SOLD LIST =====

    if not sold_players:

        text = (
            "🔨 <b>SOLD PLAYERS</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            "❌ No players sold yet."
        )

    else:

        text = (
            "🔨 <b>SOLD PLAYERS</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
        )

        for index, player in enumerate(
            sold_players,
            start=1
        ):

            name = player.get(
                "name",
                "Unknown"
            )

            team = player.get(
                "team",
                "Unknown"
            )

            price = player.get(
                "price",
                0
            )

            try:

                price = float(price)

            except (
                TypeError,
                ValueError
            ):

                price = 0

            text += (
                f"{index}. <b>{name}</b>\n"
                f"   🏏 Team : <b>{team}</b>\n"
                f"   💰 Price : <b>₹{price:.2f} Cr</b>\n\n"
            )

    #===== BUTTONS =====

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[

            [
                InlineKeyboardButton(
                    text="🔙 Back",
                    callback_data="auc_status_menu"
                ),
                InlineKeyboardButton(
                    text="Page 1/1",
                    callback_data="auc_no_action"
                ),
                InlineKeyboardButton(
                    text="Next ➡️",
                    callback_data="auc_no_action"
                )
            ],

            [
                InlineKeyboardButton(
                    text="🔙 Back to Menu 🔙",
                    callback_data="auc_status_menu"
                )
            ]

        ]
    )

    await callback.message.edit_caption(
        caption=text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )

    await callback.answer()


#===== UNSOLD LIST =====

@router.callback_query(
    F.data == "auc_unsold_list"
)
async def auc_unsold_list(
    callback: CallbackQuery
):

    auction = get_auction(
        callback.message.chat.id
    )

    if not auction:

        await callback.answer(
            "❌ No auction room exists.",
            show_alert=True
        )

        return

    unsold_players = auction.get(
        "unsold_players",
        []
    )

    if not isinstance(
        unsold_players,
        list
    ):

        unsold_players = []

    #===== BUILD UNSOLD LIST =====

    if not unsold_players:

        text = (
            "❌ <b>UNSOLD PLAYERS</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            "No players are unsold yet."
        )

    else:

        text = (
            "❌ <b>UNSOLD PLAYERS</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
        )

        for index, player in enumerate(
            unsold_players,
            start=1
        ):

            if isinstance(
                player,
                dict
            ):

                name = player.get(
                    "name",
                    "Unknown"
                )

            else:

                name = str(
                    player
                )

            text += (
                f"{index}. <b>{name}</b>\n\n"
            )

    #===== BUTTONS =====

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[

            [
                InlineKeyboardButton(
                    text="🔙 Back",
                    callback_data="auc_status_menu"
                ),
                InlineKeyboardButton(
                    text="Page 1/1",
                    callback_data="auc_no_action"
                ),
                InlineKeyboardButton(
                    text="Next ➡️",
                    callback_data="auc_no_action"
                )
            ],

            [
                InlineKeyboardButton(
                    text="🔙 Back to Menu 🔙",
                    callback_data="auc_status_menu"
                )
            ]

        ]
    )

    await callback.message.edit_caption(
        caption=text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )

    await callback.answer()


#===== PURSE OF ALL TEAMS =====

@router.callback_query(
    F.data == "auc_purse_list"
)
async def auc_purse_list(
    callback: CallbackQuery
):

    auction = get_auction(
        callback.message.chat.id
    )

    if not auction:

        await callback.answer(
            "❌ No auction room exists.",
            show_alert=True
        )

        return

    teams = auction.get(
        "teams",
        []
    )

    if not isinstance(
        teams,
        list
    ):

        teams = []

    #===== BUILD PURSE LIST =====

    if not teams:

        text = (
            "💰 <b>TEAM PURSE</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            "❌ No teams registered."
        )

    else:

        text = (
            "💰 <b>PURSE OF ALL TEAMS</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
        )

        for team in teams:

            name = team.get(
                "name",
                "Unknown"
            )

            purse = team.get(
                "purse",
                0
            )

            try:

                purse = float(
                    purse
                )

            except (
                TypeError,
                ValueError
            ):

                purse = 0

            text += (
                f"🏏 <b>{name}</b>\n"
                f"   💰 Purse : <b>₹{purse:.2f} Cr</b>\n\n"
            )

    #===== BUTTONS =====

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[

            [
                InlineKeyboardButton(
                    text="🔙 Back",
                    callback_data="auc_status_menu"
                ),
                InlineKeyboardButton(
                    text="Page 1/1",
                    callback_data="auc_no_action"
                ),
                InlineKeyboardButton(
                    text="Next ➡️",
                    callback_data="auc_no_action"
                )
            ],

            [
                InlineKeyboardButton(
                    text="🔙 Back to Menu 🔙",
                    callback_data="auc_status_menu"
                )
            ]

        ]
    )

    await callback.message.edit_caption(
        caption=text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )

    await callback.answer()


#===== AUCTION STATUS MENU =====

@router.callback_query(
    F.data == "auc_status_menu"
)
async def auc_status_menu(
    callback: CallbackQuery
):

    auction = get_auction(
        callback.message.chat.id
    )

    if not auction:

        await callback.answer(
            "❌ No auction room exists.",
            show_alert=True
        )

        return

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

    #===== SOLD / UNSOLD COUNT =====

    sold_players = auction.get(
        "sold_players",
        []
    )

    unsold_players = auction.get(
        "unsold_players",
        []
    )

    if not isinstance(
        sold_players,
        list
    ):

        sold_players = []

    if not isinstance(
        unsold_players,
        list
    ):

        unsold_players = []

    sold_count = len(
        sold_players
    )

    unsold_count = len(
        unsold_players
    )

    #===== TEXT =====

    text = (
        "📊 <b>AUCTION STATUS</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"

        f"🆔 Auc ID: "
        f"<code>{auction_id}</code>\n"

        f"🏏 Mode: <b>{mode}</b>\n\n"

        f"{status_text}\n\n"

        f"💰 Players Sold: "
        f"<b>{sold_count}</b>\n"

        f"❌ Unsold: "
        f"<b>{unsold_count}</b>\n\n"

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

    await callback.message.edit_caption(
        caption=text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )

    await callback.answer()


#===== SET STATUS =====

SET_STATUS_REFRESH_COOLDOWN = 10

SET_STATUS_LAST_REFRESH = {}


#===== BUILD SET STATUS =====

def build_set_status(
    auction,
    page=0
):

    current_set = str(
        auction.get(
            "current_set",
            auction.get(
                "loaded_set",
                "-"
            )
        )
    ).strip()

    #===== CURRENT PLAYER =====

    current_player = auction.get(
        "current_player"
    )

    current_player_id = None

    if isinstance(current_player, dict):
        current_player_id = current_player.get("id")

    #===== SOLD / UNSOLD =====

    sold_ids = set()
    unsold_ids = set()

    for player in auction.get("sold_players", []):
        if isinstance(player, dict):
            player_id = player.get("id")
            if player_id is not None:
                sold_ids.add(player_id)

    for player in auction.get("unsold_players", []):
        if isinstance(player, dict):
            player_id = player.get("id")
            if player_id is not None:
                unsold_ids.add(player_id)

    #===== CURRENT SET PLAYERS =====

    players = auction.get(
        "current_set_players",
        []
    )

    if not isinstance(players, list):
        players = []

    set_players = []

    for player in players:
        if not isinstance(player, dict):
            continue

        player_set = str(
            player.get("_auction_set", "")
        ).strip()

        if player_set.lower() == current_set.lower():
            set_players.append(player)

    #===== PAGINATION =====

    per_page = 15
    total_players = len(set_players)

    total_pages = max(
        1,
        (total_players + per_page - 1) // per_page
    )

    page = max(
        0,
        min(page, total_pages - 1)
    )

    start = page * per_page

    page_players = set_players[
        start:start + per_page
    ]

    #===== BUILD TEXT =====

    text = (
        "📦 <b>SET STATUS</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📦 Current Set: <b>{current_set.upper()}</b>\n"
        f"📄 Page: <b>{page + 1}/{total_pages}</b>\n\n"
    )

    if not page_players:
        text += "❌ No players found for this set.\n"

    else:
        for index, player in enumerate(
            page_players,
            start=start + 1
        ):

            name = player.get(
                "name",
                "Unknown"
            )

            player_id = player.get("id")

            if player_id in sold_ids:
                icon = "✅"
            elif player_id in unsold_ids:
                icon = "❌"
            elif (
                current_player_id is not None
                and player_id == current_player_id
            ):
                icon = "🔨"
            else:
                icon = "⏳"

            text += (
                f"{index}. <b>{name}</b> {icon}\n"
            )

    text += (
        "\n━━━━━━━━━━━━━━━━━━━━\n"
        "✅ Sold   ❌ Unsold\n"
        "🔨 Current   ⏳ Pending"
    )

    #===== NAVIGATION BUTTONS =====

    navigation = []

    if page > 0:
        navigation.append(
            InlineKeyboardButton(
                text="⬅️ Previous",
                callback_data=f"auc_set_page:{page - 1}"
            )
        )

    navigation.append(
        InlineKeyboardButton(
            text=f"{page + 1}/{total_pages}",
            callback_data="auc_no_action"
        )
    )

    if page < total_pages - 1:
        navigation.append(
            InlineKeyboardButton(
                text="Next ➡️",
                callback_data=f"auc_set_page:{page + 1}"
            )
        )

    keyboard_rows = [navigation]

    keyboard_rows.append([
        InlineKeyboardButton(
            text="🔄 Refresh",
            callback_data=f"auc_set_refresh:{page}"
        )
    ])

    keyboard_rows.append([
        InlineKeyboardButton(
            text="🔙 Back",
            callback_data="auc_status_menu"
        )
    ])

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=keyboard_rows
    )

    return text, keyboard


#===== SET STATUS BUTTON =====

@router.callback_query(
    F.data == "auc_set_status"
)
async def auc_set_status(
    callback: CallbackQuery
):

    auction = get_auction(
        callback.message.chat.id
    )

    if not auction:
        await callback.answer(
            "❌ No auction found.",
            show_alert=True
        )
        return

    text, keyboard = build_set_status(
        auction
    )

    try:
        await callback.message.edit_caption(
            caption=text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )

    except Exception as e:

        error_text = str(e).lower()

        if "message is not modified" in error_text:
            await callback.answer()
            return

        print(
            "SET STATUS EDIT ERROR:",
            repr(e)
        )

        await callback.answer(
            "❌ Unable to open Set Status.",
            show_alert=True
        )
        return

    await callback.answer()


#===== SET STATUS PAGE NAVIGATION =====

@router.callback_query(
    F.data.startswith("auc_set_page:")
)
async def auc_set_page(
    callback: CallbackQuery
):

    chat_id = callback.message.chat.id

    try:
        page = int(
            callback.data.split(":")[1]
        )
    except (ValueError, IndexError):
        await callback.answer(
            "❌ Invalid page.",
            show_alert=True
        )
        return

    auction = get_auction(chat_id)

    if not auction:
        await callback.answer(
            "❌ No auction found.",
            show_alert=True
        )
        return

    text, keyboard = build_set_status(
        auction,
        page
    )

    try:
        await callback.message.edit_caption(
            caption=text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )

    except Exception as e:

        if "message is not modified" not in str(e).lower():
            print(
                "SET STATUS PAGE ERROR:",
                repr(e)
            )

            await callback.answer(
                "❌ Unable to change page.",
                show_alert=True
            )
            return

    await callback.answer()


#===== SET STATUS REFRESH =====

@router.callback_query(
    F.data.startswith("auc_set_refresh")
)
async def auc_set_refresh(
    callback: CallbackQuery
):

    chat_id = callback.message.chat.id

    #===== READ PAGE =====

    try:
        page = int(
            callback.data.split(":")[1]
        )
    except (ValueError, IndexError):
        page = 0

    #===== REFRESH COOLDOWN =====

    now = time.time()

    last_refresh = SET_STATUS_LAST_REFRESH.get(
        chat_id,
        0
    )

    if (
        now - last_refresh
        < SET_STATUS_REFRESH_COOLDOWN
    ):
        await callback.answer(
            "⏳ Please wait.",
            show_alert=True
        )
        return

    SET_STATUS_LAST_REFRESH[chat_id] = now

    #===== GET AUCTION =====

    auction = get_auction(chat_id)

    if not auction:
        await callback.answer(
            "❌ No auction found.",
            show_alert=True
        )
        return

    #===== BUILD UPDATED STATUS =====

    text, keyboard = build_set_status(
        auction,
        page
    )

    #===== UPDATE MESSAGE =====

    try:
        await callback.message.edit_caption(
            caption=text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )

    except Exception as e:

        if "message is not modified" in str(e).lower():
            await callback.answer(
                "🔄 Already up to date."
            )
            return

        print(
            "SET STATUS REFRESH ERROR:",
            repr(e)
        )

        await callback.answer(
            "❌ Unable to refresh.",
            show_alert=True
        )
        return

    await callback.answer(
        "🔄 Refreshed."
    )


#===== DISABLED PAGE BUTTON =====

@router.callback_query(
    F.data == "auc_no_action"
)
async def auc_no_action(
    callback: CallbackQuery
):

    await callback.answer(
        "📄 Page indicator."
    )

    
# ====== PLAYER SET ======

@router.callback_query(
    F.data.startswith("set:")
)
async def player_set(
    callback: CallbackQuery
):

    #===== SLOWDOWN CHECK =====

    if not set_button_allowed(
        callback.from_user.id
    ):

        await callback.answer(
            "⚠️ Please slow down."
        )

        return

    #===== GET SET NAME =====

    set_name = callback.data.split(
        ":",
        1
    )[1]

    await show_player_page(
        callback,
        set_name,
        0
    )
    
#===== LEGENDS PLAYER SET =====

@router.callback_query(
    F.data.startswith("legends_set:")
)
async def legends_player_set(
    callback: CallbackQuery
):

    #===== SLOWDOWN CHECK =====

    if not set_button_allowed(
        callback.from_user.id
    ):

        await callback.answer(
            "⚠️ Please slow down."
        )

        return

    #===== GET SET NAME =====

    set_name = callback.data.split(
        ":",
        1
    )[1]

    await show_player_page(
        callback,
        set_name,
        0,
        "legends_auction_sets"
    )    
    




#===== ALL SQUADS CALLBACK =====

@router.callback_query(
    F.data == "squads"
)
async def view_all_squads_callback(
    callback: CallbackQuery
):

    chat_id = callback.message.chat.id

    set_chat_context(
        chat_id
    )

    teams = get_teams()

    if not teams:

        await callback.answer(
            "❌ No teams have been added yet.",
            show_alert=True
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

    try:

        await callback.message.edit_caption(
            caption=(
                "🏆 <b>AUCTION SQUADS</b>\n\n"
                "Select a team to view its squad:"
            ),
            reply_markup=keyboard
        )

    except Exception as e:

        print(
            "SQUADS CALLBACK CAPTION ERROR:",
            e
        )

        await callback.answer(
            "❌ Could not update squads.",
            show_alert=True
        )

        return

    await callback.answer()
    
    
    
#===== SHOW PLAYER PAGE =====

async def show_player_page(
    callback: CallbackQuery,
    set_name: str,
    page: int,
    auction_folder: str = "mega_auction_sets"
):

    #===== SELECT FOLDER =====

    folder = os.path.join(
        DATA_FOLDER,
        auction_folder,
        "players_sets"
    )

    file_path = os.path.join(
        folder,
        f"{set_name}.json"
    )

    #===== CHECK FILE =====

    if not os.path.exists(file_path):

        print(
            "PLAYER SET NOT FOUND:",
            file_path
        )

        await callback.answer(
            "❌ Player set not found.",
            show_alert=True
        )

        return

    #===== LOAD PLAYERS =====

    try:

        with open(
            file_path,
            "r",
            encoding="utf-8"
        ) as file:

            players = json.load(file)

    except Exception as e:

        print(
            "PLAYER SET JSON ERROR:",
            repr(e)
        )

        await callback.answer(
            "❌ Could not load this player set.",
            show_alert=True
        )

        return

    #===== CHECK FORMAT =====

    if not isinstance(players, list):

        print(
            "PLAYER SET IS NOT A LIST:",
            set_name
        )

        await callback.answer(
            "❌ Invalid player set format.",
            show_alert=True
        )

        return

    #===== PAGE CALCULATION =====

    per_page = 20

    total_players = len(players)

    total_pages = max(
        1,
        (total_players + per_page - 1)
        // per_page
    )

    page = max(
        0,
        min(
            page,
            total_pages - 1
        )
    )

    start = page * per_page

    end = start + per_page

    page_players = players[start:end]

    #===== AUCTION TYPE =====

    if auction_folder == "legends_auction_sets":

        auction_type = "legends"
        back_callback = "legends_auction"

    elif auction_folder == "mini_auction_sets":

        auction_type = "mini"
        back_callback = "mini_auction"

    else:

        auction_type = "mega"
        back_callback = "mega_auction"

    #===== TEXT =====

    text = (
        f"🏏 <b>{set_name.replace('_', ' ').title()}</b>\n\n"
        "<b>SI | PLAYER NAME | BASE PRICE</b>\n\n"
    )

    #===== PLAYER ROWS =====

    for index, player in enumerate(
        page_players,
        start=start + 1
    ):

        try:

            player_id = player.get(
                "id",
                "-"
            )

            name = str(
                player.get(
                    "name",
                    "Unknown"
                )
            )

            price = player.get(
                "base_price",
                0
            )

            try:

                price = float(price)

            except (
                TypeError,
                ValueError
            ):

                print(
                    "INVALID PRICE:",
                    set_name,
                    name,
                    repr(price)
                )

                price = 0.0

            if player.get(
                "overseas",
                False
            ):

                name += " [OS]"

            text += (
                f"{index} | "
                f"<b><i>{name}</i></b> "
                f"[<code>{player_id}</code>] | "
                f"<b>₹{price:.2f} Cr</b>\n\n"
            )

        except Exception as e:

            print(
                "PLAYER ROW ERROR:",
                set_name,
                index,
                repr(e)
            )

    #===== TOTAL =====

    text += (
        f"\n<b>Total Players: "
        f"{total_players}</b>"
    )

    #===== NAVIGATION =====

    navigation = []

    #===== PREVIOUS =====

    if page > 0:

        navigation.append(
            InlineKeyboardButton(
                text="⬅️ Previous",
                callback_data=(
                    f"players:"
                    f"{auction_type}:"
                    f"{set_name}:"
                    f"{page - 1}"
                )
            )
        )

    #===== PAGE NUMBER =====

    navigation.append(
        InlineKeyboardButton(
            text=(
                f"Page "
                f"{page + 1}/"
                f"{total_pages}"
            ),
            callback_data="page_info"
        )
    )

    #===== NEXT =====

    if page < total_pages - 1:

        navigation.append(
            InlineKeyboardButton(
                text="Next ➡️",
                callback_data=(
                    f"players:"
                    f"{auction_type}:"
                    f"{set_name}:"
                    f"{page + 1}"
                )
            )
        )

    #===== KEYBOARD =====

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            navigation,
            [
                InlineKeyboardButton(
                    text="🔙 Back to Sets",
                    callback_data=back_callback
                )
            ]
        ]
    )

    #===== DISPLAY =====

    try:

        await callback.message.edit_caption(
            caption=text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )

        await callback.answer()

    except Exception as e:

        print(
            "PLAYER PAGE DISPLAY ERROR:",
            repr(e)
        )

        await callback.answer()


#===== PLAYER PAGE CALLBACK =====

@router.callback_query(
    F.data.startswith("players:")
)
async def player_page(
    callback: CallbackQuery
):

    #===== SLOWDOWN CHECK =====

    if not set_button_allowed(
        callback.from_user.id
    ):

        await callback.answer(
            "⚠️ Please slow down."
        )

        return

    #===== READ CALLBACK =====

    parts = callback.data.split(":")

    if len(parts) != 4:

        await callback.answer(
            "❌ Invalid page.",
            show_alert=True
        )

        return

    #===== AUCTION TYPE =====

    auction_type = parts[1]

    #===== SET NAME =====

    set_name = parts[2]

    #===== PAGE =====

    try:

        page = int(parts[3])

    except ValueError:

        await callback.answer(
            "❌ Invalid page.",
            show_alert=True
        )

        return

    #===== SELECT FOLDER =====

    if auction_type == "legends":

        auction_folder = "legends_auction_sets"

    elif auction_type == "mini":

        auction_folder = "mini_auction_sets"

    elif auction_type == "mega":

        auction_folder = "mega_auction_sets"

    else:

        await callback.answer(
            "❌ Invalid auction type.",
            show_alert=True
        )

        return

    #===== SHOW REQUESTED PAGE =====

    await show_player_page(
        callback,
        set_name,
        page,
        auction_folder
    )

#===== PLAYER PAGE CALLBACK =====

@router.callback_query(
    F.data.startswith("players:")
)
async def player_page(
    callback: CallbackQuery
):

    #===== SLOWDOWN CHECK =====

    if not set_button_allowed(
        callback.from_user.id
    ):

        await callback.answer(
            "⚠️ Please slow down."
        )

        return

    #===== READ CALLBACK =====

    parts = callback.data.split(":")

    # Expected:
    # players:mega:set_name:1
    # players:legends:set_name:1

    if len(parts) != 4:

        await callback.answer(
            "❌ Invalid page.",
            show_alert=True
        )

        return

    #===== AUCTION TYPE =====

    auction_type = parts[1]

    #===== SET NAME =====

    set_name = parts[2]

    #===== PAGE =====

    try:

        page = int(parts[3])

    except ValueError:

        await callback.answer(
            "❌ Invalid page.",
            show_alert=True
        )

        return

    #===== SELECT FOLDER =====

    if auction_type == "legends":

        auction_folder = "legends_auction_sets"

    elif auction_type == "mega":

        auction_folder = "mega_auction_sets"

    else:

        await callback.answer(
            "❌ Invalid auction type.",
            show_alert=True
        )

        return

    #===== SHOW REQUESTED PAGE =====

    await show_player_page(
        callback,
        set_name,
        page,
        auction_folder
    )

#===== AUCTION POOL CALLBACK =====

@router.callback_query(F.data.startswith("aucpool:"))
async def auction_pool_callback(callback: CallbackQuery):

    #===== COOLDOWN =====

    user_id = callback.from_user.id
    current_time = time.time()

    last_time = AUCPOOL_COOLDOWNS.get(user_id, 0)

    if current_time - last_time < AUCPOOL_COOLDOWN:

        await callback.answer(
            "⏳ Please wait a moment...",
            show_alert=False
        )
        return

    AUCPOOL_COOLDOWNS[user_id] = current_time

    action = callback.data.split(":", 1)[1]

    #===== NO OPERATION =====

    if action == "noop":

        await callback.answer()
        return

    #===== PAGE INDICATOR =====

    if action == "page":

        await callback.answer(
            "📄 Use the arrows to change page.",
            show_alert=False
        )
        return

    #===== LOAD TOURNAMENT =====

    tournaments = load_json(TOURNAMENTS_FILE)

    tournament = None

    for item in tournaments:

        if (
            item.get("chat_id") == callback.message.chat.id
            and item.get("status")
            not in ("ENDED", "CANCELLED")
        ):
            tournament = item
            break

    if not tournament:

        await callback.answer(
            "❌ Tournament no longer exists.",
            show_alert=True
        )
        return

    #===== REFRESH =====

    if action == "refresh":

        current_page = 0

        text, keyboard = build_auction_pool_page(
            tournament,
            current_page
        )

        try:
            await callback.message.edit_text(
                text,
                reply_markup=keyboard
            )
        except Exception:
            pass

        await callback.answer(
            "🔄 Pool refreshed.",
            show_alert=False
        )
        return

    #===== PAGE NUMBER =====

    try:
        page = int(action)

    except (ValueError, TypeError):

        await callback.answer(
            "❌ Invalid page.",
            show_alert=False
        )
        return

    #===== BUILD PAGE =====

    text, keyboard = build_auction_pool_page(
        tournament,
        page
    )

    #===== EDIT SAME MESSAGE =====

    try:

        await callback.message.edit_text(
            text,
            reply_markup=keyboard
        )

    except Exception as e:

        if "message is not modified" not in str(e).lower():

            await callback.answer(
                "❌ Unable to update pool.",
                show_alert=False
            )
            return

    await callback.answer()
    
    
#===== NO PROFILE =====

@router.callback_query(F.data == "aucpool:no_profile")
async def aucpool_no_profile(callback: CallbackQuery):

    await callback.answer(
        "ℹ️ This user doesn't have a public Telegram username.",
        show_alert=True
    )
    
    
    
#===== END TOURNAMENT CALLBACK =====

@router.callback_query(F.data.startswith("endtour:"))
async def end_tournament_callback(callback: CallbackQuery):
    parts = callback.data.split(":")

    if len(parts) != 3:
        await callback.answer("❌ Invalid request.", show_alert=True)
        return

    action = parts[1]
    tournament_code = parts[2]

    tournaments = load_json(TOURNAMENTS_FILE)

    tournament = None
    tournament_index = None

    for index, item in enumerate(tournaments):
        if item.get("code") == tournament_code:
            tournament = item
            tournament_index = index
            break

    if not tournament:
        await callback.answer(
            "❌ Tournament not found.",
            show_alert=True
        )
        return

    # Host only
    if tournament.get("host_id") != callback.from_user.id:
        await callback.answer(
            "❌ Only the Tournament Host can do this.",
            show_alert=True
        )
        return

    # Cancel confirmation
    if action == "cancel":
        await callback.message.edit_text(
            "❎ <b>Tournament ending cancelled.</b>\n\n"
            f"🏆 {tournament['name']}"
        )
        await callback.answer()
        return

    # Confirm ending
    if action == "confirm":

        if tournament.get("status") != "REGISTRATION_ENDED":
            await callback.answer(
                "❌ Tournament is no longer ready to end.",
                show_alert=True
            )
            return

        tournament["status"] = "ENDED"

        tournaments[tournament_index] = tournament
        save_json(TOURNAMENTS_FILE, tournaments)

        await callback.message.edit_text(
            "🔒 <b>TOURNAMENT ENDED</b>\n\n"
            f"🏆 Tournament : <b>{tournament['name']}</b>\n"
            f"🔑 Code : <code>{tournament['code']}</code>\n"
            f"👥 Players : <b>{len(tournament.get('players', []))}</b>\n\n"
            "📦 Tournament data has been preserved.\n"
            "🚫 Registration and player management are now closed."
        )

        await callback.answer("🏆 Tournament ended.")
        return

    await callback.answer(
        "❌ Unknown action.",
        show_alert=True
    )
        
    

    
#===== TOURNAMENT SETS CALLBACK =====

@router.callback_query(F.data.startswith("tourset:"))
async def tournament_sets_callback(callback: CallbackQuery):

    parts = callback.data.split(":")

    if len(parts) != 3:
        await callback.answer(
            "❌ Invalid request.",
            show_alert=True
        )
        return

    action = parts[1]
    tour_code = parts[2]

    tournaments = load_json(
        TOURNAMENTS_FILE
    )

    if not isinstance(tournaments, list):
        tournaments = []

    # Find ONLY this group's tournament
    tournament = None

    for item in tournaments:

        if (
            item.get("chat_id") == callback.message.chat.id
            and item.get("code") == tour_code
            and item.get("sets_converted") is True
        ):
            tournament = item
            break

    if not tournament:
        await callback.answer(
            "❌ Tournament sets not found.",
            show_alert=True
        )
        return

    # Find tournament folder
    tour_folder = os.path.join(
        TOURSETS_FOLDER,
        str(tour_code)
    )

    if not os.path.exists(tour_folder):
        await callback.answer(
            "❌ Tournament sets folder not found.",
            show_alert=True
        )
        return

    # Get sets
    set_files = []

    for filename in os.listdir(tour_folder):

        if (
            filename.startswith("set")
            and filename.endswith(".json")
        ):
            set_files.append(filename)

    set_files.sort(
        key=lambda x: int(
            x[3:-5]
        )
    )

    if not set_files:
        await callback.answer(
            "❌ No sets available.",
            show_alert=True
        )
        return

    # Current page
    if action == "refresh":
        page = 0

    else:
        try:
            page = int(action)
        except ValueError:
            await callback.answer(
                "❌ Invalid page.",
                show_alert=True
            )
            return

    total_pages = len(set_files)

    if page < 0:
        page = 0

    if page >= total_pages:
        page = total_pages - 1

    # Load selected set
    selected_file = set_files[page]

    set_data = load_json(
        os.path.join(
            tour_folder,
            selected_file
        )
    )

    if not isinstance(set_data, dict):
        await callback.answer(
            "❌ Invalid set file.",
            show_alert=True
        )
        return

    players = set_data.get(
        "players",
        []
    )

    set_number = set_data.get(
        "set_number",
        page + 1
    )

    text = (
        "🏆 <b>TOURNAMENT SETS</b>\n\n"
        f"🔑 Code : <code>{tour_code}</code>\n"
        f"📦 <b>Set {set_number}</b>\n"
        f"👥 Players : <b>{len(players)}</b>\n\n"
    )

    for index, player in enumerate(
        players,
        start=1
    ):

        if isinstance(player, dict):

            name = player.get(
                "first_name"
            ) or player.get(
                "name"
            ) or "Unknown"

            text += (
                f"{index}. {name}\n"
            )

        else:
            text += (
                f"{index}. {player}\n"
            )

    # Navigation
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔙",
                    callback_data=(
                        f"tourset:{page - 1}:{tour_code}"
                        if page > 0
                        else f"tourset:{page}:{tour_code}"
                    )
                ),
                InlineKeyboardButton(
                    text=f"{page + 1} / {total_pages}",
                    callback_data=(
                        f"tourset:{page}:{tour_code}"
                    )
                ),
                InlineKeyboardButton(
                    text="🔜",
                    callback_data=(
                        f"tourset:{page + 1}:{tour_code}"
                        if page < total_pages - 1
                        else f"tourset:{page}:{tour_code}"
                    )
                )
            ],
            [
                InlineKeyboardButton(
                    text="🔃 Refresh",
                    callback_data=(
                        f"tourset:refresh:{tour_code}"
                    )
                )
            ]
        ]
    )

    try:
        await callback.message.edit_text(
            text,
            reply_markup=keyboard
        )
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            raise

    await callback.answer()
    
                    
#===== TOURNAMENT SQUAD SIZE CALLBACK =====

@router.callback_query(
    F.data.startswith("tourlimit:size:")
)
async def tournament_squad_size_callback(
    callback: CallbackQuery,
    state: FSMContext
):

    squad_size = int(
        callback.data.split(":")[-1]
    )


    #===== LOAD TOURNAMENTS =====

    tournaments = load_json(
        TOURNAMENTS_FILE
    )

    if not isinstance(tournaments, list):
        tournaments = []


    #===== FIND THIS GROUP TOURNAMENT =====

    tournament = None

    for item in tournaments:

        if (
            item.get("chat_id") == callback.message.chat.id
            and item.get("status") not in [
                "ENDED",
                "CANCELLED"
            ]
        ):
            tournament = item
            break


    if not tournament:

        await callback.answer(
            "❌ Tournament not found.",
            show_alert=True
        )

        return


    #===== HOST ONLY =====

    if callback.from_user.id != tournament.get(
        "host_id"
    ):

        await callback.answer(
            "❌ Only the Tournament Host can do this.",
            show_alert=True
        )

        return


    #===== AUCTION LOCK =====

    if tournament.get("auction_started") is True:

        await callback.answer(
            "❌ Auction already started.",
            show_alert=True
        )

        return


    #===== SAVE SELECTED SIZE TEMPORARILY =====

    await state.update_data(
        squad_size=squad_size
    )


    #===== ASK BASE PRICE =====

    await callback.message.edit_text(
        "🏆 <b>TOURNAMENT SET LIMITS</b>\n\n"
        f"👥 Squad Size : <b>{squad_size}</b>\n\n"
        "💰 <b>Enter base price for all players</b>\n\n"
        "Enter amount in <b>Lakhs</b>.\n"
        "Example: <code>50</code>"
    )

    await state.set_state(
        TournamentSetLimitState.waiting_base_price
    )

    await callback.answer()
    
                    
#===== TOURNAMENT CUSTOM SIZE =====

@router.callback_query(
    F.data == "tourlimit:custom"
)
async def tournament_custom_size_callback(
    callback: CallbackQuery,
    state: FSMContext
):

    await callback.message.edit_text(
        "🏆 <b>TOURNAMENT SET LIMITS</b>\n\n"
        "👥 <b>Enter Custom Squad Size</b>\n\n"
        "Example: <code>12</code>"
    )

    await state.set_state(
        TournamentSetLimitState.waiting_custom_size
    )

    await callback.answer()
    
#===== CUSTOM SQUAD SIZE INPUT =====

@router.message(
    TournamentSetLimitState.waiting_custom_size
)
async def tournament_custom_size_input(
    message: Message,
    state: FSMContext
):

    #===== HOST CHECK =====

    tournaments = load_json(
        TOURNAMENTS_FILE
    )

    if not isinstance(tournaments, list):
        tournaments = []


    tournament = None

    for item in tournaments:

        if (
            item.get("chat_id") == message.chat.id
            and item.get("status") not in [
                "ENDED",
                "CANCELLED"
            ]
        ):
            tournament = item
            break


    if not tournament:

        await state.clear()

        await message.reply(
            "❌ Tournament not found."
        )

        return


    if message.from_user.id != tournament.get(
        "host_id"
    ):

        await state.clear()

        await message.reply(
            "❌ Only the Tournament Host can do this."
        )

        return


    #===== VALIDATE SIZE =====

    try:

        squad_size = int(
            message.text.strip()
        )

    except:

        await message.reply(
            "❌ Please enter a valid whole number."
        )

        return


    if squad_size < 1:

        await message.reply(
            "❌ Squad size must be at least 1."
        )

        return


    #===== SAVE TEMPORARY SIZE =====

    await state.update_data(
        squad_size=squad_size
    )


    #===== ASK BASE PRICE =====

    await message.reply(
        "💰 <b>BASE PRICE</b>\n\n"
        f"👥 Squad Size : <b>{squad_size}</b>\n\n"
        "Enter base price for all players "
        "in <b>Lakhs</b>.\n\n"
        "Example: <code>50</code>"
    )

    await state.set_state(
        TournamentSetLimitState.waiting_base_price
    )
                                                   
#===== TOURNAMENT BASE PRICE INPUT =
@router.message(
    TournamentSetLimitState.waiting_base_price
)
async def tournament_base_price_input(
    message: Message,
    state: FSMContext
):

    #===== LOAD TOURNAMENTS =====

    tournaments = load_json(
        TOURNAMENTS_FILE
    )

    if not isinstance(tournaments, list):
        tournaments = []


    #===== FIND TOURNAMENT =====

    tournament = None

    for item in tournaments:

        if (
            item.get("chat_id") == message.chat.id
            and item.get("status") not in [
                "ENDED",
                "CANCELLED"
            ]
        ):
            tournament = item
            break


    if not tournament:

        await state.clear()

        await message.reply(
            "❌ Tournament not found."
        )

        return


    #===== HOST ONLY =====

    if message.from_user.id != tournament.get(
        "host_id"
    ):

        await state.clear()

        await message.reply(
            "❌ Only the Tournament Host can do this."
        )

        return


    #===== AUCTION LOCK =====

    if tournament.get("auction_started") is True:

        await state.clear()

        await message.reply(
            "❌ Tournament auction has already started."
        )

        return


    #===== GET TEMPORARY DATA =====

    data = await state.get_data()

    squad_size = data.get(
        "squad_size"
    )


    if squad_size is None:

        await state.clear()

        await message.reply(
            "❌ Squad size was not selected."
        )

        return


    #===== VALIDATE BASE PRICE =====

    try:

        base_price = float(
            message.text.strip()
        )

    except:

        await message.reply(
            "❌ Please enter a valid number in Lakhs."
        )

        return


    if base_price <= 0:

        await message.reply(
            "❌ Base price must be greater than 0."
        )

        return


    #===== SAVE LIMITS =====

    tournament["squad_size"] = squad_size

    tournament["base_price_lakhs"] = base_price

    tournament["limits_configured"] = True


    save_json(
        TOURNAMENTS_FILE,
        tournaments
    )


    #===== CLEAR FSM =====

    await state.clear()


    #===== SUCCESS =====

    await message.reply(
        "✅ <b>TOURNAMENT LIMITS SAVED</b>\n\n"
        f"👥 Squad Size : <b>{squad_size}</b>\n"
        f"💰 Base Price : <b>₹{base_price:g} Lakhs</b>\n\n"
        "🔓 You can change these limits again "
        "using <code>/setlimits</code> "
        "before the auction starts."
    )
    
                                                                                        
#===== TOURNAMENT LIMITS SAVE =====

@router.callback_query(
    F.data == "tourlimit:save"
)
async def tournament_limits_save_callback(
    callback: CallbackQuery
):

    tournaments = load_json(
        TOURNAMENTS_FILE
    )

    if not isinstance(tournaments, list):
        tournaments = []


    tournament = None

    for item in tournaments:

        if (
            item.get("chat_id") == callback.message.chat.id
            and item.get("status") not in [
                "ENDED",
                "CANCELLED"
            ]
        ):
            tournament = item
            break


    if not tournament:

        await callback.answer(
            "❌ Tournament not found.",
            show_alert=True
        )

        return


    #===== HOST ONLY =====

    if callback.from_user.id != tournament.get(
        "host_id"
    ):

        await callback.answer(
            "❌ Only the Tournament Host can save.",
            show_alert=True
        )

        return


    #===== CHECK CONFIGURATION =====

    if not tournament.get(
        "squad_size"
    ):

        await callback.answer(
            "❌ Squad size not configured.",
            show_alert=True
        )

        return


    if not tournament.get(
        "base_price_lakhs"
    ):

        await callback.answer(
            "❌ Base price not configured.",
            show_alert=True
        )

        return


    save_json(
        TOURNAMENTS_FILE,
        tournaments
    )


    await callback.message.edit_text(
        "✅ <b>TOURNAMENT LIMITS SAVED</b>\n\n"
        f"👥 Squad Size : "
        f"<b>{tournament['squad_size']}</b>\n"
        f"💰 Base Price : "
        f"<b>₹{tournament['base_price_lakhs']:g} Lakhs</b>\n\n"
        "🏆 Tournament is ready for the next stage."
    )

    await callback.answer(
        "✅ Saved."
    )
    
#===== TOURNAMENT AUCTION CALLBACKS =====

@router.callback_query(
    F.data.startswith("tourauction:")
    & ~F.data.startswith("tourauction:start:")
)

async def tournament_auction_callback(
    callback: CallbackQuery
):

    parts = callback.data.split(":")

    if len(parts) < 3:
        await callback.answer()
        return

    action = parts[1]
    tour_code = parts[2]

    #----- LOAD TOURNAMENTS -----

    tournaments = load_json(
        TOURNAMENTS_FILE
    )

    if not isinstance(tournaments, list):
        tournaments = []

    #----- FIND TOURNAMENT -----

    tournament = None

    for item in tournaments:

        if item.get("code") == tour_code:

            tournament = item
            break

    if not tournament:

        await callback.answer(
            "Tournament not found.",
            show_alert=True
        )
        return

    #----- HOST ONLY -----

    if callback.from_user.id != tournament.get(
        "host_id"
    ):

        await callback.answer(
            "Only the Tournament Host can use this.",
            show_alert=True
        )
        return

    #----- SELECT SET -----

    if action == "set":

        tour_folder = os.path.join(
            TOURSETS_FOLDER,
            tour_code
        )

        set_files = []

        if os.path.exists(tour_folder):

            for filename in os.listdir(
                tour_folder
            ):

                if (
                    filename.startswith("set")
                    and filename.endswith(".json")
                ):
                    set_files.append(filename)

        set_files.sort(
            key=lambda x: int(x[3:-5])
        )

        if not set_files:

            await callback.answer(
                "No tournament sets found.",
                show_alert=True
            )
            return

        buttons = []

        for filename in set_files:

            set_number = int(
                filename[3:-5]
            )

            buttons.append(
                [
                    InlineKeyboardButton(
                        text=f"📦 Set {set_number}",
                        callback_data=(
                            f"tourauction:choose:{tour_code}:{set_number}"
                        )
                    )
                ]
            )

        buttons.append(
            [
                InlineKeyboardButton(
                    text="🔙 Back",
                    callback_data=(
                        f"tourauction:back:{tour_code}"
                    )
                )
            ]
        )

        keyboard = InlineKeyboardMarkup(
            inline_keyboard=buttons
        )

        await callback.message.edit_text(

            "📦 <b>SELECT TOURNAMENT SET</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"🏆 Tournament : <b>{tournament.get('name')}</b>\n"
            f"🔑 Code : <code>{tour_code}</code>\n\n"
            "Select the player set to auction:",

            reply_markup=keyboard
        )

        await callback.answer()
        return

    #----- CHOOSE SET -----

    if action == "choose":

        if len(parts) < 4:
            await callback.answer()
            return

        set_number = int(parts[3])

        if "auction_setup" not in tournament:
            tournament["auction_setup"] = {}

        tournament["auction_setup"][
            "selected_set"
        ] = set_number

        save_json(
            TOURNAMENTS_FILE
            
        )

        await callback.answer(
            f"Set {set_number} selected."
        )

        # Rebuild setup screen

        squad_size = tournament.get(
            "squad_size"
        )

        base_price = tournament.get(
            "base_price"
        )

        players = tournament.get(
            "players"
           
        )

        tour_folder = os.path.join(
            TOURSETS_FOLDER,
            tour_code
        )

        set_files = []

        if os.path.exists(tour_folder):

            for filename in os.listdir(
                tour_folder
            ):

                if (
                    filename.startswith("set")
                    and filename.endswith(".json")
                ):
                    set_files.append(filename)

        set_files.sort(
            key=lambda x: int(x[3:-5])
        )

        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[

                [
                    InlineKeyboardButton(
                        text="📦 Select Set",
                        callback_data=(
                            f"tourauction:set:{tour_code}"
                        )
                    )
                ],

                [
                    InlineKeyboardButton(
                        text="⚙️ Auction Settings",
                        callback_data=(
                            f"tourauction:settings:{tour_code}"
                        )
                    )
                ],

                [
                    InlineKeyboardButton(
                        text="▶️ Start Auction",
                        callback_data=(
                            f"tourauction:start:{tour_code}"
                        )
                    )
                ],

                [
                    InlineKeyboardButton(
                        text="❌ Cancel",
                        callback_data=(
                            f"tourauction:cancel:{tour_code}"
                        )
                    )
                ]

            ]
        )

        await callback.message.edit_text(

            "🏆 <b>TOURNAMENT AUCTION SETUP</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"

            f"🔑 Code : <code>{tour_code}</code>\n"
            f"👥 Squad Size : <b>{squad_size}</b>\n"
            f"💰 Base Price : <b>₹{base_price} Lakhs</b>\n"
            f"👤 Players : <b>{len(players)}</b>\n"
            f"📦 Player Sets : <b>{len(set_files)}</b>\n\n"

            f"📌 <b>Selected Set : {set_number}</b>\n\n"

            "Choose an option below:",

            reply_markup=keyboard
        )

        return

    #----- BACK -----

    if action == "back":

        await callback.message.delete()

        # Re-run the setup command logic
        # by sending the same command internally.

        await callback.message.answer(
            "Use <code>/tourauction</code> to reopen the auction setup."
        )

        await callback.answer()
        return

    #----- AUCTION SETTINGS -----

    if action == "settings":

        squad_size = tournament.get(
            "squad_size"
        )

        base_price = tournament.get(
            "base_price"
        )

        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[

                [
                    InlineKeyboardButton(
                        text="👥 Change Squad Size",
                        callback_data=(
                            f"tourauction:limits:{tour_code}"
                        )
                    )
                ],

                [
                    InlineKeyboardButton(
                        text="💰 Change Base Price",
                        callback_data=(
                            f"tourauction:price:{tour_code}"
                        )
                    )
                ],

                [
                    InlineKeyboardButton(
                        text="🔙 Back",
                        callback_data=(
                            f"tourauction:back:{tour_code}"
                        )
                    )
                ]

            ]
        )

        await callback.message.edit_text(

            "⚙️ <b>AUCTION SETTINGS</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"

            f"👥 Squad Size : <b>{squad_size}</b>\n"
            f"💰 Base Price : <b>₹{base_price} Lakhs</b>\n\n"

            "Tournament settings can be edited before "
            "the auction starts.",

            reply_markup=keyboard
        )

        await callback.answer()
        return

    

    #----- CANCEL -----

    if action == "cancel":

        if tournament.get(
            "auction_setup"
        ):

            tournament[
                "auction_setup"
            ]["status"] = "CANCELLED"

        save_json(
            TOURNAMENTS_FILE,
            
        )

        await callback.message.edit_text(

            "❌ <b>TOURNAMENT AUCTION CANCELLED</b>\n\n"
            f"🏆 Tournament : <b>{tournament.get('name')}</b>\n"
            f"🔑 Code : <code>{tour_code}</code>\n\n"
            "The tournament itself is still available."
        )

        await callback.answer()
        return                                                                                                                                                                                                                                                    #===== TOURNAMENT AUCTION START =====

@router.callback_query(
    F.data.startswith("tourauction:start:")
)
async def tournament_auction_start_callback(
    callback: CallbackQuery
):
    try:

        chat_id = callback.message.chat.id

        #===== GET TOURNAMENT CODE =====
        tour_code = callback.data.split(
            ":",
            2
        )[2]

        #===== LOAD TOURNAMENTS =====
        with open(
            TOURNAMENTS_FILE,
            "r",
            encoding="utf-8"
        ) as file:
            tournaments = json.load(file)

        if not isinstance(
            tournaments,
            list
        ):
            tournaments = []

        tournament = None
        tournament_index = None

        #===== FIND TOURNAMENT =====
        for index, tour in enumerate(
            tournaments
        ):
            if (
                tour.get("chat_id")
                == chat_id
                and tour.get("code")
                == tour_code
            ):
                tournament = tour
                tournament_index = index
                break

        if not tournament:
            await callback.answer(
                "❌ Tournament not found.",
                show_alert=True
            )
            return


        #===== HOST CHECK =====

        if (
            callback.from_user.id
            != tournament.get("host_id")
        ):

            await callback.answer(
                "❌ Only the tournament host can start the auction.",
                show_alert=True
            )

            return


        #===== STATUS CHECK =====

        if (
            tournament.get("status")
            != "REGISTRATION_ENDED"
        ):

            await callback.answer(
                "❌ Tournament is not ready for auction.",
                show_alert=True
            )

            return


        #===== AUCTION SETUP =====

        setup = tournament.get(
            "auction_setup",
            {}
        )


        if (
            setup.get("status")
            != "SETUP"
        ):

            await callback.answer(
                "❌ Auction setup is not ready.",
                show_alert=True
            )

            return


        selected_set = int(
            setup.get(
                "selected_set",
                1
            )
        )


        squad_size = tournament.get(
            "squad_size",
            setup.get("squad_size")
        )


        base_price = tournament.get(
            "base_price_lakhs",
            setup.get("base_price")
        )


        if (
            squad_size is None
            or base_price is None
        ):

            await callback.answer(
                "❌ Auction limits are not configured.",
                show_alert=True
            )

            return


        #===== TEAM CHECK =====

        teams = tournament.get(
            "teams"            
        )


        if not teams:

            await callback.answer(
                "❌ No tournament teams found.",
                show_alert=True
            )

            return


        #===== PURSE CHECK =====

        for team in teams:

            purse_lakhs = float(
                team.get(
                    "purse_lakhs",
                    team.get(
                        "purse",
                        0
                    )
                )
            )


            if purse_lakhs <= 0:

                code = team.get(
                    "short_code",
                    team.get(
                        "code",
                        "UNKNOWN"
                    )
                )


                await callback.answer(
                    f"❌ Team {code} has no purse.",
                    show_alert=True
                )

                return


        #===== SET FILE =====

        set_file = os.path.join(
            TOURSETS_FOLDER,
            tour_code,
            f"set{selected_set}.json"
        )


        if not os.path.exists(
            set_file
        ):

            await callback.answer(
                f"❌ Set {selected_set} not found.",
                show_alert=True
            )

            return


        #===== LOAD PLAYERS =====

        with open(
            set_file,
            "r",
            encoding="utf-8"
        ) as file:
            players = json.load(file)


            if isinstance(
                players,
                dict
            ):

                players = players.get(
                    "players",
                
                )


        if not players:

            await callback.answer(
                "❌ Selected player set is empty.",
                show_alert=True
            )

            return


        #===== GET FIRST PLAYER =====

        first_player = players[0]


        player_name = (
            first_player.get("name")
            or first_player.get("display_name")
            or first_player.get("first_name")
            or first_player.get("player_name")
            or "Unknown Player"
        )


        #===== START AUCTION =====

        tournament["status"] = (
            "AUCTION_RUNNING"
        )


        tournament["auction_setup"] = {

            "status": "RUNNING",

            "selected_set": selected_set,

            "squad_size": squad_size,

            "base_price": base_price,

            "current_player_index": 0,

            "players": players,

            "current_player": first_player,

            "current_bid_lakhs": float(
                base_price
            ),

            "leading_team": None,

            "leading_manager_id": None,

            "timer": 20

        }


        #===== SAVE BEFORE MESSAGE =====

        tournaments[
            tournament_index
        ] = tournament


        save_json(
            TOURNAMENTS_FILE,
            tournaments
        )


        #===== AUCTION MESSAGE =====

        text = (

            "🏆 <b>TOURNAMENT AUCTION STARTED!</b>\n"

            "━━━━━━━━━━━━━━━━━━━━\n\n"

            f"📦 Set : <b>{selected_set}</b>\n"

            f"👤 Player : <b>{player_name}</b>\n"

            f"💰 Base Price : "
            f"<b>₹{float(base_price):g} Lakhs</b>\n\n"

            "🔨 <b>Current Bid</b>\n"

            f"₹{float(base_price):g} Lakhs\n\n"

            "⏳ Timer : <b>20 sec</b>\n"

            "👑 Leading Team : <b>None</b>"

        )


        #===== EDIT AUCTION MESSAGE =====

        await callback.message.edit_text(
            text,
            parse_mode="HTML"
        )


        #===== SAVE AUCTION MESSAGE ID =====

        tournament["auction_setup"][
            "auction_message_id"
        ] = callback.message.message_id


        #===== UPDATE TOURNAMENT LIST =====

        tournaments[
            tournament_index
        ] = tournament


        #===== SAVE MESSAGE ID =====

        save_json(
            TOURNAMENTS_FILE,
            tournaments
        )


        #===== START TOURNAMENT TIMER =====

        start_player_timer(
            callback.bot,
            chat_id
        )

        #===== SUCCESS =====

        await callback.answer(
            "✅ Auction started!"
        )


    except Exception as e:
        import traceback

        print(
            "🔥🔥🔥 TOURNAMENT AUCTION START ERROR"
        )

        traceback.print_exc()

            
            
# =====================================================
# SPECIFIC SEARCH RESULT BUTTON CALLBACK
# =====================================================

@router.callback_query(F.data.startswith("srchspecific:"))
async def search_specific_player_callback(callback: CallbackQuery):
    if not callback.message or not callback.from_user:
        await callback.answer()
        return

    if not search_context_allowed(callback.message.chat.id, callback.message.chat.type):
        await callback.answer("This chat cannot use this command.", show_alert=True)
        return

    if not is_admin(callback.from_user.id):
        await callback.answer("Only authorized bot admins can do this.", show_alert=True)
        return

    parts = (callback.data or "").split(":")
    # Supports both:
    # srchspecific:<mode_code>:<set_name>:<pid>:<row_index>
    # srchspecific:<mode_code>:<pid>:<row_index>
    if len(parts) == 5:
        _, mode_code, set_name, raw_id, raw_idx = parts
        row_index = int(raw_idx) if raw_idx.isdigit() else None
    elif len(parts) == 4:
        _, mode_code, raw_id, raw_idx = parts
        set_name = None
        row_index = int(raw_idx) if raw_idx.isdigit() else None
    else:
        await callback.answer("Invalid selection.", show_alert=True)
        return

    card = get_specific_player_card(
        mode_code,
        raw_id,
        set_name=set_name,
        row_index=row_index,
    )

    if not card:
        await callback.answer("Player not found in set.", show_alert=True)
        return

    try:
        await callback.message.edit_text(card)
    except Exception:
        await callback.message.answer(card)

    await callback.answer()
   
