import os, json
from pathlib import Path
import telebot
from flask import Flask, request
from telebot import types

from dotenv import load_dotenv
load_dotenv()

TOKEN = os.getenv('BOT_TOKEN', '').strip()
if not TOKEN:
    raise SystemExit('Не найден BOT_TOKEN. Запусти бота через команду с вводом токена.')
bot = telebot.TeleBot(TOKEN)
BASE = Path(__file__).parent
ADMIN_USERNAME = 'mranonim777'
ADMIN_FILE = BASE / 'admin_chat_id.txt'
CARTS = {}
SESSIONS = {}

PRODUCTS = [
    {'id':'adidas_retro','name':'adidas Retro — Burgundy','price':4090,'size':'39','desc':'Бордовые кроссовки adidas с контрастными деталями. Стильная пара для повседневных образов.','photos':['adidas_burgundy_1.jpg','adidas_burgundy_2.jpg']},
    {'id':'black_jeans','name':'Чёрные джинсы с деталями','price':3590,'size':'S/M','desc':'Чёрные джинсы с эффектными деталями и уличным характером.','photos':['jeans_black_distressed_1.jpg','jeans_black_distressed_2.jpg']},
    {'id':'zara_jeans','name':'Zara — чёрные джинсы','price':2590,'size':'XS/S','desc':'Чёрные джинсы Zara — лаконичная база для повседневного гардероба.','photos':['jeans_faded_1.jpg','jeans_faded_2.jpg']},
    {'id':'blue_jeans','name':'Голубые джинсы','price':990,'size':'XS','desc':'Голубые джинсы на каждый день.','photos':['jeans_blue_1.jpg','jeans_blue_2.jpg']},
    {'id':'northland','name':'Northland — чёрная куртка','price':5599,'size':'S / 44–46 RU','desc':'Чёрная куртка Northland. Практичный вариант для прохладной погоды.','photos':['northland_jacket.jpg','northland_label.jpg']},
    {'id':'adidas_black','name':'adidas — чёрные кроссовки','price':4090,'size':'Уточняется','desc':'Чёрные кроссовки adidas. Размер уточняется перед заказом.','photos':['adidas_black_1.jpg','adidas_black_2.jpg']},
    {'id':'levis','name':"Levi's 512 — тёмный деним",'price':1290,'size':'Уточняется','desc':'Тёмно-синие джинсы Levi’s 512. Размер и замеры уточняются перед заказом.','photos':['levis_back.jpg']},
]

def money(n): return f'{n:,}'.replace(',', ' ') + ' ₽'
def get_admin():
    try: return int(ADMIN_FILE.read_text().strip())
    except Exception: return None
def save_admin(cid): ADMIN_FILE.write_text(str(cid))
def home_kb():
    kb=types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row('🛍 Каталог','🛒 Корзина')
    kb.row('📦 Мои заказы','💬 Поддержка')
    return kb
def product_kb(p):
    kb=types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton('🛒 В корзину',callback_data='add:'+p['id']))
    return kb
def find_product(pid): return next((p for p in PRODUCTS if p['id']==pid),None)
def show_product(chat_id,p):
    media=[]
    for fname in p['photos']:
        path=BASE/'images'/fname
        if path.exists(): media.append(open(path,'rb'))
    caption=f"🖤 {p['name']}\n\n💰 Цена: {money(p['price'])}\n📏 Размер: {p['size']}\n\n{p['desc']}"
    try:
        if len(media)>1:
            bot.send_media_group(chat_id, [types.InputMediaPhoto(m, caption=caption if i==0 else None) for i,m in enumerate(media)])
        elif len(media)==1:
            bot.send_photo(chat_id,media[0],caption=caption,reply_markup=product_kb(p))
        else:
            bot.send_message(chat_id,caption,reply_markup=product_kb(p))
    finally:
        for f in media: f.close()
    # Separate add button so it is always available below photo gallery.
    bot.send_message(chat_id,'Добавить этот товар в корзину?',reply_markup=product_kb(p))
def show_catalog(chat_id):
    bot.send_message(chat_id,'🛍 КАТАЛОГ MODERN SWAP\nВыбери товар:',reply_markup=home_kb())
    kb=types.InlineKeyboardMarkup()
    for p in PRODUCTS: kb.add(types.InlineKeyboardButton(f"{p['name']} — {money(p['price'])}",callback_data='view:'+p['id']))
    bot.send_message(chat_id,'Коллекция магазина:',reply_markup=kb)
def show_cart(chat_id):
    cart=CARTS.get(chat_id,{})
    if not cart:
        bot.send_message(chat_id,'🛒 Корзина пока пуста. Загляни в каталог!',reply_markup=home_kb()); return
    lines=[]; total=0; kb=types.InlineKeyboardMarkup()
    for pid,qty in cart.items():
        p=find_product(pid)
        if not p: continue
        total+=p['price']*qty
        lines.append(f"• {p['name']} × {qty} — {money(p['price']*qty)}")
        kb.row(types.InlineKeyboardButton('− '+p['name'][:18],callback_data='minus:'+pid),types.InlineKeyboardButton('+',callback_data='add:'+pid))
    kb.add(types.InlineKeyboardButton('📦 Оформить заказ',callback_data='checkout'))
    bot.send_message(chat_id,'🛒 ТВОЯ КОРЗИНА\n\n'+'\n'.join(lines)+f'\n\n💰 Итого: {money(total)}',reply_markup=kb)

@bot.message_handler(commands=['start'])
def start(m):
    if (m.from_user.username or '').lower()==ADMIN_USERNAME.lower(): save_admin(m.chat.id)
    bot.send_message(m.chat.id,'🖤 MODERN SWAP\n\nДобро пожаловать в магазин!\nОдежда • Обувь • Аксессуары\n\nВыбирай товары в каталоге 👇',reply_markup=home_kb())
    show_catalog(m.chat.id)

@bot.message_handler(commands=['catalog'])
def catalog_cmd(m): show_catalog(m.chat.id)
@bot.message_handler(commands=['cart'])
def cart_cmd(m): show_cart(m.chat.id)
@bot.message_handler(func=lambda m: m.text=='🛍 Каталог')
def catalog_text(m): show_catalog(m.chat.id)
@bot.message_handler(func=lambda m: m.text=='🛒 Корзина')
def cart_text(m): show_cart(m.chat.id)
@bot.message_handler(func=lambda m: m.text=='💬 Поддержка')
def support(m): bot.send_message(m.chat.id,'💬 Продавец: @mranonim777')
@bot.message_handler(func=lambda m: m.text=='📦 Мои заказы')
def orders(m): bot.send_message(m.chat.id,'Чтобы оформить заказ, добавь товары в корзину и нажми «Оформить заказ».')

@bot.callback_query_handler(func=lambda c: True)
def callbacks(c):
    data=c.data or ''; chat=c.message.chat.id
    if data.startswith('view:'):
        p=find_product(data[5:]);
        if p: show_product(chat,p)
    elif data.startswith('add:'):
        pid=data[4:]; p=find_product(pid)
        if p:
            CARTS.setdefault(chat,{})[pid]=CARTS.setdefault(chat,{}).get(pid,0)+1
            bot.answer_callback_query(c.id,'Добавлено в корзину!')
            bot.send_message(chat,f"✅ {p['name']} добавлен в корзину.")
    elif data.startswith('minus:'):
        pid=data[6:]; cart=CARTS.setdefault(chat,{})
        if pid in cart:
            cart[pid]-=1
            if cart[pid]<=0: del cart[pid]
        bot.answer_callback_query(c.id,'Корзина обновлена')
        show_cart(chat)
    elif data=='checkout':
        if not CARTS.get(chat): bot.answer_callback_query(c.id,'Корзина пуста'); return
        SESSIONS[chat]={'step':'name'}
        bot.send_message(chat,'📦 ОФОРМЛЕНИЕ ЗАКАЗА\n\nНапиши своё имя:')
        bot.answer_callback_query(c.id)

@bot.message_handler(func=lambda m: m.chat.id in SESSIONS)
def checkout_steps(m):
    s=SESSIONS[m.chat.id]; step=s['step']
    if step=='name': s['name']=m.text; s['step']='phone'; bot.send_message(m.chat.id,'📱 Напиши номер телефона для связи:')
    elif step=='phone': s['phone']=m.text; s['step']='address'; bot.send_message(m.chat.id,'📍 Напиши город и способ/адрес доставки:')
    elif step=='address':
        s['address']=m.text; cart=CARTS.get(m.chat.id,{})
        lines=[]; total=0
        for pid,qty in cart.items():
            p=find_product(pid)
            if p: lines.append(f"• {p['name']} × {qty} — {money(p['price']*qty)}"); total+=p['price']*qty
        order=(f"🛍 НОВЫЙ ЗАКАЗ MODERN SWAP\n\n👤 Покупатель: {s['name']}\n📱 Телефон: {s['phone']}\n📦 Доставка: {s['address']}\n\n"+'\n'.join(lines)+f"\n\n💰 ИТОГО: {money(total)}\nTelegram: @{m.from_user.username or 'не указан'}")
        admin=get_admin()
        if admin:
            bot.send_message(admin,order)
            bot.send_message(m.chat.id,'✅ Заказ отправлен продавцу! Он свяжется с тобой для подтверждения.',reply_markup=home_kb())
        else:
            bot.send_message(m.chat.id,'Не удалось найти продавца. Напиши @mranonim777 для оформления заказа.',reply_markup=home_kb())
        CARTS[m.chat.id]={}; SESSIONS.pop(m.chat.id,None)


app = Flask(__name__)

@app.route("/")
def home():
    return "MODERN SWAP BOT IS RUNNING!"

import threading
threading.Thread(
    target=lambda: bot.infinity_polling(skip_pending=True),
    daemon=True
).start()
