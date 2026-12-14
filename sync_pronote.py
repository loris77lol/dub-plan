import os
import json
from datetime import datetime, timedelta
import pronotepy

PRONOTE_URL = os.environ["PRONOTE_URL"]
PRONOTE_USER = os.environ["PRONOTE_USER"]
PRONOTE_PASS = os.environ["PRONOTE_PASS"]

def main():
    client = pronotepy.Client(PRONOTE_URL, username=PRONOTE_USER, password=PRONOTE_PASS)
    if not client.logged_in:
        raise RuntimeError("Échec de connexion à Pronote")

    today = datetime.now().date()
    end_date = today + timedelta(days=21)

    # 1. Récupération de l'emploi du temps (3 semaines)
    lessons = client.lessons(today, end_date)
    courses_data = []
    for lesson in lessons:
        courses_data.append({
            "date": lesson.start.strftime("%Y-%m-%d"),
            "start": lesson.start.strftime("%H:%M"),
            "end": lesson.end.strftime("%H:%M"),
            "subject": lesson.subject.name if lesson.subject else "Cours",
            "room": lesson.classroom or "Salle ?",
            "teacher": lesson.teacher_name or "",
            "canceled": bool(lesson.canceled),
            "status": lesson.status or ("Cours annulé" if lesson.canceled else "")
        })

    courses_data.sort(key=lambda x: (x["date"], x["start"]))

    # 2. Récupération des devoirs Pronote
    homeworks = client.homework(today - timedelta(days=2), end_date)
    homework_data = []
    for idx, hw in enumerate(homeworks):
        hw_date = hw.date.strftime("%Y-%m-%d")
        subj = hw.subject.name if hw.subject else "Matière"
        desc = (hw.description or "").strip()
        # Identifiant stable basé sur date + matière + début de consigne
        hw_id = f"{hw_date}_{subj}_{idx}"
        homework_data.append({
            "id": hw_id,
            "date": hw_date,
            "subject": subj,
            "description": desc,
            "done_pronote": bool(getattr(hw, "done", False))
        })

    homework_data.sort(key=lambda x: x["date"])

    output = {
        "updated_at": datetime.now().strftime("%d/%m %H:%M"),
        "courses": courses_data,
        "homework": homework_data
    }

    with open("edt.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
