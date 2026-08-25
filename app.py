import streamlit as st
from supabase import create_client
from datetime import date, timedelta, datetime


# ============================================================
# PAGE SETUP
# ============================================================

st.set_page_config(
    page_title="RV",
    page_icon="✦",
    layout="wide"
)


# ============================================================
# SUPABASE CONNECTION
# ============================================================

@st.cache_resource
def get_supabase():

    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]

    return create_client(url, key)


try:

    supabase = get_supabase()

except Exception as e:

    st.error("RV couldn't connect to Supabase.")
    st.stop()


# ============================================================
# SESSION STATE
# ============================================================

defaults = {

    "profile": None,

    "topics": [],

    "progress_history": [],

    "current_day": 1,

    "background": "White",

    "start_time": datetime.strptime(
        "04:00 PM",
        "%I:%M %p"
    ).time(),

    "break_mode": "Automatic",

    "custom_break_minutes": 10,

    "plan_generated": False,

    "current_plan": [],

    "rv_question": "",

    "show_topic_form": True

}


for key, value in defaults.items():

    if key not in st.session_state:

        st.session_state[key] = value


# ============================================================
# THEMES
# ============================================================

themes = {

    "White": {
        "background": "#ffffff",
        "card": "#ffffff",
        "text": "#222222"
    },

    "Pink": {
        "background": "#fff4fa",
        "card": "#ffffff",
        "text": "#222222"
    },

    "Blue": {
        "background": "#f2f7ff",
        "card": "#ffffff",
        "text": "#222222"
    },

    "Green": {
        "background": "#f2fff6",
        "card": "#ffffff",
        "text": "#222222"
    },

    "Yellow": {
        "background": "#fffdf0",
        "card": "#ffffff",
        "text": "#222222"
    },

    "Orange": {
        "background": "#fff7ef",
        "card": "#ffffff",
        "text": "#222222"
    },

    "Black": {
        "background": "#111111",
        "card": "#1e1e1e",
        "text": "#ffffff"
    }
}


theme = themes.get(
    st.session_state.background,
    themes["White"]
)


# ============================================================
# STYLING
# ============================================================

st.markdown(
    f"""
    <style>

    .stApp {{
        background-color: {theme["background"]};
        color: {theme["text"]};
    }}

    .rv-title {{
        font-size: 56px;
        font-weight: 800;
        margin-bottom: 0;
    }}

    .rv-subtitle {{
        font-size: 19px;
        opacity: 0.75;
        margin-top: 0;
    }}

    </style>
    """,
    unsafe_allow_html=True
)


# ============================================================
# TIME FUNCTIONS
# ============================================================

def time_to_minutes(t):

    return t.hour * 60 + t.minute


def format_time(total_minutes):

    total_minutes %= 24 * 60

    hour = total_minutes // 60

    minute = total_minutes % 60

    suffix = "AM"

    if hour >= 12:

        suffix = "PM"

    display_hour = hour % 12

    if display_hour == 0:

        display_hour = 12

    return f"{display_hour}:{minute:02d} {suffix}"


# ============================================================
# BREAK SYSTEM
# ============================================================

def calculate_break(study_minutes):

    if st.session_state.break_mode == "Custom":

        return st.session_state.custom_break_minutes

    if study_minutes < 60:

        return 10

    if study_minutes < 120:

        return 10

    if study_minutes < 180:

        return 15

    if study_minutes < 240:

        return 15

    return 20


# ============================================================
# PRIORITY
# ============================================================

def calculate_score(topic):

    score = 0

    exam_date = topic.get("exam_date")

    if exam_date:

        days_left = (
            exam_date - date.today()
        ).days

        if days_left <= 3:

            score += 10

        elif days_left <= 7:

            score += 8

        elif days_left <= 14:

            score += 6

        elif days_left <= 30:

            score += 4

        else:

            score += 2


    confidence = topic.get(
        "confidence",
        3
    )

    score += 6 - confidence

    missed = topic.get(
        "missed_sessions",
        0
    )

    score += missed * 2

    if topic.get("last_completed") is False:

        score += 3

    return score


def get_priority(score):

    if score >= 10:

        return "HIGH"

    elif score >= 6:

        return "MEDIUM"

    return "LOW"


# ============================================================
# LOAD PROFILE
# ============================================================

def load_profile(full_name):

    try:

        response = (
            supabase
            .table("rv_profiles")
            .select("*")
            .eq("name", full_name)
            .limit(1)
            .execute()
        )

        if response.data:

            return response.data[0]

        return None

    except Exception:

        return None


# ============================================================
# LOAD TOPICS
# ============================================================

def load_topics(profile_id):

    try:

        response = (
            supabase
            .table("rv_topics")
            .select("*")
            .eq("profile_id", profile_id)
            .order("created_at")
            .execute()
        )

        return response.data or []

    except Exception:

        return []


# ============================================================
# LOAD PROGRESS
# ============================================================

def load_progress(profile_id):

    try:

        response = (
            supabase
            .table("rv_progress")
            .select("*")
            .eq("profile_id", profile_id)
            .order("day_number")
            .execute()
        )

        return response.data or []

    except Exception:

        return []


# ============================================================
# CREATE / UPDATE PROFILE
# ============================================================

def save_profile():

    name = st.session_state.full_name_input.strip()

    if not name:

        st.warning(
            "Please enter your full name."
        )

        return

    existing = load_profile(name)

    profile_data = {

        "name": name,

        "background":
            st.session_state.background,

        "start_time":
            st.session_state.start_time.strftime(
                "%I:%M %p"
            ),

        "break_mode":
            st.session_state.break_mode.lower(),

        "custom_break_minutes":
            st.session_state.custom_break_minutes

    }

    try:

        if existing:

            response = (
                supabase
                .table("rv_profiles")
                .update(profile_data)
                .eq("id", existing["id"])
                .execute()
            )

            profile = response.data[0]

        else:

            response = (
                supabase
                .table("rv_profiles")
                .insert(profile_data)
                .execute()
            )

            profile = response.data[0]

        st.session_state.profile = profile

        st.session_state.topics = load_topics(
            profile["id"]
        )

        st.session_state.progress_history = (
            load_progress(profile["id"])
        )

        st.session_state.current_day = (
            profile.get("current_day", 1)
            or 1
        )

        st.success(
            f"Welcome back, {name}! ✦"
        )

        st.rerun()

    except Exception as e:

        st.error(
            "RV couldn't save your profile to Supabase."
        )


# ============================================================
# SAVE TOPIC
# ============================================================

def save_topic():

    profile = st.session_state.profile

    if not profile:

        return

    subject = (
        st.session_state.subject_input
        .strip()
    )

    topic_name = (
        st.session_state.topic_input
        .strip()
    )

    if not subject or not topic_name:

        st.warning(
            "Please enter both a subject and a topic."
        )

        return

    try:

        topic_data = {

            "profile_id":
                profile["id"],

            "subject":
                subject,

            "topic":
                topic_name,

            "confidence":
                st.session_state.topic_confidence,

            "exam_date":
                str(st.session_state.topic_exam_date),

            "last_studied":
                None,

            "last_completed":
                None,

            "review_count":
                0,

            "missed_sessions":
                0

        }

        supabase \
            .table("rv_topics") \
            .insert(topic_data) \
            .execute()

        st.session_state.topics = load_topics(
            profile["id"]
        )

        st.session_state.subject_input = ""

        st.session_state.topic_input = ""

        st.session_state.topic_confidence = 3

        st.success(
            f"Added {topic_name}! ✦"
        )

        st.session_state.show_topic_form = False

        st.rerun()

    except Exception:

        st.error(
            "RV couldn't save this topic."
        )


# ============================================================
# DELETE TOPIC
# ============================================================

def delete_topic(topic_id):

    try:

        (
            supabase
            .table("rv_topics")
            .delete()
            .eq("id", topic_id)
            .execute()
        )

        st.session_state.topics = load_topics(
            st.session_state.profile["id"]
        )

        st.rerun()

    except Exception:

        st.error(
            "RV couldn't remove this topic."
        )


# ============================================================
# SAVE PROGRESS
# ============================================================

def save_progress(topic, result):

    profile = st.session_state.profile

    try:

        progress_data = {

            "profile_id":
                profile["id"],

            "topic_id":
                topic["id"],

            "day_number":
                st.session_state.current_day,

            "result":
                result,

            "progress_date":
                str(date.today())

        }

        supabase \
            .table("rv_progress") \
            .insert(progress_data) \
            .execute()

        # Update topic memory

        update_data = {}

        if result == "Completed":

            update_data = {

                "last_studied":
                    str(date.today()),

                "last_completed":
                    True,

                "review_count":
                    topic.get(
                        "review_count",
                        0
                    ) + 1,

                "missed_sessions":
                    0

            }

        elif result == "Partially completed":

            update_data = {

                "last_studied":
                    str(date.today()),

                "last_completed":
                    False,

                "missed_sessions":
                    topic.get(
                        "missed_sessions",
                        0
                    ) + 1

            }

        else:

            update_data = {

                "last_completed":
                    False,

                "missed_sessions":
                    topic.get(
                        "missed_sessions",
                        0
                    ) + 1

            }

        (
            supabase
            .table("rv_topics")
            .update(update_data)
            .eq("id", topic["id"])
            .execute()
        )

        st.session_state.topics = load_topics(
            profile["id"]
        )

        st.session_state.progress_history = (
            load_progress(profile["id"])
        )

        st.success(
            "Saved to RV's memory! ✦"
        )

        st.rerun()

    except Exception:

        st.error(
            "RV couldn't save this progress."
        )


# ============================================================
# COMPLETE DAY
# ============================================================

def complete_day():

    new_day = (
        st.session_state.current_day + 1
    )

    try:

        (
            supabase
            .table("rv_profiles")
            .update({
                "current_day": new_day
            })
            .eq(
                "id",
                st.session_state.profile["id"]
            )
            .execute()
        )

        st.session_state.current_day = new_day

        st.success(
            f"Welcome to Day {new_day}! ✦"
        )

        st.rerun()

    except Exception:

        st.error(
            "RV couldn't move to the next day."
        )


# ============================================================
# BUILD PLAN
# ============================================================

def build_plan(
    topics,
    daily_minutes,
    start_minutes
):

    working_topics = []

    for topic in topics:

        copy = topic.copy()

        copy["score"] = calculate_score(
            copy
        )

        working_topics.append(copy)

    plan = []

    for day_number, available in enumerate(
        daily_minutes,
        start=1
    ):

        sessions = []

        remaining = available

        current_time = start_minutes

        while remaining >= 25:

            working_topics.sort(
                key=lambda x: x["score"],
                reverse=True
            )

            if not working_topics:

                break

            topic = working_topics[0]

            session_length = min(
                50,
                remaining
            )

            sessions.append({

                "subject":
                    topic["subject"],

                "topic":
                    topic["topic"],

                "minutes":
                    session_length,

                "priority":
                    get_priority(
                        topic["score"]
                    )

            })

            remaining -= session_length

            current_time += session_length

            topic["score"] = max(
                1,
                topic["score"] - 3
            )

            if remaining >= 25:

                current_break = calculate_break(
                    available
                )

                current_time += current_break

        plan.append({

            "day":
                day_number,

            "sessions":
                sessions

        })

    return plan


# ============================================================
# ASK RV
# ============================================================

def local_rv_coach(question):

    topics = st.session_state.topics

    name = (
        st.session_state.profile["name"]
        if st.session_state.profile
        else "there"
    )

    if not topics:

        return (
            f"Hey {name}! ✦ "
            "Add some topics first and "
            "I'll help you plan."
        )

    ranked = sorted(
        topics,
        key=calculate_score,
        reverse=True
    )

    top_topic = ranked[0]

    weakest = min(
        topics,
        key=lambda x: x.get(
            "confidence",
            3
        )
    )

    closest = min(
        topics,
        key=lambda x:
            x.get("exam_date")
            or date.max
    )

    q = question.lower()

    if (
        "what should i study"
        in q
        or "study today"
        in q
        or "study first"
        in q
    ):

        return f"""
### ✦ {name}, I'd start here:

**{top_topic['subject']} — {top_topic['topic']}**

Priority: **{get_priority(calculate_score(top_topic))}**

Confidence: **{top_topic['confidence']}/5**

I'd give this a focused 40–50 minute session.
"""

    if (
        "weakest" in q
        or "least confident" in q
    ):

        return f"""
### 🧠 Your weakest topic

**{weakest['subject']} — {weakest['topic']}**

Confidence: **{weakest['confidence']}/5**

I'd focus on understanding this topic first,
then use practice questions to check yourself.
"""

    if (
        "toughest exam" in q
        or "closest exam" in q
        or "next exam" in q
    ):

        days = (
            closest["exam_date"]
            - date.today()
        ).days

        return f"""
### 📅 Your most urgent exam

**{closest['subject']} — {closest['topic']}**

Exam date:
**{closest['exam_date'].strftime('%d %B %Y')}**

Days remaining:
**{max(days, 0)}**
"""

    if (
        "progress" in q
    ):

        completed = sum(
            1
            for x in st.session_state.progress_history
            if x["result"] == "Completed"
        )

        partial = sum(
            1
            for x in st.session_state.progress_history
            if x["result"]
            == "Partially completed"
        )

        return f"""
### 📈 {name}'s progress

Completed:
**{completed}**

Partially completed:
**{partial}**

RV is using this information to adjust your
future priorities.
"""

    if (
        "priority" in q
        or "important" in q
        or "focus" in q
    ):

        response = "### 🎯 Your current priorities\n\n"

        for topic in ranked[:5]:

            response += (
                f"**{get_priority(calculate_score(topic))}** — "
                f"{topic['subject']} — "
                f"{topic['topic']}\n\n"
            )

        return response

    return f"""
### ✦ Hey {name}!

You can ask me things like:

• What should I study today?
• What's my weakest topic?
• What's my toughest exam?
• What needs review?
• How do I catch up?
• How is my progress?
• What should I focus on?
• Which subject needs attention?
• How confident am I?
• What should I study first?
"""


# ============================================================
# HEADER
# ============================================================

st.markdown(
    '<div class="rv-title">RV ✦</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="rv-subtitle">'
    'Your adaptive study planner'
    '</div>',
    unsafe_allow_html=True
)


# ============================================================
# FIRST-TIME PROFILE
# ============================================================

if not st.session_state.profile:

    st.header("👋 Welcome to RV")

    st.write(
        "Let's set up your personal study planner."
    )

    st.text_input(
        "What's your full name?",
        placeholder="Enter your full name",
        key="full_name_input"
    )

    st.selectbox(
        "🎨 Background",
        [
            "White",
            "Pink",
            "Blue",
            "Green",
            "Yellow",
            "Orange",
            "Black"
        ],
        key="background"
    )

    st.time_input(
        "🕐 What time do you usually start studying?",
        value=datetime.strptime(
            "04:00 PM",
            "%I:%M %p"
        ).time(),
        key="start_time"
    )

    st.subheader("☕ Break settings")

    st.radio(
        "How should RV handle your breaks?",
        [
            "Automatic",
            "Custom"
        ],
        key="break_mode"
    )

    if st.session_state.break_mode == "Custom":

        st.number_input(
            "Break length",
            min_value=5,
            max_value=30,
            value=10,
            step=5,
            key="custom_break_minutes"
        )

    if st.button(
        "Continue →",
        type="primary",
        use_container_width=True
    ):

        save_profile()

    st.stop()


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.header("⚙️ Personalize RV")

    st.write(
        f"👤 **{st.session_state.profile['name']}**"
    )

    st.divider()

    background = st.selectbox(
        "🎨 Background",
        [
            "White",
            "Pink",
            "Blue",
            "Green",
            "Yellow",
            "Orange",
            "Black"
        ],
        index=[
            "White",
            "Pink",
            "Blue",
            "Green",
            "Yellow",
            "Orange",
            "Black"
        ].index(
            st.session_state.background
        )
    )

    if background != st.session_state.background:

        st.session_state.background = background

        (
            supabase
            .table("rv_profiles")
            .update({
                "background": background
            })
            .eq(
                "id",
                st.session_state.profile["id"]
            )
            .execute()
        )

        st.rerun()

    st.divider()

    st.header("☕ Break settings")

    break_mode = st.radio(
        "Break mode",
        [
            "Automatic",
            "Custom"
        ],
        index=(
            0
            if st.session_state.break_mode
            == "Automatic"
            else 1
        )
    )

    if break_mode != st.session_state.break_mode:

        st.session_state.break_mode = break_mode

    if break_mode == "Custom":

        custom_break = st.number_input(
            "Break length (minutes)",
            min_value=5,
            max_value=30,
            value=st.session_state.custom_break_minutes,
            step=5
        )

        st.session_state.custom_break_minutes = (
            custom_break
        )

    else:

        st.caption(
            "RV automatically adjusts breaks "
            "based on your total study time."
        )

    st.divider()

    number_of_days = st.number_input(
        "📅 Days to plan",
        min_value=1,
        max_value=30,
        value=7
    )


# ============================================================
# SAVE PROFILE SETTINGS
# ============================================================

try:

    (
        supabase
        .table("rv_profiles")
        .update({

            "background":
                st.session_state.background,

            "start_time":
                st.session_state.start_time.strftime(
                    "%I:%M %p"
                ),

            "break_mode":
                st.session_state.break_mode.lower(),

            "custom_break_minutes":
                st.session_state.custom_break_minutes

        })
        .eq(
            "id",
            st.session_state.profile["id"]
        )
        .execute()
    )

except Exception:

    pass


# ============================================================
# BUILD STUDY LIBRARY
# ============================================================

st.header("📚 Build your study library")

if st.session_state.show_topic_form:

    st.subheader("Add a subject + topic")

    st.text_input(
        "Subject",
        placeholder="e.g. Biology",
        key="subject_input"
    )

    st.text_input(
        "Topic",
        placeholder="e.g. Genetics",
        key="topic_input"
    )

    st.slider(
        "🧠 Confidence",
        1,
        5,
        3,
        key="topic_confidence"
    )

    st.date_input(
        "📅 Exam date",
        min_value=date.today(),
        value=date.today() + timedelta(days=30),
        key="topic_exam_date"
    )

    if st.button(
        "➕ Save subject & topic",
        type="primary",
        use_container_width=True
    ):

        save_topic()


# ============================================================
# ADD ANOTHER TOPIC
# ============================================================

if not st.session_state.show_topic_form:

    st.success(
        "Subject and topic saved! ✦"
    )

    st.subheader(
        "Want to add another subject or topic?"
    )

    if st.button(
        "➕ Add another subject + topic",
        use_container_width=True
    ):

        st.session_state.show_topic_form = True

        st.rerun()


# ============================================================
# TOPICS
# ============================================================

if st.session_state.topics:

    st.divider()

    st.header("🧠 Your study library")

    for topic in st.session_state.topics:

        priority = get_priority(
            calculate_score(topic)
        )

        days_left = 0

        if topic.get("exam_date"):

            days_left = (
                topic["exam_date"]
                - date.today()
            ).days

        with st.container(border=True):

            col1, col2, col3 = st.columns(
                [3, 2, 1]
            )

            with col1:

                st.write(
                    f"**{topic['subject']}**"
                )

                st.write(
                    f"📚 {topic['topic']}"
                )

            with col2:

                st.write(
                    f"Confidence: "
                    f"{topic['confidence']}/5"
                )

                st.write(
                    f"📅 {max(days_left, 0)} days"
                )

            with col3:

                st.write(
                    f"**{priority}**"
                )

                if st.button(
                    "🗑️ Remove",
                    key=f"remove_{topic['id']}"
                ):

                    delete_topic(
                        topic["id"]
                    )


# ============================================================
# AVAILABILITY
# ============================================================

if st.session_state.topics:

    st.divider()

    st.header("⏰ Your availability")

    st.time_input(
        "🕐 Study start time",
        value=st.session_state.start_time,
        key="plan_start_time"
    )

    start_minutes = time_to_minutes(
        st.session_state.plan_start_time
    )

    daily_minutes = []

    for day in range(
        number_of_days
    ):

        minutes = st.number_input(
            f"Day {day + 1} — study time",
            min_value=25,
            max_value=600,
            value=60,
            step=5,
            key=f"study_minutes_{day}"
        )

        daily_minutes.append(
            minutes
        )

        st.caption(
            "RV will automatically adjust your breaks."
        )


# ============================================================
# GENERATE PLAN
# ============================================================

if st.session_state.topics:

    st.divider()

    if st.button(
        "✨ Generate my RV plan",
        type="primary",
        use_container_width=True
    ):

        st.session_state.current_plan = build_plan(
            st.session_state.topics,
            daily_minutes,
            start_minutes
        )

        st.session_state.plan_generated = True

        st.rerun()


# ============================================================
# SHOW PLAN
# ============================================================

if st.session_state.plan_generated:

    st.divider()

    name = st.session_state.profile["name"]

    st.header(
        f"✨ {name}'s RV plan"
    )

    for day in st.session_state.current_plan:

        st.subheader(
            f"Day {day['day']}"
        )

        current_time = start_minutes

        if not day["sessions"]:

            st.info(
                "No study scheduled for this day."
            )

            continue

        for index, session in enumerate(
            day["sessions"]
        ):

            start = format_time(
                current_time
            )

            end = format_time(
                current_time
                + session["minutes"]
            )

            st.markdown(
                f"""
**{start} – {end}**

📚 **{session['subject']} — {session['topic']}**

🎯 **Priority: {session['priority']}**

⏱️ {session['minutes']} minutes
"""
            )

            current_time += session["minutes"]

            if index < len(
                day["sessions"]
            ) - 1:

                break_minutes = calculate_break(
                    daily_minutes[day["day"] - 1]
                )

                current_time += break_minutes

                st.caption(
                    f"☕ {break_minutes}-minute break"
                )


# ============================================================
# TODAY'S PROGRESS
# ============================================================

if st.session_state.topics:

    st.divider()

    current_day = (
        st.session_state.current_day
    )

    name = st.session_state.profile["name"]

    st.header(
        f"✅ Day {current_day}'s Progress"
    )

    st.write(
        f"How did your studying go today, {name}?"
    )

    for topic in st.session_state.topics:

        existing_today = [

            x

            for x in st.session_state.progress_history

            if x["topic_id"] == topic["id"]

            and x["day_number"] == current_day

        ]

        if existing_today:

            continue

        st.write(
            f"**{topic['subject']} — "
            f"{topic['topic']}**"
        )

        result = st.selectbox(
            "Result",
            [
                "Not studied",
                "Partially completed",
                "Completed"
            ],
            key=f"progress_{topic['id']}"
        )

        if st.button(
            "Save progress",
            key=f"save_progress_{topic['id']}"
        ):

            save_progress(
                topic,
                result
            )


    # Check if every topic has progress

    completed_today = [

        x

        for x in st.session_state.progress_history

        if x["day_number"] == current_day

    ]

    if completed_today:

        st.success(
            f"Day {current_day}'s progress is saved! ✦"
        )

        if st.button(
            f"Move to Day {current_day + 1} →",
            use_container_width=True
        ):

            complete_day()


# ============================================================
# PROGRESS HISTORY
# ============================================================

if st.session_state.progress_history:

    st.divider()

    st.header("📈 Previous Progress")

    history_days = sorted(

        set(
            x["day_number"]
            for x in st.session_state.progress_history
        ),

        reverse=True

    )

    tabs = st.tabs(
        [
            f"Day {day}"
            for day in history_days
        ]
    )

    for tab, day in zip(
        tabs,
        history_days
    ):

        with tab:

            entries = [

                x

                for x in st.session_state.progress_history

                if x["day_number"] == day

            ]

            for entry in entries:

                if entry["result"] == "Completed":

                    icon = "✅"

                elif (
                    entry["result"]
                    == "Partially completed"
                ):

                    icon = "🟡"

                else:

                    icon = "⚪"

                topic_name = next(

                    (
                        t["topic"]
                        for t in st.session_state.topics
                        if t["id"] == entry["topic_id"]
                    ),

                    "Topic"

                )

                st.write(
                    f"{icon} **{topic_name}**"
                )

                st.caption(
                    entry["result"]
                )


# ============================================================
# ASK RV
# ============================================================

if st.session_state.topics:

    st.divider()

    st.header("🤖 Ask RV")

    st.write(
        "Choose a question or type your own."
    )

    quick_questions = [

        "What should I study today?",

        "What's my weakest topic?",

        "What's my toughest exam?",

        "What should I study first?",

        "What needs review?",

        "How do I catch up?",

        "How is my progress?",

        "What should I focus on?",

        "Which subject needs attention?",

        "How confident am I?"

    ]

    columns = st.columns(2)

    for index, question in enumerate(
        quick_questions
    ):

        with columns[index % 2]:

            if st.button(
                question,
                key=f"quick_{index}",
                use_container_width=True
            ):

                st.session_state.rv_question = question

                st.rerun()


    question = st.text_area(
        "Your question",
        value=st.session_state.rv_question,
        key="rv_question_box",
        placeholder="Ask RV anything about your study plan..."
    )

    if st.button(
        "Ask RV ✦",
        use_container_width=True
    ):

        if question.strip():

            answer = local_rv_coach(
                question
            )

            st.markdown(answer)

        else:

            st.warning(
                "Choose a question or type one first."
            )


# ============================================================
# RESET
# ============================================================

st.divider()

if st.button("Reset RV"):

    st.session_state.clear()

    st.rerun()
