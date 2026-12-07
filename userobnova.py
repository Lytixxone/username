import sqlite3
import re
import time
import random
import telebot
from telebot import types

# ==================== ТОКЕН ====================
TOKEN_PART1 = "8650713388:"
TOKEN_PART2 = "AAFbY_4Drg29xAJSYwi1qu7C3x_0q7C3tEY"
bot = telebot.TeleBot(TOKEN_PART1 + TOKEN_PART2)

ADMIN_USERNAME = "lytixx"
BOT_USERNAME = "твой_бот_username"  # <-- ЗАМЕНИ НА СВОЙ (без @), чтобы кнопка вела в ЛС

# ==================== БАЗА ====================
conn = sqlite3.connect("via_game.db", check_same_thread=False, timeout=30)
conn.execute("""CREATE TABLE IF NOT EXISTS users(
    tg_id INTEGER PRIMARY KEY, username TEXT, coins INTEGER DEFAULT 1000
)""")
conn.execute("""CREATE TABLE IF NOT EXISTS inventory(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tg_id INTEGER, item TEXT UNIQUE, item_type TEXT, price INTEGER
)""")
conn.commit()

# ==================== ДАННЫЕ ====================
KNOWN_NICKS = {
    "@durov": ("мега", 99000000),
    "@lytixx": ("мега", 99000000),
    "@developer": ("мифический", 50000000),
    "@telegram": ("мифический", 25000000),
    "@botfather": ("мифический", 20000000),
}

RARITIES = {
    "обычный": {"emoji": "⚪", "price": 100},
    "редкий": {"emoji": "🔵", "price": 500},
    "эпический": {"emoji": "🟣", "price": 2000},
    "легендарный": {"emoji": "🟡", "price": 10000},
    "мифический": {"emoji": "🔴", "price": 50000},
    "мега": {"emoji": "💎", "price": 99000000},
}

def get_rarity_and_price(u):
    u_lower = u.lower()
    if u_lower in KNOWN_NICKS:
        return KNOWN_NICKS[u_lower]
    name = u_lower.lstrip('@')
    L = len(name)
    if not re.fullmatch(r"[a-z]+", name):
        return ("редкий", 500) if L <= 3 else ("обычный", 100)
    if L <= 3: return ("мифический", 50000)
    if L <= 4: return ("легендарный", 10000)
    if L <= 5: return ("эпический", 2000)
    if L <= 7: return ("редкий", 500)
    return ("обычный", 100)

def is_admin(tg_id):
    r = conn.execute("SELECT username FROM users WHERE tg_id=?", (tg_id,)).fetchone()
    if r and r[0] and r[0].lower() == ADMIN_USERNAME.lower():
        return True
    return False

# ==================== VIA (INLINE) РЕЖИМ ====================
@bot.inline_handler(func=lambda query: len(query.query) > 0)
def inline_handler(query):
    text = query.query.strip()
    
    # 1. Взять Юз
    if text.startswith('@') or text.lower().startswith('взять'):
        nick = text.replace('взять', '').strip()
        if not nick.startswith('@'): nick = '@' + nick
        
        if not re.fullmatch(r'@[a-zA-Z0-9_]{3,32}', nick):
            return bot.answer_inline_query(query.id, [], cache_time=1)
        
        rar, price = get_rarity_and_price(nick)
        emoji = RARITIES[rar]["emoji"]
        
        deep_link = f"https://t.me/{BOT_USERNAME}?start=take_{nick[1:]}"
        
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("💾 Сохранить в ЛС", url=deep_link))
        
        result = types.InlineQueryResultArticle(
            id='1',
            title=f"{emoji} {nick} — {rar}",
            description=f"Стоимость: {price:,} монет. Нажми, чтобы отправить в чат.",
            input_message_content=types.InputTextMessageContent(
                message_text=f"{emoji} <b>{nick}</b>\nРедкость: {rar}\nСтоимость: {price:,} монет\n\nНажми кнопку ниже, чтобы забрать его в бота!",
                parse_mode="HTML"
            ),
            reply_markup=markup
        )
        bot.answer_inline_query(query.id, [result], cache_time=1)
        return

    # 2. Пепе (тестовый NFT)
    if text.lower().startswith('пепе') or text.lower().startswith('pepe'):
        num_str = text.replace('пепе', '').replace('pepe', '').strip()
        num = int(num_str) if num_str.isdigit() else random.randint(1, 3000)
        item = f"t.me/nft/PlushPepe-{num}"
        price = 1000000
        
        deep_link = f"https://t.me/{BOT_USERNAME}?start=take_pepe_{num}"
        
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("💾 Сохранить в ЛС", url=deep_link))
        
        result = types.InlineQueryResultArticle(
            id='2',
            title=f"🐸 PlushPepe-{num}",
            description=f"Стоимость: {price:,} монет. Нажми, чтобы отправить в чат.",
            input_message_content=types.InputTextMessageContent(
                message_text=f"🐸 <b>PlushPepe-{num}</b>\nЦена: {price:,} монет\n\nНажми кнопку ниже, чтобы забрать его в бота!",
                parse_mode="HTML"
            ),
            reply_markup=markup
        )
        bot.answer_inline_query(query.id, [result], cache_time=1)
        return

# ==================== ЛС: СТАРТ И СОХРАНЕНИЕ ====================
@bot.message_handler(commands=['start'])
def start(m):
    if m.chat.type != "private": return
    
    tg_id = m.from_user.id
    username = m.from_user.username or m.from_user.first_name
    
    if not conn.execute("SELECT * FROM users WHERE tg_id=?", (tg_id,)).fetchone():
        conn.execute("INSERT INTO users(tg_id, username) VALUES(?,?)", (tg_id, username))
        conn.commit()

    args = m.text.split()
    if len(args) > 1:
        param = args[1]
        
        # Сохранение Юза из VIA
        if param.startswith("take_"):
            nick = "@" + param[5:]
            rar, price = get_rarity_and_price(nick)
            
            if conn.execute("SELECT * FROM inventory WHERE item=?", (nick,)).fetchone():
                return bot.send_message(m.chat.id, f"❌ {nick} уже кем-то занят.")
            
            conn.execute("INSERT INTO inventory(tg_id, item, item_type, price) VALUES(?,?,?,?)", (tg_id, nick, "user", price))
            conn.commit()
            
            bot.send_message(m.chat.id, f"✅ Ты забрал <b>{nick}</b> ({rar}) в свой инвентарь!", parse_mode="HTML")
            show_main_menu(m.chat.id)
            return
            
        # Сохранение Пепе
        if param.startswith("take_pepe_"):
            num = param[10:]
            item = f"t.me/nft/PlushPepe-{num}"
            
            if conn.execute("SELECT * FROM inventory WHERE item=?", (item,)).fetchone():
                return bot.send_message(m.chat.id, f"❌ {item} уже занят.")
                
            conn.execute("INSERT INTO inventory(tg_id, item, item_type, price) VALUES(?,?,?,?)", (tg_id, item, "nft", 1000000))
            conn.commit()
            
            bot.send_message(m.chat.id, f"✅ Ты забрал <b>{item}</b> в свой инвентарь!", parse_mode="HTML")
            show_main_menu(m.chat.id)
            return

    bot.send_message(m.chat.id, f"Добро пожаловать в игру!\n\nНапиши <code>@{BOT_USERNAME} @durov</code> в любом чате, чтобы проверить и забрать ник.", parse_mode="HTML")
    show_main_menu(m.chat.id)

def show_main_menu(chat_id):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("🎒 Инвентарь", "🪙 Баланс")
    markup.add("⚙️ Админка") # Кнопка появится, но если не админ - выдаст ошибку
    bot.send_message(chat_id, "Главное меню:", reply_markup=markup)

# ==================== ЛС: ИНВЕНТАРЬ ====================
@bot.message_handler(func=lambda m: m.text == "🎒 Инвентарь")
def show_inventory(m):
    tg_id = m.from_user.id
    items = conn.execute("SELECT item, item_type, price FROM inventory WHERE tg_id=?", (tg_id,)).fetchall()
    
    if not items:
        return bot.send_message(m.chat.id, "Твой инвентарь пуст. Забирай ники через VIA-режим в чатах.")
    
    markup = types.InlineKeyboardMarkup()
    for item, typ, price in items:
        markup.add(types.InlineKeyboardButton(f"{item} ({price:,})", callback_data=f"showitem_{item}"))
    
    bot.send_message(m.chat.id, "Выбери предмет из инвентаря, чтобы показать:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("showitem_"))
def show_item(call):
    item = call.data.split("_", 1)[1]
    tg_id = call.from_user.id
    
    row = conn.execute("SELECT item_type, price FROM inventory WHERE tg_id=? AND item=?", (tg_id, item)).fetchone()
    if not row: return bot.answer_callback_query(call.id, "Предмет не найден.")
    
    typ, price = row
    if typ == "user":
        rar, _ = get_rarity_and_price(item)
        text = f"👤 <b>{item}</b>\nРедкость: {rar}\nСтоимость: {price:,} 🪙"
    else:
        text = f"🖼 <b>{item}</b>\nСтоимость: {price:,} 🪙"
        
    bot.send_message(call.message.chat.id, text, parse_mode="HTML")
    bot.answer_callback_query(call.id)

# ==================== БАЛАНС ====================
@bot.message_handler(func=lambda m: m.text == "🪙 Баланс")
def show_balance(m):
    coins = conn.execute("SELECT coins FROM users WHERE tg_id=?", (m.from_user.id,)).fetchone()[0]
    bot.send_message(m.chat.id, f"💰 Твой баланс: <b>{coins:,}</b> монет", parse_mode="HTML")

# ==================== АДМИНКА ====================
@bot.message_handler(func=lambda m: m.text == "⚙️ Админка")
def admin_panel(m):
    if not is_admin(m.from_user.id):
        return bot.send_message(m.chat.id, "❌ У тебя нет прав.")
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("Выдать монеты", callback_data="admin_give"))
    markup.add(types.InlineKeyboardButton("Забрать предмет", callback_data="admin_take"))
    bot.send_message(m.chat.id, "Админ-панель:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "admin_give")
def admin_give(call):
    if not is_admin(call.from_user.id): return
    user_states[call.from_user.id] = "waiting_admin_give"
    bot.send_message(call.message.chat.id, "Введи ID юзера и сумму через пробел:\n(например: 123456789 5000)")

@bot.callback_query_handler(func=lambda call: call.data == "admin_take")
def admin_take(call):
    if not is_admin(call.from_user.id): return
    user_states[call.from_user.id] = "waiting_admin_take"
    bot.send_message(call.message.chat.id, "Введи ID юзера и ник/NFT через пробел:\n(например: 123456789 @durov)")

user_states = {}

@bot.message_handler(func=lambda m: m.from_user.id in user_states)
def handle_admin_input(m):
    state = user_states[m.from_user.id]
    try:
        if state == "waiting_admin_give":
            parts = m.text.split()
            uid, amount = int(parts[0]), int(parts[1])
            conn.execute("UPDATE users SET coins = coins + ? WHERE tg_id=?", (amount, uid))
            conn.commit()
            bot.send_message(m.chat.id, f"✅ Выдано {amount:,} монет юзеру {uid}.")
            
        elif state == "waiting_admin_take":
            parts = m.text.split()
            uid, item = int(parts[0]), parts[1]
            conn.execute("DELETE FROM inventory WHERE tg_id=? AND item=?", (uid, item))
            conn.commit()
            bot.send_message(m.chat.id, f"✅ Забран предмет {item} у юзера {uid}.")
            
        del user_states[m.from_user.id]
    except Exception as e:
        bot.send_message(m.chat.id, f"Ошибка формата: {e}")
        del user_states[m.from_user.id]

# ==================== ЗАПУСК ====================
if __name__ == "__main__":
    print("VIA Бот запущен...")
    bot.infinity_polling(timeout=60, long_polling_timeout=60)