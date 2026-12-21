
import os
import logging
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

TOKEN = os.getenv("BOT_TOKEN")
GRUPO_ID = os.getenv("GRUPO_ID")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Bem-vindo ao Bot do Ícarus!\n\n"
        "Jogos disponíveis:\n"
        "/vd - Verdade ou Desafio\n"
        "/adivinha - Adivinhe as 10 Palavras\n"
        "/emoji - Adivinhe pelos Emojis\n"
        "/gartic - Gartic\n"
        "/anonimo - Correio Anônimo\n"
        "/ajuda - Como jogar"
    )

async def ajuda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)

async def anonimo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["aguardando_anonimo"] = True
    await update.message.reply_text(
        "Correio Anônimo!\n\n"
        "Pode mandar seu recado. Ele será enviado automaticamente ao grupo."
    )

async def receber_mensagem(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("aguardando_anonimo"):
        if update.effective_chat.type != "private":
            return

        if not GRUPO_ID:
            await update.message.reply_text(
                "O correio anônimo ainda está sendo configurado."
            )
            return

        await context.bot.send_message(
            chat_id=GRUPO_ID,
            text="📨 CORREIO ANÔNIMO\n\n" + update.message.text
        )

        context.user_data["aguardando_anonimo"] = False
        await update.message.reply_text("Seu recado foi enviado ao grupo!")

async def vd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Verdade ou Desafio!\nEssa parte será configurada em seguida."
    )

async def adivinha(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Adivinhe as 10 Palavras!\nEssa parte será configurada em seguida."
    )

async def emoji(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Adivinhe pelos Emojis!\nEssa parte será configurada em seguida."
    )

async def gartic(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Gartic!\nEssa parte será configurada em seguida."
    )

def main():
    if not TOKEN:
        raise RuntimeError("Configure BOT_TOKEN no Render.")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("ajuda", ajuda))
    app.add_handler(CommandHandler("anonimo", anonimo))
    app.add_handler(CommandHandler("vd", vd))
    app.add_handler(CommandHandler("adivinha", adivinha))
    app.add_handler(CommandHandler("emoji", emoji))
    app.add_handler(CommandHandler("gartic", gartic))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, receber_mensagem)
    )

    app.run_polling()

if __name__ == "__main__":
    main()
