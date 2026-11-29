#===== IMPORTS =====

import time
import asyncio
import os

from auction.manager import (
    LIVE_AUCTIONS_FOLDER,
    get_auction,
)

from auction.timer import (
    start_player_timer,
    update_timer_message,
)

from aiogram import (
    BaseMiddleware,
    Bot,
    Dispatcher
)

from aiogram.enums import ChatType



async def handle_group_message(update, context):
    message = update.effective_message

    if not message or not message.text:
        return

    print(
        f"Group: {update.effective_chat.id} | "
        f"User: {update.effective_user.id if update.effective_user else 'Unknown'} | "
        f"Message: {message.text}"
    )
    
    
from aiogram.types import (
    Message,
    CallbackQuery
)

from aiogram.client.default import (
    DefaultBotProperties
)

from aiogram.enums import (
    ParseMode
)

from config import BOT_TOKEN

from bot.commands import (
    router as commands_router
)

from bot.callbacks import (
    router as callbacks_router
)


#===== COOLDOWN SETTINGS =====

COMMAND_COOLDOWN_SECONDS = 3
BUTTON_COOLDOWN_SECONDS = 3

# Each user has a separate command cooldown
_command_cooldowns = {}

# Each user has a separate button cooldown
_button_cooldowns = {}


#===== COOLDOWN MIDDLEWARE =====

class GlobalCooldownMiddleware(
    BaseMiddleware
):

    async def __call__(
        self,
        handler,
        event,
        data
    ):

        #==================================================
        # COMMAND
        #==================================================

        if isinstance(
            event,
            Message
        ):

            # Only commands are affected
            if (
                not event.text
                or not event.text.startswith("/")
            ):

                return await handler(
                    event,
                    data
                )
            #----------------------------------------------
            # EXCEPTION → BID COMMAND
            #----------------------------------------------

            command = event.text.split()[0].split("@")[0].lower()

            if command == "/bid":
                return await handler(
                    event,
                    data
                )

            #----------------------------------------------
            # USER
            #----------------------------------------------

            user_id = event.from_user.id

            now = time.time()


            #----------------------------------------------
            # LAST COMMAND FROM THIS USER
            #----------------------------------------------

            last_command = (
                _command_cooldowns.get(
                    user_id,
                    0
                )
            )


            #----------------------------------------------
            # COMMAND → COMMAND
            #----------------------------------------------

            if (
                now - last_command
                < COMMAND_COOLDOWN_SECONDS
            ):

                await event.answer(
                    "⏳ <b> Oh man why this much tf speed Cooldown on for 3 seconds</b>"
                )

                return


            #----------------------------------------------
            # SAVE COMMAND TIME
            #----------------------------------------------

            _command_cooldowns[
                user_id
            ] = now


            #----------------------------------------------
            # RUN COMMAND
            #----------------------------------------------

            return await handler(
                event,
                data
            )


        #==================================================
        # BUTTON
        #==================================================

        if isinstance(
            event,
            CallbackQuery
        ):

            #----------------------------------------------
            # USER
            #----------------------------------------------

            user_id = event.from_user.id

            now = time.time()


            #----------------------------------------------
            # LAST BUTTON FROM THIS USER
            #----------------------------------------------

            last_button = (
                _button_cooldowns.get(
                    user_id,
                    0
                )
            )


            #----------------------------------------------
            # BUTTON → BUTTON
            #----------------------------------------------

            if (
                now - last_button
                < BUTTON_COOLDOWN_SECONDS
            ):

                await event.answer(
                    "⏳ Please wait... 3 sec....",
                )

                return


            #----------------------------------------------
            # SAVE BUTTON TIME
            #----------------------------------------------

            _button_cooldowns[
                user_id
            ] = now


            #----------------------------------------------
            # RUN BUTTON
            #----------------------------------------------

            return await handler(
                event,
                data
            )


        #==================================================
        # EVERYTHING ELSE
        #==================================================

        return await handler(
            event,
            data
        )




# ====== GROUP LOG SETTINGS ======

ENABLE_GROUP_LOGS = False

LOG_GROUP_ID = 1003788318774

# Messages from these groups will NEVER be logged
PROTECTED_GROUP_IDS = {
    1003788318774, 1003997117553, # Private Log Group
    # -1001234567890,  # Add another protected group ID here
}



# ====== GROUP MESSAGE LOGGER ======

class GroupMessageLogger(BaseMiddleware):

    async def __call__(self, handler, event, data):

        # Logging can be switched off globally
        if not ENABLE_GROUP_LOGS:
            return await handler(event, data)

        if not isinstance(event, Message):
            return await handler(event, data)

        chat = event.chat

        # Only log group and supergroup messages
        if chat.type not in {
            ChatType.GROUP,
            ChatType.SUPERGROUP
        }:
            return await handler(event, data)

        # Never log protected groups
        if chat.id in PROTECTED_GROUP_IDS:
            return await handler(event, data)

        user = event.from_user

        group_name = chat.title or "Unknown Group"
        group_id = chat.id

        if user:
            user_name = user.first_name or "Unknown"
            user_id = user.id
        else:
            user_name = "Unknown"
            user_id = "Unknown"

        message_text = (
            event.text
            or event.caption
            or f"[{event.content_type}]"
        )

        log_text = (
            f"{group_name} ({group_id})\n"
            f"{user_name} ({user_id})\n"
            f"{message_text}"
        )

        try:
            await data["bot"].send_message(
                chat_id=LOG_GROUP_ID,
                text=log_text
            )
        except Exception as e:
            print(f"Could not send group log: {e}")

        return await handler(event, data)
        
        

#===== BOT =====

bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(
        parse_mode=ParseMode.HTML
    )
)


#===== DISPATCHER =====

dp = Dispatcher()

dp.message.outer_middleware(
    GroupMessageLogger()
)

#===== REGISTER COOLDOWN =====

dp.message.middleware(
    GlobalCooldownMiddleware()
)

dp.callback_query.middleware(
    GlobalCooldownMiddleware()
)


#===== REGISTER ROUTERS =====

dp.include_router(
    commands_router
)

dp.include_router(
    callbacks_router
)


# ====== RESTORE ACTIVE AUCTIONS AFTER RESTART ======

async def restore_active_auctions(bot):
    if not os.path.isdir(LIVE_AUCTIONS_FOLDER):
        print("No live auctions folder found.")
        return

    restored_count = 0

    for filename in os.listdir(LIVE_AUCTIONS_FOLDER):
        if not filename.endswith(".json"):
            continue

        try:
            chat_id = int(filename[:-5])
        except (TypeError, ValueError):
            continue

        try:
            auction = get_auction(chat_id)

            if not auction:
                continue

            # Restore only auctions that were actively running.
            if auction.get("status") != "RUNNING":
                continue

            player = auction.get("current_player")
            if not isinstance(player, dict):
                print(f"Skipping auction {chat_id}: no current player.")
                continue

            try:
                remaining = max(0, int(auction.get("timer", 0)))
            except (TypeError, ValueError):
                remaining = 0

            # Keep the saved player, bid, leading team and timer.
            auction["timer"] = remaining

            # Refresh the existing auction message, if it still exists.
            try:
                await update_timer_message(bot, auction)
            except Exception as e:
                print(f"Could not refresh auction message {chat_id}: {e}")

            # Notify the group that the auction is being restored.
            try:
                player_name = player.get("name", "Unknown")
                leading_team = auction.get("leading_team") or "No Bids Yet"
                current_bid = float(auction.get("current_bid", 0))

                await bot.send_message(
                    chat_id=chat_id,
                    text=(
                        "♻️ <b>AUCTION RESTORED</b>\n\n"
                        f"👤 Player: <b>{player_name}</b>\n"
                        f"💰 Current Bid: <b>₹{current_bid:.2f} Cr</b>\n"
                        f"👥 Leading Team: <b>{leading_team}</b>\n"
                        f"⏳ Time Remaining: <b>{remaining} seconds</b>\n\n"
                        "✅ The auction will continue automatically."
                    ),
                )
            except Exception as e:
                print(f"Could not notify group {chat_id}: {e}")

            # Restart exactly one timer task for this group.
            start_player_timer(bot, chat_id)

            restored_count += 1
            print(
                f"Restored auction in {chat_id}: "
                f"{player.get('name', 'Unknown')}, {remaining}s left."
            )

        except Exception as e:
            print(f"Failed to restore auction {chat_id}: {e}")

    print(f"✅ Startup recovery complete: {restored_count} auction(s) restored.")
    
    
# ====== AUTO MESSAGE SETTINGS ======

AUTO_MESSAGE_GROUP_ID = -1003905926749
AUTO_MESSAGE_TEXT = "/bett"


# ====== AUTO MESSAGE LOOP ======

async def auto_message_loop(bot):
    await asyncio.sleep(10)

    while True:
        try:
            await bot.send_message(
                chat_id=AUTO_MESSAGE_GROUP_ID,
                text=AUTO_MESSAGE_TEXT
            )

            

        except Exception as e:
            print(f"❌ Auto message failed: {e}")

        await asyncio.sleep(13 * 60)
        
# ====== MAIN ======

async def main():
    print("✅ Bot Started")

    # Recover running auctions
    await restore_active_auctions(bot)

    # Start automatic group message task
    asyncio.create_task(auto_message_loop(bot))

    # Start bot polling
    await dp.start_polling(bot)


# ====== RUN ======

if __name__ == "__main__":
    asyncio.run(main())



