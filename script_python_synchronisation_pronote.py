import os
import json
from datetime import datetime, timedelta
import pronotepy

def main():
    # Récupération des identifiants depuis les Secrets GitHub
    pronote_url = os.environ.get("PRONOTE_URL", "").strip()
    username = os.environ.get("PRONOTE_USER", "").strip()
    password = os.environ.get("PRONOTE_PASS", "").strip()

    if not pronote_url or not username or not password:
        raise ValueError("Variables PRONOTE_URL, PRONOTE_USER ou PRONOTE_PASS manquantes.")

    print("Connexion directe à Pronote...")
    client = pronotepy.Client(pronote_url, username=username, password=password)

    if not client.logged_in:
        raise RuntimeError("Échec de connexion à Pronote. Vérifiez l'URL et les identifiants.")

    # Extraction des cours d'aujourd'hui jusqu'à +21 jours
    today = datetime.now().date()
    end_date = today + timedelta(days=21)
    lessons = client.lessons(today, end_date)

    formatted_lessons = []
    for lesson in lessons:
        subject_name = lesson.subject.name if lesson.subject else "Cours"
        room_name = ", ".join(lesson.classrooms) if lesson.classrooms else ""
        teacher_name = ", ".join(lesson.teachers) if lesson.teachers else ""

        formatted_lessons.append({
            "id": f"prn-{lesson.id}",
            "date": lesson.start.strftime("%Y-%m-%d"),
            "startTime": lesson.start.strftime("%H:%M"),
            "endTime": lesson.end.strftime("%H:%M"),
            "title": subject_name,
            "room": room_name,
            "prof": teacher_name,
            "canceled": bool(lesson.canceled),
            "status": lesson.status or ""
        })

    # Tri chronologique
    formatted_lessons.sort(key=lambda x: (x["date"], x["startTime"]))

    payload = {
        "updated_at": datetime.now().strftime("%d/%m %H:%M"),
        "range_start": today.strftime("%Y-%m-%d"),
        "range_end": end_date.strftime("%Y-%m-%d"),
        "lessons": formatted_lessons
    }

    with open("edt.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"Synchronisation réussie : {len(formatted_lessons)} créneaux enregistrés dans edt.json.")

if __name__ == "__main__":
    main()