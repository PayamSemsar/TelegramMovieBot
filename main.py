"""🚀 نقطه ورود ربات"""
import logging
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters

from config import CONFIG
from handlers import start_command, handle_search_message, handle_callback, handle_error

logging.basicConfig(format="%(asctime)s [%(levelname)s] %(message)s", level=logging.WARNING)

def main():
    if not CONFIG.bot_token:
        raise SystemExit("❌ BOT_TOKEN not set!")

    app = Application.builder().token(CONFIG.bot_token).build()
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CallbackQueryHandler(handle_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_search_message))
    app.add_handler(CommandHandler("reload", handle_reload_command))
    app.add_error_handler(handle_error)

    print("✅ Bot is running...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()