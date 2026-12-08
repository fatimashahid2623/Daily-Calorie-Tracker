"""Khana Tracker - a simple calorie tracker for Pakistani meals.

Run locally:  streamlit run app.py
"""
import json
import re
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

# ----------------------------------------------------------------------------
# Settings
# ----------------------------------------------------------------------------
GROQ_MODEL = "llama-3.3-70b-versatile"  # free Groq model (change here if needed)
DATA_DIR = Path("data")
TIMEZONE = ZoneInfo("Asia/Karachi")
MEALS = ["Breakfast", "Lunch", "Dinner", "Snacks"]

ACTIVITY = {
    "Sedentary (little or no exercise)": 1.2,
    "Lightly active (exercise 1-3 days/week)": 1.375,
    "Moderately active (exercise 3-5 days/week)": 1.55,
    "Very active (exercise 6-7 days/week)": 1.725,
    "Extra active (physical job + exercise)": 1.9,
}
GOALS = {
    "Maintain weight": 0,
    "Gradual loss (about 0.5 kg per week)": -500,
    "Gradual gain (about 0.25 kg per week)": 300,
}
SAFE_MIN = {"Female": 1200, "Male": 1500}  # never set a target below these

# name, portion, grams, kcal, protein g, carbs g, fat g  (values per portion)
FOOD_TABLE = [
    ("Roti / chapati", "1 medium", 40, 120, 4, 22, 2),
    ("Plain paratha", "1 medium", 80, 260, 5, 32, 13),
    ("Aloo paratha", "1 medium", 120, 300, 6, 40, 13),
    ("Naan", "1 piece", 90, 260, 8, 45, 5),
    ("Puri", "1 piece", 30, 110, 2, 12, 6),
    ("Bread slice (white)", "1 slice", 28, 75, 2.5, 14, 1),
    ("Plain chawal (boiled rice)", "1 cup cooked", 160, 205, 4, 45, 0.5),
    ("Chicken biryani", "1 plate", 300, 490, 22, 60, 18),
    ("Vegetable pulao", "1 cup", 200, 280, 5, 45, 9),
    ("Daal chana", "1 bowl", 200, 220, 11, 28, 7),
    ("Daal masoor", "1 bowl", 200, 200, 11, 26, 6),
    ("Daal maash", "1 bowl", 200, 240, 12, 26, 10),
    ("Chana salan / chole", "1 bowl", 200, 265, 11, 35, 9),
    ("Rajma (kidney beans)", "1 bowl", 200, 235, 12, 33, 6),
    ("Chicken salan", "1 bowl", 250, 330, 28, 10, 20),
    ("Chicken karahi", "1 bowl", 250, 420, 32, 8, 29),
    ("Mutton karahi", "1 bowl", 250, 520, 30, 8, 41),
    ("Beef nihari", "1 bowl", 250, 475, 30, 12, 34),
    ("Haleem", "1 bowl", 250, 380, 22, 35, 17),
    ("Aloo gosht", "1 bowl", 250, 400, 22, 20, 26),
    ("Qeema", "1 bowl", 200, 380, 24, 8, 28),
    ("Palak paneer", "1 bowl", 200, 300, 14, 10, 23),
    ("Mixed sabzi", "1 bowl", 200, 160, 4, 18, 8),
    ("Bhindi masala", "1 bowl", 150, 150, 3, 12, 10),
    ("Chicken tikka", "1 leg piece", 150, 255, 34, 3, 12),
    ("Seekh kebab", "1 piece", 60, 160, 11, 2, 12),
    ("Shami kebab", "1 piece", 50, 140, 8, 7, 9),
    ("Fried fish", "1 piece", 100, 230, 18, 8, 14),
    ("Boiled egg", "1 large", 50, 72, 6, 0.5, 5),
    ("Fried egg / omelette", "1 egg", 60, 120, 7, 1, 10),
    ("Dahi (plain yogurt)", "1 cup", 245, 150, 8.5, 11.5, 8),
    ("Raita", "1 small bowl", 100, 70, 3, 5, 4),
    ("Kachumber salad", "1 bowl", 150, 35, 1.5, 7, 0.3),
    ("Doodh patti chai (with sugar)", "1 cup", 150, 90, 3, 12, 3.5),
    ("Chai (no sugar)", "1 cup", 150, 60, 3, 5, 3),
    ("Milk (whole)", "1 glass", 250, 150, 8, 12, 8),
    ("Sweet lassi", "1 glass", 250, 250, 8, 38, 7),
    ("Salted lassi", "1 glass", 250, 120, 7, 9, 6),
    ("Soft drink (cola)", "1 can", 330, 140, 0, 35, 0),
    ("Samosa (aloo)", "1 piece", 80, 260, 4, 28, 15),
    ("Pakora", "4 pieces", 60, 190, 4, 16, 12),
    ("Chana chaat", "1 plate", 200, 250, 9, 40, 6),
    ("Suji halwa", "1 serving", 100, 350, 4, 45, 17),
    ("Kheer", "1 bowl", 150, 230, 6, 35, 7),
    ("Gulab jamun", "1 piece", 40, 150, 2, 22, 6),
    ("Jalebi", "2 pieces", 50, 200, 1, 32, 8),
    ("Banana", "1 medium", 118, 105, 1.3, 27, 0.4),
    ("Apple", "1 medium", 180, 95, 0.5, 25, 0.3),
    ("Mango", "1 cup sliced", 165, 99, 1.4, 25, 0.6),
    ("Kinnow / orange", "1 medium", 130, 60, 1.2, 15, 0.2),
    ("Dates (khajoor)", "3 pieces", 24, 67, 0.6, 18, 0.1),
    ("Almonds (badam)", "10 pieces", 12, 70, 2.5, 2.5, 6),
]
FOOD_KEYS = ["name", "portion", "grams", "kcal", "protein", "carbs", "fat"]
BUILT_IN_FOODS = [dict(zip(FOOD_KEYS, row)) for row in FOOD_TABLE]

CSS = """
<style>
.stButton > button, .stDownloadButton > button {
    width: 100%; min-height: 3.2rem; font-size: 1.1rem;
    font-weight: 600; border-radius: 12px;
}
div[data-testid="stMetric"] {
    background: rgba(128,128,128,0.08); border: 1px solid rgba(128,128,128,0.25);
    border-radius: 14px; padding: 14px 16px;
}
.stTabs [data-baseweb="tab"] p { font-size: 1.05rem; }
</style>
"""


# ----------------------------------------------------------------------------
# Data storage (one JSON file per user name)
# ----------------------------------------------------------------------------
def today():
    return datetime.now(TIMEZONE).date()


def data_path(user_name):
    slug = re.sub(r"[^a-z0-9]+", "_", user_name.lower()).strip("_") or "default"
    return DATA_DIR / f"data_{slug}.json"


def load_data(path):
    data = {"profile": None, "custom_foods": [], "log": {}}
    if path.exists():
        try:
            data.update(json.loads(path.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError):
            pass
    return data


def save_data(path, data):
    DATA_DIR.mkdir(exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def save_and_refresh(path, data, message):
    save_data(path, data)
    st.session_state["flash"] = message
    st.rerun()


# ----------------------------------------------------------------------------
# Calculations
# ----------------------------------------------------------------------------
def feet_inches_to_cm(feet, inches):
    return round((feet * 12 + inches) * 2.54, 1)


def safety_issue(profile):
    """Return a message if a calorie target should NOT be given."""
    if profile["age"] < 18:
        return ("Calorie targets aren't given for anyone under 18, because growing "
                "bodies have different needs. Please talk to a registered dietitian "
                "or your doctor for advice made for you. You can still log your meals.")
    if profile.get("pregnant_or_breastfeeding"):
        return ("Energy needs change during pregnancy and breastfeeding, so they are "
                "best set by a professional. Please speak with a registered dietitian "
                "or your doctor. You can still log your meals.")
    return None


def calculate_target(profile):
    """Mifflin-St Jeor BMR x activity factor + goal adjustment, never below safe minimum."""
    sex_constant = 5 if profile["sex"] == "Male" else -161
    bmr = (10 * profile["weight_kg"] + 6.25 * profile["height_cm"]
           - 5 * profile["age"] + sex_constant)
    factor = ACTIVITY[profile["activity"]]
    tdee = bmr * factor
    adjustment = GOALS[profile["goal"]]
    planned = tdee + adjustment
    safe_min = SAFE_MIN[profile["sex"]]
    return {
        "sex_constant": sex_constant, "bmr": bmr, "factor": factor, "tdee": tdee,
        "adjustment": adjustment, "planned": planned, "safe_min": safe_min,
        "target": round(max(planned, safe_min)), "raised_to_min": planned < safe_min,
    }


def entry_totals(entry):
    s = entry["servings"]
    return {k: entry[k] * s for k in ["kcal", "protein", "carbs", "fat"]}


def day_totals(entries):
    totals = {"kcal": 0, "protein": 0, "carbs": 0, "fat": 0}
    for e in entries:
        for k, v in entry_totals(e).items():
            totals[k] += v
    return totals


def all_foods(data):
    return BUILT_IN_FOODS + data["custom_foods"]


def get_target(data):
    """Return (target or None, message or None)."""
    profile = data["profile"]
    if not profile:
        return None, "Set up your profile (👤 Profile tab) to get a daily target."
    issue = safety_issue(profile)
    if issue:
        return None, issue
    return calculate_target(profile)["target"], None


def make_entry(food, meal, servings):
    entry = {k: food[k] for k in FOOD_KEYS}
    entry.update({"id": uuid.uuid4().hex[:8], "meal": meal, "servings": servings})
    return entry


# ----------------------------------------------------------------------------
# AI meal ideas (Groq)
# ----------------------------------------------------------------------------
def get_groq_key():
    try:
        return st.secrets["GROQ_API_KEY"]
    except Exception:
        return None


def ask_groq_for_ideas(api_key, meal, budget, preferences, foods):
    """Ask Groq for meal ideas as JSON. Calories are calculated by the app, not the AI."""
    from groq import Groq

    food_list = "\n".join(f"- {f['name']} ({f['portion']}): {f['kcal']:g} kcal" for f in foods)
    system = (
        "You are a warm, friendly helper for adults in Pakistan who are tracking food. "
        "Suggest simple home-style meals using household portions. Use ONLY food names "
        "exactly as written in the list. Never use guilt, shame or 'good/bad food' words. "
        "Do not give medical advice. Reply in JSON only."
    )
    user = (
        f"Suggest 3 {meal.lower()} ideas, each about {budget} kcal or less.\n"
        f"Preferences: {preferences or 'none'}.\n"
        'Return JSON: {"ideas": [{"title": str, "tip": str, '
        '"items": [{"food": exact name from list, "servings": number}]}]}\n\n'
        f"Food list:\n{food_list}"
    )
    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format={"type": "json_object"},
        temperature=0.6,
        max_tokens=800,
    )
    return parse_ideas(response.choices[0].message.content, foods)


def parse_ideas(text, foods):
    """Keep only foods that exist in the database and compute exact totals."""
    by_name = {f["name"].lower(): f for f in foods}
    ideas = []
    for idea in json.loads(text).get("ideas", []):
        items = []
        for item in idea.get("items", []):
            food = by_name.get(str(item.get("food", "")).strip().lower())
            if food:
                servings = min(max(float(item.get("servings", 1)), 0.25), 5)
                items.append({"food": food, "servings": servings})
        if items:
            total = sum(i["food"]["kcal"] * i["servings"] for i in items)
            protein = sum(i["food"]["protein"] * i["servings"] for i in items)
            ideas.append({"title": idea.get("title", "Meal idea"), "tip": idea.get("tip", ""),
                          "items": items, "kcal": total, "protein": protein})
    return ideas


# ----------------------------------------------------------------------------
# Pages
# ----------------------------------------------------------------------------
def show_sidebar():
    with st.sidebar:
        st.header("🍛 Khana Tracker")
        name = st.text_input("Your name", value="me",
                             help="Each name keeps its own separate profile and log.")
        path = data_path(name)
        data = load_data(path)

        st.divider()
        st.markdown("**💾 Backup**")
        st.download_button("⬇️ Download my data", json.dumps(data, indent=2),
                           file_name=f"{path.stem}_backup.json", mime="application/json")
        uploaded = st.file_uploader("Restore from a backup file", type="json")
        if uploaded and st.button("♻️ Restore backup"):
            try:
                restored = json.load(uploaded)
                if not isinstance(restored, dict) or "log" not in restored:
                    raise ValueError
                data.update(restored)
                save_and_refresh(path, data, "Backup restored ✅")
            except (ValueError, json.JSONDecodeError):
                st.error("That file doesn't look like a Khana Tracker backup.")

        st.divider()
        st.caption("🌗 **Light / dark mode:** open the ⋮ menu (top right) → "
                   "Settings → choose Light, Dark or System.")
    return data, path


def show_dashboard(data):
    day = today()
    entries = data["log"].get(day.isoformat(), [])
    totals = day_totals(entries)
    target, message = get_target(data)

    st.subheader(f"Today · {day:%A, %d %B}")
    if message:
        st.info(message)

    c1, c2, c3 = st.columns(3)
    c1.metric("Eaten", f"{totals['kcal']:,.0f} kcal")
    if target:
        c2.metric("Daily target", f"{target:,} kcal")
        left = target - totals["kcal"]
        if left >= 0:
            c3.metric("Remaining", f"{left:,.0f} kcal")
        else:
            c3.metric("Above target", f"{-left:,.0f} kcal")
        st.progress(min(totals["kcal"] / target, 1.0))
        if left < 0:
            st.caption("A little over today's target is completely normal. "
                       "What matters is your pattern over the week. 🌱")

    st.markdown("#### Macronutrients")
    macro_kcal = {"Protein": totals["protein"] * 4, "Carbs": totals["carbs"] * 4,
                  "Fat": totals["fat"] * 9}
    macro_sum = sum(macro_kcal.values()) or 1
    for col, (label, key) in zip(st.columns(3), [("Protein", "protein"),
                                                  ("Carbs", "carbs"), ("Fat", "fat")]):
        col.metric(label, f"{totals[key]:.0f} g")
        col.caption(f"{macro_kcal[label] / macro_sum * 100:.0f}% of calories")
    st.caption("General guide for adults: carbs 45-65%, protein 10-35%, "
               "fat 20-35% of calories. Protein & carbs = 4 kcal/g, fat = 9 kcal/g.")

    st.markdown("#### Last 7 days")
    days = [day - timedelta(days=i) for i in range(6, -1, -1)]
    trend = pd.DataFrame({
        "Day": pd.to_datetime(days),
        "Eaten (kcal)": [round(day_totals(data["log"].get(d.isoformat(), []))["kcal"])
                         for d in days],
    }).set_index("Day")
    if target:
        trend["Target (kcal)"] = target
    st.line_chart(trend)
    logged = [v for v in trend["Eaten (kcal)"] if v > 0]
    if logged:
        st.caption(f"Average on the {len(logged)} day(s) you logged: "
                   f"{sum(logged) / len(logged):,.0f} kcal")


def show_food_log(data, path):
    day = st.date_input("Date", value=today(), max_value=today(), format="DD/MM/YYYY")
    day_key = day.isoformat()
    foods = all_foods(data)
    food_by_name = {f["name"]: f for f in foods}

    with st.container(border=True):
        st.markdown("#### ➕ Add food")
        c1, c2 = st.columns([1, 2])
        meal = c1.selectbox("Meal", MEALS)
        name = c2.selectbox(
            "Food", list(food_by_name),
            format_func=lambda n: f"{n} — {food_by_name[n]['portion']} "
                                  f"({food_by_name[n]['grams']:g} g), {food_by_name[n]['kcal']:g} kcal")
        servings = st.number_input("Number of portions", min_value=0.25, max_value=10.0,
                                   value=1.0, step=0.25)
        t = entry_totals({**food_by_name[name], "servings": servings})
        st.caption(f"= {t['kcal']:,.0f} kcal · Protein {t['protein']:.1f} g · "
                   f"Carbs {t['carbs']:.1f} g · Fat {t['fat']:.1f} g")
        if st.button("Add to log", type="primary"):
            data["log"].setdefault(day_key, []).append(make_entry(food_by_name[name], meal, servings))
            save_and_refresh(path, data, f"Added {name} ✅")

    entries = data["log"].get(day_key, [])
    st.markdown(f"### {day:%A, %d %B} · {day_totals(entries)['kcal']:,.0f} kcal")
    for meal_name in MEALS:
        items = [e for e in entries if e["meal"] == meal_name]
        st.markdown(f"**{meal_name}** · {day_totals(items)['kcal']:,.0f} kcal")
        if not items:
            st.caption("Nothing logged yet.")
        for e in items:
            t = entry_totals(e)
            with st.expander(f"{e['name']} × {e['servings']:g} — {t['kcal']:,.0f} kcal"):
                st.caption(f"1 portion = {e['portion']} ({e['grams']:g} g), {e['kcal']:g} kcal · "
                           f"Protein {t['protein']:.1f} g · Carbs {t['carbs']:.1f} g · Fat {t['fat']:.1f} g")
                c1, c2 = st.columns(2)
                new_servings = c1.number_input("Portions", 0.25, 10.0, float(e["servings"]),
                                               0.25, key=f"s_{e['id']}")
                new_meal = c2.selectbox("Meal", MEALS, index=MEALS.index(e["meal"]),
                                        key=f"m_{e['id']}")
                b1, b2 = st.columns(2)
                if b1.button("💾 Save changes", key=f"save_{e['id']}"):
                    e["servings"], e["meal"] = new_servings, new_meal
                    save_and_refresh(path, data, "Entry updated ✅")
                if b2.button("🗑️ Delete", key=f"del_{e['id']}"):
                    entries.remove(e)
                    save_and_refresh(path, data, "Entry deleted")


def show_profile(data, path):
    p = data["profile"] or {}
    st.markdown("#### 👤 Your profile")
    c1, c2 = st.columns(2)
    age = c1.number_input("Age (years)", 1, 120, int(p.get("age", 30)))
    sex = c2.radio("Sex", ["Female", "Male"], horizontal=True,
                   index=["Female", "Male"].index(p.get("sex", "Female")))

    unit = st.radio("Height unit", ["cm", "ft / in"], horizontal=True,
                    index=["cm", "ft / in"].index(p.get("height_unit", "cm")))
    if unit == "cm":
        height_cm = st.number_input("Height (cm)", 120.0, 230.0, float(p.get("height_cm", 165.0)), 0.5)
    else:
        c1, c2 = st.columns(2)
        feet = c1.number_input("Feet", 4, 7, int(p.get("feet", 5)))
        inches = c2.number_input("Inches", 0, 11, int(p.get("inches", 5)))
        height_cm = feet_inches_to_cm(feet, inches)
        st.caption(f"= {height_cm:g} cm  ({feet} × 12 + {inches}) in × 2.54")

    weight = st.number_input("Weight (kg)", 30.0, 250.0, float(p.get("weight_kg", 65.0)), 0.5)
    activity = st.selectbox("Activity level", list(ACTIVITY),
                            index=list(ACTIVITY).index(p.get("activity", list(ACTIVITY)[0])))
    goal = st.selectbox("Goal", list(GOALS), index=list(GOALS).index(p.get("goal", list(GOALS)[0])))
    pregnant = False
    if sex == "Female":
        pregnant = st.checkbox("I am pregnant or breastfeeding",
                               value=p.get("pregnant_or_breastfeeding", False))

    if unit == "cm":  # remember the ft/in version too
        total_inches = round(height_cm / 2.54)
        feet, inches = min(max(total_inches // 12, 4), 7), total_inches % 12
    new_profile = {
        "age": age, "sex": sex, "height_unit": unit, "height_cm": height_cm,
        "feet": feet, "inches": inches,
        "weight_kg": weight, "activity": activity, "goal": goal,
        "pregnant_or_breastfeeding": pregnant,
    }
    if st.button("💾 Save profile", type="primary"):
        data["profile"] = new_profile
        save_and_refresh(path, data, "Profile saved ✅")

    st.markdown("#### 🧮 How your daily target is calculated")
    issue = safety_issue(new_profile)
    if issue:
        st.warning(issue)
        return
    r = calculate_target(new_profile)
    sign = "+ 5" if r["sex_constant"] > 0 else "− 161"
    st.markdown(f"""
**Step 1 — Resting energy (BMR), Mifflin-St Jeor equation ({sex.lower()})**
BMR = 10 × weight + 6.25 × height − 5 × age {sign}
= 10 × {weight:g} + 6.25 × {height_cm:g} − 5 × {age} {sign} = **{r['bmr']:,.0f} kcal**

**Step 2 — Add daily activity**
Maintenance = BMR × activity factor = {r['bmr']:,.0f} × {r['factor']} = **{r['tdee']:,.0f} kcal**

**Step 3 — Adjust for your goal**
{r['tdee']:,.0f} {'+' if r['adjustment'] >= 0 else '−'} {abs(r['adjustment'])} = **{r['planned']:,.0f} kcal**

**Step 4 — Safety check**
Safe minimum for {sex.lower()}s: {r['safe_min']:,} kcal per day.
""")
    if r["raised_to_min"]:
        st.info(f"Your target has been raised to the safe minimum of {r['safe_min']:,} kcal.")
    st.success(f"### Your daily target: {r['target']:,} kcal")
    st.caption("This is an estimate. Bodies differ, so treat it as a starting point. "
               "Press **Save profile** to use these numbers.")


def show_custom_foods(data, path):
    st.markdown("#### 🥗 Add your own food")
    st.caption("Use the values for ONE portion (from a food label or recipe).")
    name = st.text_input("Food name", placeholder="e.g. Ammi's chicken pulao")
    c1, c2 = st.columns(2)
    portion = c1.text_input("Portion", placeholder="e.g. 1 plate")
    grams = c2.number_input("Grams per portion", 1.0, 2000.0, 100.0, 5.0)
    c1, c2, c3, c4 = st.columns(4)
    kcal = c1.number_input("Calories", 0.0, 3000.0, 0.0, 5.0)
    protein = c2.number_input("Protein (g)", 0.0, 300.0, 0.0, 0.5)
    carbs = c3.number_input("Carbs (g)", 0.0, 500.0, 0.0, 0.5)
    fat = c4.number_input("Fat (g)", 0.0, 300.0, 0.0, 0.5)

    from_macros = protein * 4 + carbs * 4 + fat * 9
    st.caption(f"Check: 4 × {protein:g} + 4 × {carbs:g} + 9 × {fat:g} = {from_macros:,.0f} kcal from macros")
    if kcal and abs(from_macros - kcal) > max(30, 0.2 * kcal):
        st.warning("The calories and macros don't quite match. Please double-check the numbers.")

    if st.button("➕ Save food", type="primary"):
        existing = {f["name"].lower() for f in all_foods(data)}
        if not name.strip() or not portion.strip():
            st.error("Please enter a name and a portion.")
        elif name.strip().lower() in existing:
            st.error("A food with this name already exists.")
        elif kcal <= 0:
            st.error("Please enter the calories.")
        else:
            data["custom_foods"].append({"name": name.strip(), "portion": portion.strip(),
                                         "grams": grams, "kcal": kcal, "protein": protein,
                                         "carbs": carbs, "fat": fat})
            save_and_refresh(path, data, f"Saved {name.strip()} ✅")

    st.markdown("#### My foods")
    if not data["custom_foods"]:
        st.caption("No custom foods yet.")
    for i, f in enumerate(data["custom_foods"]):
        c1, c2 = st.columns([4, 1])
        c1.markdown(f"**{f['name']}** — {f['portion']} ({f['grams']:g} g): {f['kcal']:g} kcal · "
                    f"P {f['protein']:g} g · C {f['carbs']:g} g · F {f['fat']:g} g")
        if c2.button("🗑️", key=f"delfood_{i}", help="Delete this food"):
            data["custom_foods"].pop(i)
            save_and_refresh(path, data, "Food deleted")

    with st.expander("📖 See all built-in foods"):
        st.dataframe(pd.DataFrame(BUILT_IN_FOODS), hide_index=True)


def show_meal_ideas(data, path):
    st.markdown("#### 💡 Meal ideas")
    st.caption("Ideas come from AI (Groq). Calories are worked out by the app from "
               "the food database, so the numbers are exact for the portions shown.")
    api_key = get_groq_key()
    if not api_key:
        st.info("Add your GROQ_API_KEY in the app's Secrets to turn on meal ideas.")
        return
    target, message = get_target(data)
    if not target:
        st.info(message)
        return

    eaten = day_totals(data["log"].get(today().isoformat(), []))["kcal"]
    remaining = target - eaten
    if remaining <= 0:
        st.caption("You've reached today's target. If you're still hungry, light ideas are here for you.")
    meal = st.selectbox("Which meal?", MEALS, key="ai_meal")
    budget = st.number_input("Calories for this meal", 100, 1500,
                             int(min(max(remaining, 200), 1500)), 50)
    preferences = st.text_input("Preferences (optional)",
                                placeholder="e.g. vegetarian, no rice, high protein")

    if st.button("✨ Suggest ideas", type="primary"):
        with st.spinner("Thinking of tasty ideas..."):
            try:
                st.session_state["ideas"] = ask_groq_for_ideas(
                    api_key, meal, budget, preferences, all_foods(data))
                st.session_state["ideas_meal"] = meal
            except Exception as error:
                st.error(f"Couldn't get ideas right now. Please try again. ({error})")

    for i, idea in enumerate(st.session_state.get("ideas", [])):
        with st.container(border=True):
            st.markdown(f"**{idea['title']}** — {idea['kcal']:,.0f} kcal · "
                        f"{idea['protein']:.0f} g protein")
            for item in idea["items"]:
                f = item["food"]
                st.markdown(f"- {f['name']}: {item['servings']:g} × {f['portion']} "
                            f"= {f['kcal'] * item['servings']:,.0f} kcal")
            if idea["tip"]:
                st.caption(f"💬 {idea['tip']}")
            idea_meal = st.session_state.get("ideas_meal", "Lunch")
            if st.button(f"Add to today's {idea_meal.lower()}", key=f"idea_{i}"):
                day_log = data["log"].setdefault(today().isoformat(), [])
                for item in idea["items"]:
                    day_log.append(make_entry(item["food"], idea_meal, item["servings"]))
                save_and_refresh(path, data, "Meal added to your log ✅")
    if not st.session_state.get("ideas"):
        st.caption("Press the button to get ideas.")


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main():
    st.set_page_config(page_title="Khana Tracker", page_icon="🍛", layout="centered")
    st.markdown(CSS, unsafe_allow_html=True)
    if "flash" in st.session_state:
        st.toast(st.session_state.pop("flash"))

    data, path = show_sidebar()
    st.title("🍛 Khana Tracker")
    st.caption("Track your daily food, the desi way.")

    tabs = st.tabs(["🏠 Dashboard", "🍽️ Food log", "👤 Profile", "🥗 My foods", "💡 Ideas"])
    with tabs[0]:
        show_dashboard(data)
    with tabs[1]:
        show_food_log(data, path)
    with tabs[2]:
        show_profile(data, path)
    with tabs[3]:
        show_custom_foods(data, path)
    with tabs[4]:
        show_meal_ideas(data, path)


if __name__ == "__main__":
    main()
