import os
import json
from datetime import datetime, timedelta
import pronotepy

STATE_FILE = "token_state.json"

# Charge le jeton renouvelé s'il existe déjà, sinon utilise les secrets initiaux
if os.path.exists(STATE_FILE):
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        creds = json.load(f)
else:
    creds = {
        "url": os.environ["PRONOTE_URL"],
        "username": os.environ["PRONOTE_LOGIN"],
        "password": os.environ["PRONOTE_TOKEN"],
        "uuid": "dub-plan-bot-iphone15"
    }

# Si c'est la toute première connexion avec le QR code (avant échange du token)
if "pin" not in creds and not os.path.exists(STATE_FILE):
    client = pronotepy.Client.qrcode_login(
        qr_code={
            "url": os.environ["PRONOTE_URL"],
            "login": os.environ["PRONOTE_LOGIN"],
            "jeton": os.environ["PRONOTE_TOKEN"]
        },
        pin=os.environ["PRONOTE_PIN"],
        uuid="dub-plan-bot-iphone15"
    )
else:
    client = pronotepy.Client.token_login(**creds)

if not client.logged_in:
    raise RuntimeError("Échec de connexion avec le jeton Pronote.")

# Sauvegarde obligatoire du nouveau jeton pour la prochaine exécution
new_creds = client.export_credentials()
with open(STATE_FILE, "w", encoding="utf-8") as f:
    json.dump(new_creds, f, indent=2)

today = datetime.now().date()
end_date = today + timedelta(days=14)
lessons = client.lessons(today, end_date)

courses_data = []
for lesson in lessons:
    status_text = (lesson.status or "").strip()
    is_canceled = bool(lesson.canceled) or any(
        mot in status_text.lower()
        for mot in ["absent", "annul", "libér", "supprim", "non assuré"]
    )
    courses_data.append({
        "date": lesson.start.strftime("%Y-%m-%d"),
        "start": lesson.start.strftime("%H:%M"),
        "end": lesson.end.strftime("%H:%M"),
        "subject": lesson.subject.name if lesson.subject else "Cours",
        "room": lesson.classroom or "Salle non précisée",
        "teacher": lesson.teacher_name or "",
        "canceled": is_canceled,
        "status": status_text
    })

output = {
    "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    "courses": courses_data
}

with open("edt.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"Synchronisation réussie : {len(courses_data)} créneaux exportés.")
