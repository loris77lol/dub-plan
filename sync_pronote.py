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
end_date = today + timedelta(days=21)

# 1. Récupération de l'emploi du temps (3 semaines)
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

courses_data.sort(key=lambda x: (x["date"], x["start"]))

# 2. Récupération des devoirs Pronote
homeworks = client.homework(today - timedelta(days=2), end_date)
homework_data = []
for idx, hw in enumerate(homeworks):
    hw_date = hw.date.strftime("%Y-%m-%d")
    subj = hw.subject.name if hw.subject else "Matière"
    desc = (hw.description or "").strip()
    hw_id = f"{hw_date}_{subj}_{idx}"
    homework_data.append({
        "id": hw_id,
        "date": hw_date,
        "subject": subj,
        "description": desc,
        "done_pronote": bool(getattr(hw, "done", False))
    })

homework_data.sort(key=lambda x: x["date"])

# 3. Récupération de toutes les notes (toutes périodes + fallback moyennes Pronote)
grades_data = []
period_name = "Toutes périodes"

try:
    periods = getattr(client, "periods", []) or []
    periods_with_grades = [p for p in periods if getattr(p, "grades", [])]
    target_periods = (
        periods_with_grades
        if periods_with_grades
        else ([client.current_period] if getattr(client, "current_period", None) else [])
    )

    if target_periods:
        period_name = target_periods[-1].name

    seen_grades = set()
    for period in target_periods:
        for g in getattr(period, "grades", []):
            raw_val = str(getattr(g, "grade", "")).replace(",", ".").strip()
            raw_out_of = str(getattr(g, "out_of", "20")).replace(",", ".").strip()
            raw_coeff = str(getattr(g, "coefficient", "1")).replace(",", ".").strip()
            try:
                num_val = float(raw_val)
                num_out_of = float(raw_out_of) if float(raw_out_of) > 0 else 20.0
                num_coeff = float(raw_coeff) if float(raw_coeff) > 0 else 1.0
                is_numeric = True
            except ValueError:
                num_val = None
                num_out_of = 20.0
                num_coeff = 1.0
                is_numeric = False

            g_date = g.date.strftime("%Y-%m-%d") if getattr(g, "date", None) else ""
            subj = g.subject.name if getattr(g, "subject", None) else "Matière"
            title = (getattr(g, "comment", "") or "Évaluation").strip()
            uid = f"{g_date}_{subj}_{title}_{raw_val}"
            if uid in seen_grades:
                continue
            seen_grades.add(uid)

            grades_data.append({
                "date": g_date,
                "subject": subj,
                "title": title,
                "display_grade": str(getattr(g, "grade", "")),
                "out_of": num_out_of,
                "value": num_val,
                "coefficient": num_coeff,
                "is_numeric": is_numeric,
                "is_bonus": bool(getattr(g, "is_bonus", False)),
                "is_optionnal": bool(getattr(g, "is_optionnal", False))
            })

    # Fallback : si aucune note détaillée n'est remontée, on prend les moyennes par matière
    if not grades_data and target_periods:
        for avg_item in getattr(target_periods[-1], "averages", []):
            raw_student = str(getattr(avg_item, "student", "")).replace(",", ".").strip()
            raw_out = str(getattr(avg_item, "out_of", "20")).replace(",", ".").strip()
            try:
                num_val = float(raw_student)
                num_out = float(raw_out) if float(raw_out) > 0 else 20.0
                subj = avg_item.subject.name if getattr(avg_item, "subject", None) else "Matière"
                grades_data.append({
                    "date": today.strftime("%Y-%m-%d"),
                    "subject": subj,
                    "title": "Moyenne Pronote",
                    "display_grade": str(getattr(avg_item, "student", "")),
                    "out_of": num_out,
                    "value": num_val,
                    "coefficient": 1.0,
                    "is_numeric": True,
                    "is_bonus": False,
                    "is_optionnal": False
                })
            except ValueError:
                pass
except Exception as e:
    print(f"Avertissement notes Pronote : {e}")

grades_data.sort(key=lambda x: x["date"], reverse=True)

output = {
    "updated_at": datetime.now().strftime("%d/%m %H:%M"),
    "period_name": period_name,
    "courses": courses_data,
    "homework": homework_data,
    "grades": grades_data
}

with open("edt.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

# 4. Calcul automatique du réveil pour DEMAIN (1h30 avant le 1er cours maintenu)
tomorrow_str = (today + timedelta(days=1)).strftime("%Y-%m-%d")
tomorrow_active = [
    c for c in courses_data
    if c["date"] == tomorrow_str and not c["canceled"]
]

if tomorrow_active:
    first_course = tomorrow_active[0]
    first_dt = datetime.strptime(f"{tomorrow_str} {first_course['start']}", "%Y-%m-%d %H:%M")
    alarm_dt = first_dt - timedelta(minutes=90)
    alarm_payload = {
        "has_alarm": True,
        "date": tomorrow_str,
        "alarm_time": alarm_dt.strftime("%H:%M"),
        "first_course_time": first_course["start"],
        "first_course_subject": first_course["subject"],
        "label": "ORGANIZ2A"
    }
else:
    alarm_payload = {
        "has_alarm": False,
        "date": tomorrow_str,
        "alarm_time": "",
        "first_course_time": "",
        "first_course_subject": "",
        "label": "ORGANIZ2A"
    }

with open("alarm.json", "w", encoding="utf-8") as f:
    json.dump(alarm_payload, f, ensure_ascii=False, indent=2)

print(f"Sync OK : {len(courses_data)} cours, {len(homework_data)} devoirs, {len(grades_data)} notes | Réveil demain : {alarm_payload['alarm_time'] or 'Aucun'}")
