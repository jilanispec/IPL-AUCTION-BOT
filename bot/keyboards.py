# ====== IMPORTS ======

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

# ====== CONFIG ======

BOT_USERNAME = "ipl_auctionbot"
DEVELOPER_USERNAME = 0


# ===== PRIVATE START KEYBOARD =====

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

BOT_USERNAME = "ipl_auctionbot"

start_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🗨 Auction Arena",
                url="https://t.me/+dh0GYD67HFljYTE1"
            ),
            InlineKeyboardButton(
                text="🧰 Support",
                url="t.me/ntrtekofflbot"
            ),
        ],
        [
            InlineKeyboardButton(
                text="✚ Add to Group",
                url=f"https://t.me/{BOT_USERNAME}?startgroup=true"
            ),
            InlineKeyboardButton(
                text="📚 Rules & Guides",
                url="https://telegra.ph/IPL-AUCTION-BOT--RULES--GUIDELINES-10-24"
            ),
        ],
    ]
)


# ====== AUCTION KEYBOARD ======

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

auction_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="➕ 5L",
                callback_data="bid_5"
            ),
            InlineKeyboardButton(
                text="➕ 10L",
                callback_data="bid_10"
            )
        ],
        [
            InlineKeyboardButton(
                text="➕ 20L",
                callback_data="bid_20"
            )
        ],
        [
            InlineKeyboardButton(
                text="⏭ SKIP",
                callback_data="skip"
            )
        ]
    ]
)

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


# ===== IPL AUCTION MENU =====

sets_home_keyboard = InlineKeyboardMarkup(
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
)


#======= DM BUTTON=====

check_dm_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="📩 Check DM",
                url="https://t.me/ipl_auctionbot"
            )
        ]
    ]
)


# ====== GROUP START AUCTION KEYBOARD ======

group_start_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="📣 Mega Auction",
                callback_data="start_mega_auction"
            ),
            InlineKeyboardButton(
                text="👑 Legends Auction",
                callback_data="start_legends_auction"
            )
        ],
        [
            InlineKeyboardButton(
                text="⚡ Mini Auction 27",
                callback_data="start_mini_auction"
            )
        ]
    ]
)
