import os
import html
import time
import telebot
from flask import Flask
from threading import Thread
from pymongo import MongoClient
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardRemove

# ==========================================
# CONFIGURATION (ALL SET)
API_TOKEN = "9260810626:AAEvdpSs4Qw2JTNMlIJO6OuwwoqnvsaMXmo"
ADMIN_ID = 9096821873

CHANNEL_ID = -1005778875847
CHANNEL_LINK = "https://t.me/+gA03EfEkZNZmOGM1"
ADMIN_LINK = "https://t.me/RovexPredictor"

# Optional: Baad me Predictor App ka link lagana ho toh yahan daal dein
APP_LINK = ""

MONGO_URL = "mongodb+srv://predictorofficialdev_db_user:RovexPredictor@cluster0.mrdgsxg.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"
# ==========================================

# MongoDB Setup
cluster = MongoClient(MONGO_URL)
db = cluster["predictor5_db"]
users_collection = db["users"]

bot = telebot.TeleBot(API_TOKEN)

# 24/7 Keep-Alive Web Server (Render + UptimeRobot)
app = Flask(__name__)

@app.route("/")
def index():
    return "Predictor 5.0 Bot is Running!"

def run_server():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

def keep_alive():
    t = Thread(target=run_server, daemon=True)
    t.start()

# ==========================================
# HELPER FUNCTIONS
# ==========================================
def save_or_update_user(user_id, first_name="", username=None, status=None):
    update_data = {
        "user_id": user_id,
        "first_name": first_name or "User",
        "username": username
    }
    if status:
        update_data["status"] = status

    existing = users_collection.find_one({"user_id": user_id})
    if existing:
        users_collection.update_one({"user_id": user_id}, {"$set": update_data})
    else:
        if "status" not in update_data:
            update_data["status"] = "not_joined"
        users_collection.insert_one(update_data)

def is_joined(user_id):
    try:
        status = bot.get_chat_member(CHANNEL_ID, user_id).status
        return status in ["creator", "administrator", "member"]
    except Exception:
        return False

def get_gate_markup():
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("📢 Join Official Channel", url=CHANNEL_LINK),
        InlineKeyboardButton("🔄 Check Status", callback_data="check_status"),
        InlineKeyboardButton("💬 Contact Admin", url=ADMIN_LINK)
    )
    return markup

def get_approved_markup():
    markup = InlineKeyboardMarkup(row_width=1)
    if APP_LINK:
        markup.add(InlineKeyboardButton("🚀 Open Predictor", url=APP_LINK))
    markup.add(
        InlineKeyboardButton("📢 Open Channel", url=CHANNEL_LINK),
        InlineKeyboardButton("💬 Contact Admin", url=ADMIN_LINK)
    )
    return markup

def get_admin_markup():
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(InlineKeyboardButton("💬 Contact Admin", url=ADMIN_LINK))
    return markup

def extract_text_and_buttons(raw_text):
    if not raw_text:
        return "", None
    lines = raw_text.split("\n")
    final_text = ""
    markup = InlineKeyboardMarkup(row_width=1)
    has_buttons = False

    for line in lines:
        if "##" in line:
            parts = line.split("##")
            if len(parts) >= 3:
                btn_name = parts[1].strip()
                btn_url = parts[2].strip()
                if not btn_url.startswith("http"):
                    btn_url = "https://" + btn_url
                markup.add(InlineKeyboardButton(btn_name, url=btn_url))
                has_buttons = True
        else:
            final_text += line + "\n"
    return final_text.strip(), markup if has_buttons else None

# ==========================================
# USER COMMANDS
# ==========================================
@bot.message_handler(commands=["start"])
def send_welcome(message):
    user = message.from_user
    safe_name = html.escape(user.first_name or "User")

    if is_joined(user.id):
        save_or_update_user(user.id, user.first_name, user.username, status="approved")
        welcome_text = (
            f"👋 <b>WELCOME BACK, {safe_name}</b>\n\n"
            f"<blockquote><b>Status:</b> Verified Member ✅</blockquote>\n"
            f"You are already a member of our official channel. "
            f"Use /help to view available commands or contact admin anytime."
        )
        bot.send_message(
            message.chat.id,
            welcome_text,
            parse_mode="HTML",
            reply_markup=get_approved_markup()
        )
    else:
        save_or_update_user(user.id, user.first_name, user.username)
        gate_text = (
            f"⚡ <b>WELCOME TO PREDICTOR 5.0</b>\n\n"
            f"Hello <b>{safe_name}</b>, you must be a member of our official private channel to access this bot.\n\n"
            f"<blockquote><b>How to get access:</b>\n"
            f"1️⃣ Click <b>Join Official Channel</b> below\n"
            f"2️⃣ Send a <b>Join Request</b>\n"
            f"3️⃣ Wait for admin verification &amp; approval</blockquote>\n"
            f"<i>You will automatically receive a confirmation message here once approved.</i>"
        )
        bot.send_message(
            message.chat.id,
            gate_text,
            parse_mode="HTML",
            reply_markup=get_gate_markup()
        )

@bot.message_handler(commands=["help"])
def send_help(message):
    help_text = (
        f"🛠️ <b>HELP &amp; COMMANDS</b>\n\n"
        f"<blockquote>• /start — Check status &amp; main menu\n"
        f"• /help — View commands &amp; support info</blockquote>\n"
        f"Need assistance or access details? Reach out to our admin below."
    )
    bot.send_message(
        message.chat.id,
        help_text,
        parse_mode="HTML",
        reply_markup=get_admin_markup()
    )

# ==========================================
# CHECK STATUS BUTTON CALLBACK
# ==========================================
@bot.callback_query_handler(func=lambda call: call.data == "check_status")
def check_status_callback(call):
    user = call.from_user
    safe_name = html.escape(user.first_name or "User")

    if is_joined(user.id):
        save_or_update_user(user.id, user.first_name, user.username, status="approved")
        bot.answer_callback_query(call.id, "✅ Verified! Welcome to Predictor 5.0.", show_alert=False)
        approved_text = (
            f"✅ <b>ACCESS APPROVED</b>\n\n"
            f"Welcome to <b>PREDICTOR 5.0</b>, <b>{safe_name}</b>!\n\n"
            f"<blockquote>Your membership is now active. Stay tuned to the channel for live updates, alerts, and official access details.</blockquote>\n"
            f"Use the options below to continue 👇"
        )
        try:
            bot.edit_message_text(
                approved_text,
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                parse_mode="HTML",
                reply_markup=get_approved_markup()
            )
        except Exception:
            bot.send_message(
                call.message.chat.id,
                approved_text,
                parse_mode="HTML",
                reply_markup=get_approved_markup()
            )
    else:
        record = users_collection.find_one({"user_id": user.id})
        if record and record.get("status") == "pending":
            bot.answer_callback_query(
                call.id,
                "⏳ Your join request is still pending admin approval. Please wait!",
                show_alert=True
            )
        else:
            bot.answer_callback_query(
                call.id,
                "❌ Not joined yet! Click 'Join Official Channel' and send a join request first.",
                show_alert=True
            )

# ==========================================
# MANUAL JOIN REQUEST TRACKER (NO AUTO-APPROVE)
# ==========================================
@bot.chat_join_request_handler()
def handle_join_request(request):
    if request.chat.id != CHANNEL_ID:
        return

    user = request.from_user
    safe_name = html.escape(user.first_name or "User")
    save_or_update_user(user.id, user.first_name, user.username, status="pending")

    # Notify User: Pending Approval
    pending_text = (
        f"⏳ <b>JOIN REQUEST RECEIVED</b>\n\n"
        f"Hello <b>{safe_name}</b>, we have received your join request.\n\n"
        f"<blockquote><b>Status:</b> Pending Admin Approval</blockquote>\n"
        f"Our admin will review and approve your request shortly. For urgent queries, contact admin below."
    )
    try:
        bot.send_message(
            user.id,
            pending_text,
            parse_mode="HTML",
            reply_markup=get_admin_markup()
        )
    except Exception as e:
        print(f"Pending DM Error ({user.id}): {e}")

    # Alert Admin in DM
    username_display = f"@{user.username}" if user.username else "None"
    admin_alert = (
        f"🔔 <b>New Join Request</b>\n\n"
        f"<blockquote>• <b>Name:</b> {safe_name}\n"
        f"• <b>Username:</b> {username_display}\n"
        f"• <b>User ID:</b> <code>{user.id}</code></blockquote>\n"
        f"Approve manually from your channel's Join Requests list."
    )
    try:
        bot.send_message(ADMIN_ID, admin_alert, parse_mode="HTML")
    except Exception as e:
        print(f"Admin Alert Error: {e}")

# ==========================================
# AUTO WELCOME AFTER MANUAL APPROVAL
# ==========================================
@bot.chat_member_handler()
def handle_member_update(update):
    if update.chat.id != CHANNEL_ID:
        return

    old_status = update.old_chat_member.status
    new_status = update.new_chat_member.status
    user = update.new_chat_member.user

    if user.is_bot:
        return

    # User approved / joined the channel
    if old_status not in ["member", "administrator", "creator"] and new_status == "member":
        safe_name = html.escape(user.first_name or "User")
        save_or_update_user(user.id, user.first_name, user.username, status="approved")

        approved_text = (
            f"✅ <b>ACCESS APPROVED</b>\n\n"
            f"Welcome to <b>PREDICTOR 5.0</b>, <b>{safe_name}</b>!\n\n"
            f"<blockquote>Your membership is now active. Stay tuned to the channel for live updates, alerts, and official access details.</blockquote>\n"
            f"Use the options below to continue 👇"
        )
        try:
            bot.send_message(
                user.id,
                approved_text,
                parse_mode="HTML",
                reply_markup=get_approved_markup()
            )
        except Exception as e:
            print(f"Welcome DM Error ({user.id}): {e}")

    # User left or was removed
    elif old_status == "member" and new_status in ["left", "kicked"]:
        save_or_update_user(user.id, user.first_name, user.username, status="left")

# ==========================================
# ADMIN COMMANDS (/stats, /post, Broadcast)
# ==========================================
@bot.message_handler(commands=["stats"], func=lambda m: m.from_user.id == ADMIN_ID)
def admin_stats(message):
    total = users_collection.count_documents({})
    approved = users_collection.count_documents({"status": "approved"})
    pending = users_collection.count_documents({"status": "pending"})

    stats_text = (
        f"📊 <b>BOT STATISTICS</b>\n\n"
        f"<blockquote>• <b>Total Users:</b> <code>{total}</code>\n"
        f"• <b>Approved Members:</b> <code>{approved}</code>\n"
        f"• <b>Pending Requests:</b> <code>{pending}</code></blockquote>"
    )
    bot.send_message(ADMIN_ID, stats_text, parse_mode="HTML")

@bot.message_handler(
    content_types=["text", "photo", "video", "document", "animation"],
    func=lambda m: m.from_user.id == ADMIN_ID and (
        (m.text and m.text.startswith("/post")) or
        (m.caption and m.caption.startswith("/post"))
    )
)
def channel_post(message):
    try:
        raw_text = (message.text or message.caption).replace("/post", "", 1).strip()
        if not raw_text and message.content_type == "text":
            bot.send_message(
                ADMIN_ID,
                "❌ Invalid format.\n\nUse:\n/post Your message here\n## Button Name ## https://link.com"
            )
            return

        final_text, inline_markup = extract_text_and_buttons(raw_text)

        if message.content_type == "text":
            bot.send_message(CHANNEL_ID, final_text, reply_markup=inline_markup)
        elif message.content_type == "photo":
            bot.send_photo(CHANNEL_ID, message.photo[-1].file_id, caption=final_text, reply_markup=inline_markup)
        elif message.content_type == "video":
            bot.send_video(CHANNEL_ID, message.video.file_id, caption=final_text, reply_markup=inline_markup)
        elif message.content_type == "document":
            bot.send_document(CHANNEL_ID, message.document.file_id, caption=final_text, reply_markup=inline_markup)
        elif message.content_type == "animation":
            bot.send_animation(CHANNEL_ID, message.animation.file_id, caption=final_text, reply_markup=inline_markup)

        bot.send_message(ADMIN_ID, "✅ Post sent to channel successfully!")
    except Exception as e:
        bot.send_message(ADMIN_ID, f"❌ Post Error: {e}")

@bot.message_handler(
    content_types=["text", "photo", "video", "document", "animation"],
    func=lambda m: m.from_user.id == ADMIN_ID
)
def admin_broadcast(message):
    raw_text = message.text or message.caption
    if raw_text and raw_text.startswith("/"):
        return

    all_users = list(users_collection.find())
    total_users = len(all_users)

    if total_users == 0:
        bot.send_message(ADMIN_ID, "❌ No users found in database.")
        return

    final_text, inline_markup = extract_text_and_buttons(raw_text)
    sent = 0
    failed = 0

    bot.send_message(ADMIN_ID, f"⏳ Broadcasting to {total_users} users...")

    for user_data in all_users:
        uid = user_data["user_id"]
        if int(uid) == ADMIN_ID:
            continue
        try:
            if message.content_type == "text":
                bot.send_message(uid, final_text, reply_markup=inline_markup)
            elif message.content_type == "photo":
                bot.send_photo(uid, message.photo[-1].file_id, caption=final_text, reply_markup=inline_markup)
            elif message.content_type == "video":
                bot.send_video(uid, message.video.file_id, caption=final_text, reply_markup=inline_markup)
            elif message.content_type == "document":
                bot.send_document(uid, message.document.file_id, caption=final_text, reply_markup=inline_markup)
            elif message.content_type == "animation":
                bot.send_animation(uid, message.animation.file_id, caption=final_text, reply_markup=inline_markup)
            sent += 1
            time.sleep(0.05)
        except Exception:
            failed += 1

    bot.send_message(ADMIN_ID, f"✅ Broadcast complete!\n• Sent: {sent}\n• Failed/Blocked: {failed}")

@bot.message_handler(func=lambda m: m.from_user.id != ADMIN_ID)
def ignore_others(message):
    pass

# ==========================================
# START ENGINE
# ==========================================
if __name__ == "__main__":
    print("Predictor 5.0 Bot starting...")
    bot.remove_webhook()
    time.sleep(1)
    keep_alive()
    bot.infinity_polling(
        skip_pending=True,
        allowed_updates=["message", "callback_query", "chat_join_request", "chat_member"]
    )
