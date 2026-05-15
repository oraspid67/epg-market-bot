import asyncio
import logging
import random
import os
from contextlib import suppress

import aiosqlite
from aiogram import Bot, Dispatcher, F, BaseMiddleware
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.exceptions import TelegramBadRequest
from aiogram.client.session.aiohttp import AiohttpSession
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
PROXY_URL = os.getenv("PROXY_URL")
DB_PATH = os.getenv("DB_PATH", "epg_market.db")
IMAGE_PATH = "images.jpeg"

SUPPORT_LINK = "https://t.me/your_link"
REVIEWS_LINK = "https://t.me/your_reviews023134"
FUNPAY_LINK = "https://funpay.com/users/16001161/"

LOCALES = {
    "ru": {
        "btn_catalog": "🛒 Каталог", "btn_profile": "👤 Профиль", "btn_rules": "📜 Правила",
        "btn_lang": "🌍 Language", "btn_back": "🔙 Назад", "btn_support": "💬 Поддержка",
        "btn_reviews": "⭐️ Отзывы", "btn_funpay": "🛒 Заказать на FunPay", "btn_about": "ℹ️ О боте / Для разработчика",
        
        "msg_main": "🗂 *ПОРТФОЛИО — ДЕМО БОТ*\n_Это демонстрационная версия. Покупки не работают._\n━━━━━━━━━━━━━━━━━━━━\n\n🏙 **EPG MARKET**\n_«Жить - значит делать вещи, а не приобретать их»_\n\nЛучший сервис по продаже цифровых товаров.\n⚡️ Моментальная выдача 24/7\n🛡 100% защита сделок от блокировок\n\n📊 Нас уже: `{users}` чел. | Успешных сделок за сегодня: `{deals}`\n\nВыбирай нужный раздел ниже 👇",
        "msg_about": "ℹ️ *EPG MARKET — Бот для продажи игровой валюты*\n\n━━━━━━━━━━━━━━━━━━━━\n🧩 *Что умеет этот бот:*\n\n🛒 *Каталог товаров*\nПокупатель выбирает категорию, затем сервер — всё через удобные кнопки.\n\n🧮 *Калькулятор заказа*\nВвод нужного количества виртов — бот сам считает сумму и формирует заказ.\n\n💳 *Оплата*\nКарта / СБП или CryptoBot (USDT, TON).\n\n👤 *Личный кабинет*\nID, статус, история покупок, реферальная ссылка.\n\n━━━━━━━━━━━━━━━━━━━━\n⚙️ *Технический стек:*\n• Python 3.12 + aiogram 3\n• FSM (машина состояний)\n• База данных SQLite\n\n💰 *Стоимость разработки: от 3 000 ₽*",
        "msg_profile": "👤 **Профиль: @{username}**\n\n🔑 ID аккаунта: `{user_id}`\n💎 Статус: `VIP Покупатель`\n\n🛒 Совершено покупок: 0\n💸 Сумма покупок: 0 ₽\n🎁 Персональная скидка: 0%\n_(Скидка 5% активируется от 10.000 ₽)_\n\n🔗 **Реферальная система**\nТвоя ссылка: `https://t.me/{bot_name}?start={user_id}`\n👥 Приглашено: 0 чел.\n💰 Заработано с рефералов: 0 ₽",
        "msg_rules": "📜 **Правила EPG MARKET**\n\n1. Выдача валюты происходит автоматически в течение 5-20 минут.\n2. Все сделки проводятся строго внутри игры через безопасные механики.\n3. Любые попытки обмана системы приводят к перманентному бану.\n4. Поддержка работает 24/7 и отвечает в порядке очереди.\n\n❗️ _Совершая покупку, вы автоматически соглашаетесь с правилами._",
        "msg_catalog": "📂 Выберите категорию:",
        "msg_servers": "🌐 Выберите сервер:",
        "msg_enter_sum": "✍️ Введите количество виртов (минимум 500000):",
        "msg_order_created": "🧾 **Заказ #{order_id}**\nКоличество: {amount}\n💰 К оплате: {price} ₽\nВыберите метод оплаты:",
        "msg_pay_check": "⏳ Заявка на проверке. Ожидайте подтверждения."
    },
    "en": {
        "btn_catalog": "🛒 Catalog", "btn_profile": "👤 Profile", "btn_rules": "📜 Rules",
        "btn_lang": "🇷🇺 Язык", "btn_back": "🔙 Back", "btn_support": "💬 Support",
        "btn_reviews": "⭐️ Reviews", "btn_funpay": "🛒 Order on FunPay", "btn_about": "ℹ️ About / For Developers",
        
        "msg_main": "🗂 *PORTFOLIO — DEMO BOT*\n_This is a demo version. Purchases do not work._\n━━━━━━━━━━━━━━━━━━━━\n\n🏙 **EPG MARKET**\n_«To live is to do things, not to acquire them»_\n\nThe best digital goods marketplace.\n⚡️ Instant delivery 24/7\n🛡 100% safe trades, no bans\n\n📊 Users: `{users}` | Deals today: `{deals}`\n\nChoose a section below 👇",
        "msg_about": "ℹ️ *EPG MARKET — Game Currency Bot*\n\n━━━━━━━━━━━━━━━━━━━━\n🧩 *Core Features:*\n\n🛒 *Product Catalog*\nCategory and server selection via inline buttons.\n\n🧮 *Order Calculator*\nEnter amount — bot calculates price and generates order ID.\n\n💳 *Payment*\nBank Card or CryptoBot (USDT, TON).\n\n👤 *Personal Profile*\nUser ID, status, purchase history, referral link.\n\n━━━━━━━━━━━━━━━━━━━━\n⚙️ *Tech Stack:*\n• Python 3.12 + aiogram 3\n• FSM (Finite State Machine)\n• SQLite Database\n\n💰 *Price: from $30*",
        "msg_profile": "👤 **Profile: @{username}**\n\n🔑 Account ID: `{user_id}`\n💎 Status: `VIP Buyer`\n\n🛒 Total purchases: 0\n💸 Spent amount: 0 ₽\n🎁 Personal discount: 0%\n_(5% discount activates from 10,000 ₽)_\n\n🔗 **Referral System**\nYour link: `https://t.me/{bot_name}?start={user_id}`\n👥 Invited: 0 users\n💰 Earned from referrals: 0 ₽",
        "msg_rules": "📜 **EPG MARKET Rules**\n\n1. Currency is delivered automatically within 5-20 minutes.\n2. All trades are conducted strictly in-game via safe mechanics.\n3. Any attempts to cheat the system will result in a permanent ban.\n4. Support works 24/7 and answers in queue order.\n\n❗️ _By making a purchase, you automatically agree to the rules._",
        "msg_catalog": "📂 Choose a category:",
        "msg_servers": "🌐 Choose a server:",
        "msg_enter_sum": "✍️ Enter amount of virts (min 500,000):",
        "msg_order_created": "🧾 **Order #{order_id}**\nAmount: {amount}\n💰 To pay: {price} ₽\nChoose payment method:",
        "msg_pay_check": "⏳ Order is verifying. Please wait."
    }
}

class OrderFlow(StatesGroup):
    amount = State()

class LocalizationMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        user = data.get("event_from_user")
        if not user:
            return await handler(event, data)

        db = data.get("db")
        await db.execute('INSERT INTO users (user_id) VALUES (?) ON CONFLICT(user_id) DO NOTHING', (user.id,))
        await db.commit()
        
        async with db.execute('SELECT language FROM users WHERE user_id = ?', (user.id,)) as cur:
            res = await cur.fetchone()
            user_lang = res[0] if res else 'en' 

        def _(key: str, **kwargs) -> str:
            text = LOCALES.get(user_lang, LOCALES["en"]).get(key, f"[{key}]")
            return text.format(**kwargs) if kwargs else text

        data['lang'] = user_lang
        data['_'] = _
        
        return await handler(event, data)

dp = Dispatcher()

def get_main_keyboard(_):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=_("btn_catalog"), callback_data="nav_catalog")],
        [InlineKeyboardButton(text=_("btn_profile"), callback_data="nav_profile"), 
         InlineKeyboardButton(text=_("btn_rules"), callback_data="nav_rules")],
        [InlineKeyboardButton(text=_("btn_lang"), callback_data="toggle_lang")],
        [InlineKeyboardButton(text=_("btn_support"), url=SUPPORT_LINK), 
         InlineKeyboardButton(text=_("btn_reviews"), url=REVIEWS_LINK)],
        [InlineKeyboardButton(text=_("btn_funpay"), url=FUNPAY_LINK)],
        [InlineKeyboardButton(text=_("btn_about"), callback_data="nav_about")]
    ])

@dp.message(CommandStart())
async def handle_start(message: Message, state: FSMContext, _):
    await state.clear()
    users, deals = random.randint(3400, 3600), random.randint(120, 150)
    await message.answer_photo(
        photo=FSInputFile(IMAGE_PATH), 
        caption=_("msg_main", users=users, deals=deals), 
        reply_markup=get_main_keyboard(_), 
        parse_mode="Markdown"
    )

@dp.callback_query(F.data == "toggle_lang")
async def handle_lang_toggle(call: CallbackQuery, db: aiosqlite.Connection, lang: str, _):
    await call.answer()
    new_lang = "ru" if lang == "en" else "en"
    await db.execute("UPDATE users SET language = ? WHERE user_id = ?", (new_lang, call.from_user.id))
    await db.commit()
    
    def new_i18n(key: str, **kwargs):
        text = LOCALES[new_lang].get(key, f"[{key}]")
        return text.format(**kwargs) if kwargs else text

    users, deals = random.randint(3400, 3600), random.randint(120, 150)
    with suppress(TelegramBadRequest):
        await call.message.edit_caption(
            caption=new_i18n("msg_main", users=users, deals=deals), 
            reply_markup=get_main_keyboard(new_i18n), 
            parse_mode="Markdown"
        )

@dp.callback_query(F.data == "nav_main")
async def handle_nav_main(call: CallbackQuery, state: FSMContext, _):
    await call.answer()
    await state.clear()
    with suppress(TelegramBadRequest):
        await call.message.delete()
        
    users, deals = random.randint(3400, 3600), random.randint(120, 150)
    await call.message.answer_photo(
        photo=FSInputFile(IMAGE_PATH), 
        caption=_("msg_main", users=users, deals=deals), 
        reply_markup=get_main_keyboard(_), 
        parse_mode="Markdown"
    )

@dp.callback_query(F.data == "nav_about")
async def handle_about(call: CallbackQuery, _):
    await call.answer()
    with suppress(TelegramBadRequest):
        await call.message.delete()
        
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=_("btn_support"), url=SUPPORT_LINK)],
        [InlineKeyboardButton(text=_("btn_funpay"), url=FUNPAY_LINK)],
        [InlineKeyboardButton(text=_("btn_back"), callback_data="nav_main")]
    ])
    await call.message.answer(_("msg_about"), parse_mode="Markdown", reply_markup=markup)

@dp.callback_query(F.data == "nav_profile")
async def handle_profile(call: CallbackQuery, _):
    await call.answer()
    user_id = call.from_user.id
    username = call.from_user.username or "User"
    bot_info = await call.bot.me()
    
    with suppress(TelegramBadRequest):
        await call.message.delete()
        
    markup = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=_("btn_back"), callback_data="nav_main")]])
    await call.message.answer(
        _("msg_profile", username=username, user_id=user_id, bot_name=bot_info.username), 
        reply_markup=markup, 
        parse_mode="Markdown", 
        disable_web_page_preview=True
    )

@dp.callback_query(F.data == "nav_rules")
async def handle_rules(call: CallbackQuery, _):
    await call.answer()
    with suppress(TelegramBadRequest):
        await call.message.delete()
        
    markup = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=_("btn_back"), callback_data="nav_main")]])
    await call.message.answer(_("msg_rules"), reply_markup=markup, parse_mode="Markdown")

@dp.callback_query(F.data == "nav_catalog")
async def handle_catalog(call: CallbackQuery, _):
    await call.answer()
    with suppress(TelegramBadRequest):
        await call.message.delete()
        
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💰 Currency", callback_data="cat_money"), 
         InlineKeyboardButton(text=_("btn_back"), callback_data="nav_main")]
    ])
    await call.message.answer(_("msg_catalog"), reply_markup=markup, parse_mode="Markdown")

@dp.callback_query(F.data == "cat_money")
async def handle_servers(call: CallbackQuery, _):
    await call.answer()
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Arizona RP", callback_data="srv_arizona")],
        [InlineKeyboardButton(text=_("btn_back"), callback_data="nav_catalog")]
    ])
    await call.message.edit_text(_("msg_servers"), reply_markup=markup, parse_mode="Markdown")

@dp.callback_query(F.data.startswith("srv_"))
async def handle_server_selection(call: CallbackQuery, state: FSMContext, _):
    await call.answer()
    with suppress(TelegramBadRequest):
        await call.message.delete()
        
    msg = await call.message.answer(
        _("msg_enter_sum"), 
        parse_mode="Markdown", 
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=_("btn_back"), callback_data="nav_main")]])
    )
    await state.update_data(msg_id=msg.message_id)
    await state.set_state(OrderFlow.amount)

@dp.message(OrderFlow.amount)
async def handle_amount_input(message: Message, state: FSMContext, _):
    data = await state.get_data()
    
    with suppress(TelegramBadRequest):
        if msg_id := data.get("msg_id"): 
            await message.bot.delete_message(message.chat.id, msg_id)
        await message.delete()

    val = message.text.replace(" ", "").strip()
    if not val.isdigit() or int(val) < 500000:
        msg = await message.answer(_("msg_enter_sum"))
        await state.update_data(msg_id=msg.message_id)
        return

    amount = int(val)
    price = int(amount * (90 / 1000000))
    order_id = random.randint(100000, 999999) 
    
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💳 Card / Crypto", callback_data="pay_done")]
    ])
    await message.answer(
        _("msg_order_created", order_id=order_id, amount=amount, price=price), 
        reply_markup=markup, 
        parse_mode="Markdown"
    )
    await state.clear()

@dp.callback_query(F.data == "pay_done")
async def handle_payment_check(call: CallbackQuery, _):
    await call.answer()
    markup = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=_("btn_back"), callback_data="nav_main")]])
    await call.message.edit_text(_("msg_pay_check"), reply_markup=markup, parse_mode="Markdown")

async def init_db() -> aiosqlite.Connection:
    db = await aiosqlite.connect(DB_PATH)
    await db.execute('CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, language TEXT DEFAULT "en")')
    await db.commit()
    return db

async def main():
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN is missing. Check your .env file.")
        return

    db_conn = await init_db()
    dp.workflow_data.update({"db": db_conn})
    dp.update.middleware(LocalizationMiddleware())

    session = AiohttpSession(proxy=PROXY_URL) if PROXY_URL else None
    bot = Bot(token=BOT_TOKEN, session=session) if session else Bot(token=BOT_TOKEN)
    
    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("Bot application started successfully")
    
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        await db_conn.close()

if __name__ == "__main__":
    try: 
        asyncio.run(main())
    except KeyboardInterrupt: 
        logger.info("Application stopped gracefully by user")