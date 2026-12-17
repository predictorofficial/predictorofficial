import os
import html
import time
from datetime import datetime, timedelta, timezone
import telebot
from flask import Flask
from threading import Thread
from pymongo import MongoClient
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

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
def get_ist_time():
    ist = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
    return ist.strftime("%I:%M:%S %p IST")

def save_or_update_user(user_id, first_name="", username=None, status=None):
    if int(user_id) == ADMIN_ID:
        return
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

def get_admin_dashboard_data():
    base_filter = {"user_id": {"$ne": ADMIN_ID}}
    total = users_collection.count_documents(base_filter)
    approved = users_collection.count_documents({**base_filter, "status": "approved"})
    pending = users_collection.count_documents({**base_filter, "status": "pending"})

    text = (
        f"👑 <b>PREDICTOR 5.0 — ADMIN PANEL</b>\n\n"
        f"<blockquote>📊 <b>LIVE BOT STATS</b>\n"
        f"• <b>Total Users:</b> <code>{total}</code>\n"
        f"• <b>Approved Members:</b> <code>{approved}</code>\n"
        f"• <b>Pending Requests:</b> <code>{pending}</code>\n"
        f"• <b>Updated:</b> <code>{get_ist_time()}</code></blockquote>\n"
        f"<b>Quick Actions:</b>\n"
        f"• Send <code>/post ...</code> to post in channel\n"
        f"• Send any normal message/media to broadcast to all users"
    )

    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("🔄 Refresh Stats", callback_data="admin_refresh"),
        InlineKeyboardButton("📝 Post Guide", callback_data="admin_post_guide")
    )
    markup.add(InlineKeyboardButton("📢 Open Channel", url=CHANNEL_LINK))
    return text, markup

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

def get_request_action_markup(user_id, username=None, include_dm_btn=True):
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("✅ Approve", callback_data=f"req_approve:{user_id}"),
        InlineKeyboardButton("❌ Decline", callback_data=f"req_decline:{user_id}")
    )
    if include_dm_btn:
        dm_url = f"https://t.me/{username}" if username else f"tg://user?id={user_id}"
        markup.add(InlineKeyboardButton("💬 Open User DM", url=dm_url))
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
# USER & ADMIN /start + /help COMMANDS
# ==========================================
@bot.message_handler(commands=["start"])
def send_welcome(message):
    user = message.from_user

    if user.id == ADMIN_ID:
        dash_text, dash_markup = get_admin_dashboard_data()
        bot.send_message(
            message.chat.id,
            dash_text,
            parse_mode="HTML",
            reply_markup=dash_markup
        )
        return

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
# ADMIN DASHBOARD & 1-TAP APPROVAL CALLBACKS
# ==========================================
@bot.callback_query_handler(func=lambda call: call.data in ["admin_refresh", "admin_post_guide"] and call.from_user.id == ADMIN_ID)
def handle_admin_callbacks(call):
    if call.data == "admin_refresh":
        dash_text, dash_markup = get_admin_dashboard_data()
        try:
            bot.edit_message_text(
                dash_text,
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                parse_mode="HTML",
                reply_markup=dash_markup
            )
        except Exception:
            pass
        bot.answer_callback_query(call.id, "✅ Stats refreshed!")

    elif call.data == "admin_post_guide":
        guide_text = (
            f"📝 <b>CHANNEL POST &amp; BROADCAST GUIDE</b>\n\n"
            f"<b>1. Post WITHOUT Button:</b>\n"
            f"<code>/post Your message here</code>\n\n"
            f"<b>2. Post WITH Buttons:</b>\n"
            f"<code>/post Your message here\n"
            f"## 📢 Open Channel ## https://t.me/+gA03EfEkZNZmOGM1\n"
            f"## 💬 Contact Admin ## https://t.me/RovexPredictor</code>\n\n"
            f"<b>3. Photo / Video Post:</b>\n"
            f"Select photo/video and write <code>/post ...</code> in caption.\n\n"
            f"<b>4. Broadcast to All Users:</b>\n"
            f"Send any normal text/photo/video <b>without /post</b> (supports ## buttons too)."
        )
        back_markup = InlineKeyboardMarkup(row_width=1)
        back_markup.add(InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_refresh"))
        try:
            bot.edit_message_text(
                guide_text,
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                parse_mode="HTML",
                reply_markup=back_markup
            )
        except Exception:
            pass
        bot.answer_callback_query(call.id)

@bot.callback_query_handler(
    func=lambda call: call.from_user.id == ADMIN_ID and call.data.startswith(("req_approve:", "req_decline:"))
)
def handle_req_action(call):
    action, uid_str = call.data.split(":", 1)
    target_uid = int(uid_str)

    record = users_collection.find_one({"user_id": target_uid}) or {}
    safe_name = html.escape(record.get("first_name", "User"))
    username = record.get("username")
    username_display = f"@{username}" if username else "None"

    status_line = ""
    alert_msg = ""

    try:
        if action == "req_approve":
            bot.approve_chat_join_request(CHANNEL_ID, target_uid)
            save_or_update_user(target_uid, record.get("first_name", "User"), username, status="approved")
            status_line = "✅ <b>Status: APPROVED</b>"
            alert_msg = "✅ User approved!"
        else:
            bot.decline_chat_join_request(CHANNEL_ID, target_uid)
            save_or_update_user(target_uid, record.get("first_name", "User"), username, status="declined")
            status_line = "❌ <b>Status: DECLINED</b>"
            alert_msg = "❌ Request declined!"
    except Exception as e:
        err = str(e)
        if "USER_ALREADY_PARTICIPANT" in err:
            save_or_update_user(target_uid, record.get("first_name", "User"), username, status="approved")
            status_line = "✅ <b>Status: ALREADY JOINED</b>"
            alert_msg = "User is already in the channel."
        elif "HIDE_REQUESTER_MISSING" in err:
            status_line = "⚠️ <b>Status: ALREADY HANDLED / EXPIRED</b>"
            alert_msg = "Request was already approved, declined, or cancelled."
        else:
            bot.answer_callback_query(call.id, f"❌ Error: {err[:150]}", show_alert=True)
            return

    updated_text = (
        f"🔔 <b>Join Request Processed</b>\n\n"
        f"<blockquote>• <b>Name:</b> <a href=\"tg://user?id={target_uid}\">{safe_name}</a>\n"
        f"• <b>Username:</b> {username_display}\n"
        f"• <b>User ID:</b> <code>{target_uid}</code></blockquote>\n"
        f"{status_line} ({get_ist_time()})"
    )

    dm_only_markup = None
    if username:
        dm_only_markup = InlineKeyboardMarkup(row_width=1)
        dm_only_markup.add(InlineKeyboardButton("💬 Open User DM", url=f"https://t.me/{username}"))

    try:
        bot.edit_message_text(
            updated_text,
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="HTML",
            reply_markup=dm_only_markup
        )
    except Exception:
        pass

    bot.answer_callback_query(call.id, alert_msg)

# ==========================================
# CHECK STATUS BUTTON CALLBACK (USERS)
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
# MANUAL JOIN REQUEST TRACKER (1-TAP ADMIN BUTTONS)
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

    # Alert Admin with Approve / Decline / Open DM buttons
    username_display = f"@{user.username}" if user.username else "None"
    admin_alert = (
        f"🔔 <b>New Join Request</b>\n\n"
        f"<blockquote>• <b>Name:</b> <a href=\"tg://user?id={user.id}\">{safe_name}</a>\n"
        f"• <b>Username:</b> {username_display}\n"
        f"• <b>User ID:</b> <code>{user.id}</code></blockquote>\n"
        f"Tap below to approve, decline, or message this user:"
    )
    try:
        bot.send_message(
            ADMIN_ID,
            admin_alert,
            parse_mode="HTML",
            reply_markup=get_request_action_markup(user.id, user.username, include_dm_btn=True)
        )
    except Exception:
        # Fallback agar user ki privacy settings ki wajah se tg:// button block ho
        try:
            bot.send_message(
                ADMIN_ID,
                admin_alert,
                parse_mode="HTML",
                reply_markup=get_request_action_markup(user.id, user.username, include_dm_btn=False)
            )
        except Exception as e:
            print(f"Admin Alert Error: {e}")

# ==========================================
# AUTO WELCOME AFTER APPROVAL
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
    dash_text, dash_markup = get_admin_dashboard_data()
    bot.send_message(ADMIN_ID, dash_text, parse_mode="HTML", reply_markup=dash_markup)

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

    all_users = list(users_collection.find({"user_id": {"$ne": ADMIN_ID}}))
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
