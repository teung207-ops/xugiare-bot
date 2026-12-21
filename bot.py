# bot.py - BOT TELE QUẢN LÝ NHƯ ADMIN - ĐÃ GẮN TOKEN
import json, os, threading
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from flask import Flask, request, jsonify
from flask_cors import CORS

TOKEN = "9007657399:AAE-Xn7YbWqCgnAobZmka7OCANC2wHCWOBI"
ADMIN_CHAT_ID = "5329815980"

DB_FILE = "db.json"
def load_db():
    if not os.path.exists(DB_FILE):
        return {"dons": {}, "users": {}, "bal": {}}
    try:
        with open(DB_FILE, encoding="utf-8") as f:
            return json.load(f)
    except:
        return {"dons": {}, "users": {}, "bal": {}}
def save_db(db):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)

db = load_db()
app_bot = None

flask_app = Flask(__name__)
CORS(flask_app)

@flask_app.route("/")
def home():
    return "Bot XUGIARE đang chạy!"

@flask_app.route("/api/don-moi", methods=["POST"])
def don_moi():
    global db
    data = request.json
    ma = data.get("maDon")
    db["dons"][ma] = data
    db["dons"][ma]["step"] = 2
    save_db(db)
    text = f"🔥 ĐƠN MỚI - {ma}\n👤 Khách: {data.get('user')}\n🎵 TikTok: {data.get('idTik')}\n🪙 {data.get('xu')} Xu\n💰 {data.get('tien')}\n🖥️ Server {data.get('sv')}\n⏰ {data.get('time')}"
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Duyệt thành công", callback_data=f"duyet:{ma}")],
        [InlineKeyboardButton("❌ Hủy + Hoàn tiền", callback_data=f"huy:{ma}")],
        [InlineKeyboardButton("📋 Xem đơn", callback_data=f"xem:{ma}")]
    ])
    import asyncio
    async def send():
        try:
            # Gửi kèm avatar nếu có
            avt = data.get("avt", "")
            if avt and avt.startswith("http"):
                await app_bot.bot.send_photo(chat_id=ADMIN_CHAT_ID, photo=avt, caption=text, reply_markup=kb)
            else:
                await app_bot.bot.send_message(chat_id=ADMIN_CHAT_ID, text=text, reply_markup=kb)
        except Exception as e:
            print("Lỗi gửi Tele:", e)
            await app_bot.bot.send_message(chat_id=ADMIN_CHAT_ID, text=text, reply_markup=kb)
    threading.Thread(target=lambda: asyncio.run(send())).start()
    return jsonify({"ok": True})

@flask_app.route("/api/lay-don/<user>", methods=["GET"])
def lay_don(user):
    dons = [d for d in db["dons"].values() if d.get("user")==user]
    return jsonify(dons)

@flask_app.route("/api/so-du/<user>", methods=["GET"])
def lay_sodu(user):
    return jsonify({"bal": db["bal"].get(user, 0)})

def run_flask():
    port = int(os.environ.get("PORT", 5000))
    flask_app.run(host="0.0.0.0", port=port)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Chào Admin!\n\nBot quản lý đơn XUGIARE\n\nLệnh:\n/donhang - Xem đơn đang chờ\n/duyet DH123456 - Duyệt đơn\n/huy DH123456 - Hủy + Hoàn tiền\n/sodu ten_user - Xem số dư\n/cong ten_user 100000 - Cộng tiền\n/tru ten_user 50000 - Trừ tiền"
    )

async def donhang(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cho = [d for d in db["dons"].values() if d.get("step")==2 or d.get("step")==1]
    if not cho:
        await update.message.reply_text("✅ Không có đơn nào đang chờ!")
        return
    for d in cho:
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Duyệt", callback_data=f"duyet:{d['maDon']}"), InlineKeyboardButton("❌ Hủy + Hoàn", callback_data=f"huy:{d['maDon']}")]
        ])
        await update.message.reply_text(
            f"📦 {d['maDon']}\n👤 {d['user']} | 🎵 {d['idTik']}\n🪙 {d['xu']} Xu - 💰 {d['tien']}\nTrạng thái: Đang xử lý",
            reply_markup=kb
        )

async def duyet_don(ma, update=None, context=None):
    global db
    d = db["dons"].get(ma)
    if not d:
        if update and update.message: await update.message.reply_text(f"❌ Không tìm thấy đơn {ma}")
        return
    d["step"] = 3
    save_db(db)
    text = f"✅ ĐÃ DUYỆT THÀNH CÔNG\nMã: {ma}\n👤 {d['user']}\n🎵 {d['idTik']}\n🪙 {d['xu']} Xu"
    if context:
        await context.bot.send_message(chat_id=ADMIN_CHAT_ID, text=text)
    if update and update.callback_query:
        await update.callback_query.answer("✅ Đã duyệt!")
        try: await update.callback_query.edit_message_caption(caption=text)
        except: await update.callback_query.edit_message_text(text)

async def huy_don(ma, update=None, context=None):
    global db
    d = db["dons"].get(ma)
    if not d:
        if update and update.message: await update.message.reply_text(f"❌ Không tìm thấy đơn {ma}")
        return
    d["step"] = 0
    tien_so = int(''.join(filter(str.isdigit, str(d.get('tien','0')))) or 0)
    u = d.get('user')
    db["bal"][u] = db["bal"].get(u, 0) + tien_so
    save_db(db)
    text = f"❌ ĐÃ HỦY + HOÀN TIỀN\nMã: {ma}\n👤 {u}\n🎵 {d['idTik']}\n💰 Đã hoàn: {tien_so:,}đ\nSố dư mới: {db['bal'][u]:,}đ"
    if context:
        await context.bot.send_message(chat_id=ADMIN_CHAT_ID, text=text)
    if update and update.callback_query:
        await update.callback_query.answer("❌ Đã hủy + Hoàn tiền!")
        try: await update.callback_query.edit_message_caption(caption=text)
        except: await update.callback_query.edit_message_text(text)

async def duyet_lenh(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args: await update.message.reply_text("Dùng: /duyet DH123456"); return
    await duyet_don(context.args[0], update, context)
async def huy_lenh(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args: await update.message.reply_text("Dùng: /huy DH123456"); return
    await huy_don(context.args[0], update, context)

async def nut_bam(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    data = q.data
    if data.startswith("duyet:"):
        await duyet_don(data.split(":")[1], update, context)
    elif data.startswith("huy:"):
        await huy_don(data.split(":")[1], update, context)
    elif data.startswith("xem:"):
        ma = data.split(":")[1]
        d = db["dons"].get(ma)
        if d:
            await q.answer()
            await q.message.reply_text(f"📋 Chi tiết {ma}\n{json.dumps(d, ensure_ascii=False, indent=2)}")

async def sodu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args: await update.message.reply_text("Dùng: /sodu ten_user"); return
    u = context.args[0]
    await update.message.reply_text(f"👤 {u}\n💰 Số dư: {db['bal'].get(u,0):,}đ")

async def cong(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 2: await update.message.reply_text("Dùng: /cong ten_user 100000"); return
    u = context.args[0]; t = int(context.args[1])
    db["bal"][u] = db["bal"].get(u,0) + t; save_db(db)
    await update.message.reply_text(f"✅ Đã cộng {t:,}đ cho {u}\nSố dư mới: {db['bal'][u]:,}đ")

async def tru(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 2: await update.message.reply_text("Dùng: /tru ten_user 50000"); return
    u = context.args[0]; t = int(context.args[1])
    db["bal"][u] = max(0, db["bal"].get(u,0) - t); save_db(db)
    await update.message.reply_text(f"✅ Đã trừ {t:,}đ của {u}\nSố dư mới: {db['bal'][u]:,}đ")

def main():
    global app_bot
    threading.Thread(target=run_flask, daemon=True).start()
    app_bot = Application.builder().token(TOKEN).build()
    app_bot.add_handler(CommandHandler("start", start))
    app_bot.add_handler(CommandHandler("donhang", donhang))
    app_bot.add_handler(CommandHandler("duyet", duyet_lenh))
    app_bot.add_handler(CommandHandler("huy", huy_lenh))
    app_bot.add_handler(CommandHandler("sodu", sodu))
    app_bot.add_handler(CommandHandler("cong", cong))
    app_bot.add_handler(CommandHandler("tru", tru))
    app_bot.add_handler(CallbackQueryHandler(nut_bam))
    print("Bot đang chạy...")
    app_bot.run_polling()

if __name__ == "__main__":
    main()