"""
Private 2-person Telegram relay bot.
Anything A sends (text, photo, video, file, voice, sticker, location, etc.)
is copied instantly to B, and vice versa. Sender gets a delivery confirmation.

Setup:
    pip install "python-telegram-bot>=21"
    export BOT_TOKEN="123456:ABC..."     # from @BotFather
    python bot.py
"""
import logging
import os

from telegram import ReactionTypeEmoji, Update
from telegram.error import Forbidden, TelegramError
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

TOKEN = os.getenv("BOT_TOKEN", "PUT_YOUR_BOT_TOKEN_HERE")

# Get your numeric ID by messaging @userinfobot on Telegram
USER_A = 111111111
USER_B = 222222222

PARTNER = {USER_A: USER_B, USER_B: USER_A}

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in PARTNER:
        await update.message.reply_text("🔒 This is a private bot.")
        return
    await update.message.reply_text(
        "✅ Bot is ready. Start the conversation!\n\n"
        "Jo bhi bhejoge (text, photo, video, file, voice) seedha dusre bande tak jayega."
    )
    # Let the partner know this person is ready (ignored if partner hasn't started yet)
    try:
        await context.bot.send_message(
            PARTNER[update.effective_user.id],
            f"👋 {update.effective_user.first_name} is online. You can chat now.",
        )
    except TelegramError:
        pass


async def relay(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    partner = PARTNER.get(update.effective_user.id)
    if partner is None:
        return  # ignore strangers

    try:
        # copy_message works for every message type and is done server-side by
        # Telegram, so there's no download/upload and large files are fine.
        await context.bot.copy_message(
            chat_id=partner,
            from_chat_id=msg.chat_id,
            message_id=msg.message_id,
        )
    except Forbidden:
        await msg.reply_text("❌ Not delivered. Your partner hasn't started the bot yet.")
        return
    except TelegramError as e:
        await msg.reply_text(f"❌ Not delivered: {e.message}")
        return

    # Delivery confirmation: a small reaction on the sender's own message.
    try:
        await msg.set_reaction(ReactionTypeEmoji("👍"))
    except TelegramError:
        await msg.reply_text("✓ Delivered")


def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(
            filters.ChatType.PRIVATE & filters.UpdateType.MESSAGE & ~filters.COMMAND,
            relay,
        )
    )
    app.run_polling()


if __name__ == "__main__":
    main()
