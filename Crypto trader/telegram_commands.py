# telegram_commands.py — Interactive Telegram command handler

import json
import os
from datetime import datetime
from flask import request, Blueprint
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# Import bot state management
from server import bot_status

telegram_bp = Blueprint('telegram', __name__)

# ─── COMMAND STATE ──────────────────────────────────────────────
command_callbacks = {}


def register_command(cmd_name):
    """Decorator to register command handlers."""
    def decorator(func):
        command_callbacks[cmd_name] = func
        return func
    return decorator


def send_telegram_message(text: str, chat_id: str = None):
    """Send message to Telegram chat."""
    if not chat_id:
        chat_id = TELEGRAM_CHAT_ID
    
    if not TELEGRAM_BOT_TOKEN or not chat_id:
        print("  [telegram] ⚠️  Telegram not configured")
        return False
    
    import requests
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML"
    }
    
    try:
        response = requests.post(url, json=payload, timeout=10)
        return response.status_code == 200
    except Exception as e:
        print(f"  [telegram] Error: {e}")
        return False


def send_telegram_keyboard(text: str, buttons: list, chat_id: str = None):
    """Send message with inline keyboard buttons."""
    if not chat_id:
        chat_id = TELEGRAM_CHAT_ID
    
    if not TELEGRAM_BOT_TOKEN or not chat_id:
        return False
    
    import requests
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    
    # Build keyboard layout
    keyboard = {"inline_keyboard": []}
    for row in buttons:
        keyboard["inline_keyboard"].append(row)
    
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "reply_markup": keyboard
    }
    
    try:
        response = requests.post(url, json=payload, timeout=10)
        return response.status_code == 200
    except Exception as e:
        print(f"  [telegram] Error: {e}")
        return False


# ─── COMMAND HANDLERS ────────────────────────────────────────────

@register_command("start")
def cmd_start():
    """Handle /start command."""
    return (
        "🚀 <b>TRADING BOT CONTROLLER</b>\n\n"
        "Available commands:\n"
        "• /status - Bot status\n"
        "• /stats - Win/loss stats\n"
        "• /help - All commands\n"
        "• /resume - Resume trading\n"
        "• /pause - Pause trading\n"
        "• /stop - Stop bot\n"
        "• /logs - Message logs\n\n"
        "Click buttons below or type command:"
    ), [
        [
            {"text": "📊 Status", "callback_data": "cmd_status"},
            {"text": "📈 Stats", "callback_data": "cmd_stats"}
        ],
        [
            {"text": "▶️ Resume", "callback_data": "cmd_resume"},
            {"text": "⏸️  Pause", "callback_data": "cmd_pause"}
        ]
    ]


@register_command("status")
def cmd_status():
    """Show current bot status."""
    status = bot_status
    msg = (
        f"📊 <b>BOT STATUS</b>\n\n"
        f"<b>Running:</b> {'✅ YES' if status['running'] else '❌ NO'}\n"
        f"<b>Current Trade:</b> {status.get('current_trade', 'None')}\n"
        f"<b>Last Scan:</b> {status.get('last_scan', 'Never')}\n"
        f"<b>Total Trades:</b> {status['total_trades']}\n"
        f"<b>Wins:</b> {status['wins']} ✅\n"
        f"<b>Losses:</b> {status['losses']} ❌\n"
        f"<b>Win Rate:</b> "
    )
    
    if status['total_trades'] > 0:
        win_rate = (status['wins'] / status['total_trades'] * 100)
        msg += f"{win_rate:.1f}%"
    else:
        msg += "N/A"
    
    msg += f"\n<b>Updated:</b> {datetime.now().strftime('%H:%M:%S')}"
    
    return msg, None


@register_command("stats")
def cmd_stats():
    """Show detailed statistics."""
    status = bot_status
    
    if status['total_trades'] == 0:
        return "📈 <b>NO TRADES YET</b>\nBet your first trade to see stats.", None
    
    win_rate = (status['wins'] / status['total_trades'] * 100)
    loss_rate = (status['losses'] / status['total_trades'] * 100)
    
    msg = (
        f"📈 <b>TRADE STATISTICS</b>\n\n"
        f"<b>Total Trades:</b> {status['total_trades']}\n"
        f"<b>Wins:</b> {status['wins']} ({win_rate:.1f}%)\n"
        f"<b>Losses:</b> {status['losses']} ({loss_rate:.1f}%)\n"
        f"<b>Win/Loss Ratio:</b> 1:{status['losses']/max(status['wins'], 1):.2f}\n\n"
        f"<b>Streaks:</b>\n"
        f"Current streak tracking enabled\n\n"
        f"<b>Note:</b> Full P&L tracking in development"
    )
    
    return msg, None


@register_command("help")
def cmd_help():
    """Show all available commands."""
    msg = (
        "<b>📋 AVAILABLE COMMANDS</b>\n\n"
        "<b>/start</b> - Show main menu\n"
        "<b>/status</b> - Current bot status\n"
        "<b>/stats</b> - Win/loss statistics\n"
        "<b>/resume</b> - Resume trading\n"
        "<b>/pause</b> - Pause trading\n"
        "<b>/stop</b> - Stop the bot\n"
        "<b>/logs</b> - View telegram logs\n"
        "<b>/help</b> - Show this menu\n\n"
        "<b>Button Controls:</b> Use inline buttons for quick access\n"
        "<b>Custom Commands:</b> /force_close (close current trade)"
    )
    
    return msg, None


@register_command("resume")
def cmd_resume():
    """Resume trading."""
    bot_status["running"] = True
    return (
        "▶️ <b>TRADING RESUMED</b>\n\n"
        "Bot is now actively scanning for signals.\n"
        "New trades will be placed automatically."
    ), None


@register_command("pause")
def cmd_pause():
    """Pause trading (keep open trades)."""
    bot_status["running"] = False
    return (
        "⏸️  <b>TRADING PAUSED</b>\n\n"
        "No new trades will be opened.\n"
        "Existing trades will continue with trailing stops."
    ), None


@register_command("stop")
def cmd_stop():
    """Stop the bot."""
    bot_status["running"] = False
    msg = (
        "🛑 <b>BOT STOPPED</b>\n\n"
        "The trading bot has been stopped.\n"
        "To restart, use /resume"
    )
    return msg, None


@register_command("logs")
def cmd_logs():
    """Show telegram message logs."""
    try:
        log_file = os.getenv("TELEGRAM_LOG_FILE", "telegram_messages.log")
        
        if not os.path.exists(log_file):
            return "📋 No logs found yet.", None
        
        # Read last 10 messages
        with open(log_file, "r") as f:
            lines = f.readlines()[-10:]
        
        msg = "<b>📋 RECENT TELEGRAM LOGS (Last 10)</b>\n\n"
        
        for line in lines:
            try:
                log_entry = json.loads(line)
                msg += (
                    f"<b>{log_entry['type']}</b> - "
                    f"{log_entry['status']}\n"
                    f"Time: {log_entry['timestamp'][:19]}\n\n"
                )
            except:
                pass
        
        return msg, None
    
    except Exception as e:
        return f"❌ Error reading logs: {e}", None


@register_command("force_close")
def cmd_force_close():
    """Force close current trade."""
    current_trade = bot_status.get("current_trade")
    
    if not current_trade:
        return "⚠️  No open trade to close.", None
    
    # TODO: Implement actual force close via trader.py
    return (
        f"🔄 <b>FORCE CLOSING</b>\n\n"
        f"Trade: {current_trade}\n"
        f"(Feature in development)"
    ), None


# ─── TELEGRAM WEBHOOK HANDLER ───────────────────────────────────

@telegram_bp.route("/telegram/webhook", methods=["POST"])
def telegram_webhook():
    """Handle incoming Telegram messages."""
    try:
        data = request.get_json()
        
        # Handle regular messages
        if "message" in data:
            message = data["message"]
            chat_id = message.get("chat", {}).get("id")
            text = message.get("text", "").strip()
            
            if text.startswith("/"):
                cmd = text.split()[0].lstrip("/").lower()
                
                if cmd in command_callbacks:
                    result = command_callbacks[cmd]()
                    
                    if isinstance(result, tuple):
                        msg_text, buttons = result
                        if buttons:
                            send_telegram_keyboard(msg_text, buttons, chat_id)
                        else:
                            send_telegram_message(msg_text, chat_id)
                    else:
                        send_telegram_message(result, chat_id)
                else:
                    send_telegram_message(
                        f"❌ Unknown command: /{cmd}\n\nType /help for available commands",
                        chat_id
                    )
        
        # Handle button clicks (callback queries)
        elif "callback_query" in data:
            callback = data["callback_query"]
            chat_id = callback.get("from", {}).get("id")
            callback_data = callback.get("data", "").replace("cmd_", "").lower()
            
            if callback_data in command_callbacks:
                result = command_callbacks[callback_data]()
                
                if isinstance(result, tuple):
                    msg_text, buttons = result
                    if buttons:
                        send_telegram_keyboard(msg_text, buttons, chat_id)
                    else:
                        send_telegram_message(msg_text, chat_id)
                else:
                    send_telegram_message(result, chat_id)
        
        return {"ok": True}
    
    except Exception as e:
        print(f"  [telegram] Webhook error: {e}")
        return {"ok": False}, 400


# ─── MONITORING FUNCTION ────────────────────────────────────────

def get_bot_status_display():
    """Get formatted bot status for display."""
    status = bot_status
    
    emoji = "🟢" if status["running"] else "🔴"
    msg = f"{emoji} <b>BOT STATUS</b>\n"
    msg += f"Running: {'✅ YES' if status['running'] else '❌ NO'}\n"
    msg += f"Current Trade: {status.get('current_trade', 'None')}\n"
    msg += f"Total Trades: {status['total_trades']}\n"
    msg += f"Win Rate: {(status['wins'] / max(status['total_trades'], 1) * 100):.1f}%"
    
    return msg


def setup_telegram_webhook(bot_token: str, webhook_url: str):
    """Setup Telegram webhook (call once to register)."""
    import requests
    
    url = f"https://api.telegram.org/bot{bot_token}/setWebhook"
    payload = {"url": webhook_url}
    
    try:
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code == 200:
            print("  [telegram] ✅ Webhook registered")
            return True
    except Exception as e:
        print(f"  [telegram] ❌ Webhook setup failed: {e}")
    
    return False
