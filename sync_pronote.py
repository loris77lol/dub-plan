import os
import json
from datetime import datetime, timedelta
import pronotepy
from pronotepy.ent import ile_de_france

PRONOTE_URL = os.environ["PRONOTE_URL"]
ENT_USER = os.environ["PRONOTE_USER"]
ENT_PASS = os.environ["PRONOTE_PASS"]

# Connexion via l'ENT MonLycée.net / Île-de-France
client = pronotepy.Client(
    PRONOTE_URL,
    username=ENT_USER,
    password=ENT_PASS,
    ent=ile_de_france
)

if not client.logged_in:
    raise RuntimeError("Échec de la connexion via MonLycée.net. Vérifie tes identifiants ou une éventuelle 2FA.")

today = datetime.now().date()
end_date = today + timedelta(days=14)
lessons = client.lessons(today, end_date)

courses_data = []
for lesson in lessons:
    courses_data.append({
        "date": lesson.start.strftime("%Y-%m-%d"),
        "start": lesson.start.strftime("%H:%M"),
        "end": lesson.end.strftime("%H:%M"),
        "subject": lesson.subject.name if lesson.subject else "Cours",
        "room": lesson.classroom or "Salle non précisée",
        "teacher": lesson.teacher_name or "",
        "canceled": bool(lesson.canceled),
        "status": lesson.status or ""
    })

output = {
    "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    "courses": courses_data
}

with open("edt.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"Synchronisation réussie : {len(courses_data)} créneaux exportés.")
