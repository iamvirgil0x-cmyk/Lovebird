import os, requests

def send_for_user(user, text):
    if getattr(user, "tier", "free") in ("pro", "elite") and user.tg_token and user.tg_chat:
        token, chat = user.tg_token, user.tg_chat
    else:
        token = os.environ.get("LOVEBIRD_BOT_TOKEN", "")
        chat = os.environ.get("LOVEBIRD_CHAT_ID", "")
    if not token or not chat:
        return False
    try:
        r = requests.get("https://api.telegram.org/bot{}/sendMessage".format(token),
                         params={"chat_id": chat, "text": text}, timeout=15)
        return r.ok
    except Exception:
        return False
