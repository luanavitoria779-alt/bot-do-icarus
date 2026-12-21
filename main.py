
import os
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

TOKEN = os.environ["BOT_TOKEN"]
WEBHOOK_SECRET = os.environ["WEBHOOK_SECRET"]

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot_app = Application.builder().token(TOKEN).build()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Bem-vindo ao Bot do Ícarus!\n\n"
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
    if update.effective_chat.type != "private":
        await update.message.reply_text(
            "Para enviar um recado anônimo, fale comigo no privado!"
        )
        return

    context.user_data["aguardando_anonimo"] = True
    await update.message.reply_text("Pode mandar seu recado!")


async def receber_mensagem(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not update.message or not update.message.text:
        return

    if context.user_data.get("aguardando_anonimo"):
        if update.effective_chat.type != "private":
            return

        grupo_id = os.getenv("GRUPO_ID")
        if not grupo_id:
            await update.message.reply_text(
                "O correio ainda está sendo configurado."
            )
            return

        await context.bot.send_message(
            chat_id=grupo_id,
            text="📨 CORREIO ANÔNIMO\n\n" + update.message.text
        )
        context.user_data["aguardando_anonimo"] = False
        await update.message.reply_text("Seu recado foi enviado!")


async def vd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Verdade ou Desafio será configurado aqui!")


async def adivinha(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Adivinhe as 10 Palavras será configurado aqui!")


async def emoji(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Adivinhe pelos Emojis será configurado aqui!")


async def gartic(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("O Gartic será configurado aqui!")


bot_app.add_handler(CommandHandler("start", start))
bot_app.add_handler(CommandHandler("ajuda", ajuda))
bot_app.add_handler(CommandHandler("anonimo", anonimo))
bot_app.add_handler(CommandHandler("vd", vd))
bot_app.add_handler(CommandHandler("adivinha", adivinha))
bot_app.add_handler(CommandHandler("emoji", emoji))
bot_app.add_handler(CommandHandler("gartic", gartic))
bot_app.add_handler(
    MessageHandler(filters.TEXT & ~filters.COMMAND, receber_mensagem)
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await bot_app.initialize()
    await bot_app.start()

    url = os.environ["RENDER_EXTERNAL_URL"]
    await bot_app.bot.set_webhook(
        url=f"{url}/telegram/{WEBHOOK_SECRET}",
        secret_token=WEBHOOK_SECRET,
    )

    yield

    await bot_app.bot.delete_webhook()
    await bot_app.stop()
    await bot_app.shutdown()


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def home():
    return {"status": "Bot do Icarus online"}


@app.post("/telegram/{secret}")
async def telegram_webhook(secret: str, request: Request):
    if secret != WEBHOOK_SECRET:
        raise HTTPException(status_code=403, detail="Acesso negado")

    data = await request.json()
    update = Update.de_json(data, bot_app.bot)
    await bot_app.process_update(update)
    return {"ok": True}
