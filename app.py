import streamlit as st
from supabase import create_client
from datetime import date, timedelta, datetime


# ============================================================
# RV — ADAPTIVE STUDY PLANNER
# ============================================================

st.set_page_config(
    page_title="RV — Adaptive Study Planner",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# SUPABASE
# ============================================================

@st.cache_resource
def get_supabase():
    try:
        return create_client(
            st.secrets["SUPABASE_URL"],
            st.secrets["SUPABASE_KEY"]
        )
    except Exception:
        return None


supabase = get_supabase()


# ============================================================
# SESSION STATE
# ============================================================

defaults = {
    "setup_step": 1,
    "student_name": "",
    "profile": None,

    "background": "White",

    "start_hour": 4,
    "start_minute": 0,
    "start_ampm": "PM",

    "break_mode": "Automatic",
    "custom_break_minutes": 10,

    "topics": [],
    "progress_history": [],

    "current_day": 1,

    "topic_form_number": 1,

    "plan_generated": False,
    "current_plan": [],

    "rv_question": "",
    "rv_answer": ""
}


for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


# ============================================================
# THEMES
# ============================================================

THEMES = {

    "White": {
        "background": "#FFFFFF",
        "card": "#F7F7F7",
        "text": "#171717",
        "muted": "#555555",
        "border": "#D6D6D6",
        "input": "#FFFFFF"
    },

    "Pink": {
        "background": "#FFF4FA",
        "card": "#FFFFFF",
        "text": "#171717",
        "muted": "#555555",
        "border": "#E5C9D8",
        "input": "#FFFFFF"
    },

    "Blue": {
        "background": "#F2F7FF",
        "card": "#FFFFFF",
        "text": "#171717",
        "muted": "#555555",
        "border": "#CBD9EE",
        "input": "#FFFFFF"
    },

    "Green": {
        "background": "#F2FFF6",
        "card": "#FFFFFF",
        "text": "#171717",
        "muted": "#555555",
        "border": "#C8E2D0",
        "input": "#FFFFFF"
    },

    "Yellow": {
        "background": "#FFFDF0",
        "card": "#FFFFFF",
        "text": "#171717",
        "muted": "#555555",
        "border": "#E7DFAE",
        "input": "#FFFFFF"
    },

    "Orange": {
        "background": "#FFF7EF",
        "card": "#FFFFFF",
        "text": "#171717",
        "muted": "#555555",
        "border": "#E7D2BD",
        "input": "#FFFFFF"
    },

    "Black": {
        "background": "#111111",
        "card": "#222222",
        "text": "#FFFFFF",
        "muted": "#E5E5E5",
        "border": "#666666",
        "input": "#FFFFFF"
    }
}


theme = THEMES.get(
    st.session_state.background,
    THEMES["White"]
)


# ============================================================
# ACCESSIBLE STYLING
# ============================================================

st.markdown(
    f"""
    <style>

    /* Main page */

    .stApp {{
        background-color: {theme["background"]};
        color: {theme["text"]};
    }}

    /* Main text */

    .stApp p,
    .stApp label,
    .stApp span,
    .stApp div {{
        color: {theme["text"]};
    }}

    /* Headings */

    h1, h2, h3, h4 {{
        color: {theme["text"]} !important;
    }}

    /* RV title */

    .rv-title {{
        font-size: clamp(40px, 7vw, 64px);
        font-weight: 800;
        line-height: 1.05;
        margin-bottom: 4px;
        color: {theme["text"]};
    }}

    .rv-subtitle {{
        font-size: 20px;
        color: {theme["muted"]};
        margin-bottom: 25px;
    }}

    /* Cards */

    .rv-card {{
        background: {theme["card"]};
        border: 1px solid {theme["border"]};
        border-radius: 14px;
        padding: 20px;
        margin: 10px 0;
    }}

    /* Inputs */

    div[data-baseweb="input"],
    div[data-baseweb="select"],
    div[data-baseweb="textarea"] {{
        background-color: {theme["input"]} !important;
        border-radius: 8px !important;
    }}

    input,
    textarea {{
        background-color: {theme["input"]} !important;
        color: #111111 !important;
        caret-color: #111111 !important;
    }}

    div[data-baseweb="select"] * {{
        color: #111111 !important;
    }}

    /* Number inputs */

    div[data-testid="stNumberInput"] input {{
        background-color: {theme["input"]} !important;
        color: #111111 !important;
    }}

    /* Select boxes */

    div[data-testid="stSelectbox"] * {{
        color: #111111 !important;
    }}

    /* Buttons */

    .stButton button {{
        min-height: 44px;
        border-radius: 9px;
        font-weight: 600;
    }}

    /* Sidebar */

    section[data-testid="stSidebar"] {{
        background-color: {theme["card"]};
    }}

    /* Captions */

    .stCaption {{
        color: {theme["muted"]} !important;
    }}

    /* Focus accessibility */

    button:focus,
    input:focus,
    textarea:focus {{
        outline: 3px solid #4A90E2 !important;
        outline-offset: 2px !important;
    }}

    </style>
    """,
    unsafe_allow_html=True
)


# ============================================================
# TIME FUNCTIONS
# ============================================================

def get_start_minutes():

    hour = st.session_state.start_hour

    minute = st.session_state.start_minute

    ampm = st.session_state.start_ampm

    if ampm == "AM":

        if hour == 12:
            hour = 0

    else:

        if hour != 12:
            hour += 12

    return hour * 60 + minute


def format_time(total_minutes):

    total_minutes %= 24 * 60

    hour = total_minutes // 60

    minute = total_minutes % 60

    if hour >= 12:
        suffix = "PM"
    else:
        suffix = "AM"

    display_hour = hour % 12

    if display_hour == 0:
        display_hour = 12

    return f"{display_hour}:{minute:02d} {suffix}"


def readable_start_time():

    return format_time(
        get_start_minutes()
    )


# ============================================================
# BREAK SYSTEM
# ============================================================

def automatic_break(study_minutes):

    if study_minutes <= 60:
        return 10

    if study_minutes <= 120:
        return 10

    if study_minutes <= 180:
        return 15

    if study_minutes <= 240:
        return 15

    return 20


def get_break_minutes(study_minutes):

    if st.session_state.break_mode == "Custom":

        return st.session_state.custom_break_minutes

    return automatic_break(
        study_minutes
    )


# ============================================================
# PRIORITY
# ============================================================

def topic_score(topic):

    score = 0

    exam = topic.get("exam_date")

    if exam:

        if isinstance(exam, str):

            try:
                exam = datetime.strptime(
                    exam,
                    "%Y-%m-%d"
                ).date()

            except Exception:
                exam = None

    if exam:

        days_left = (
            exam - date.today()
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

    score += (
        topic.get(
            "missed_sessions",
            0
        ) * 2
    )

    return score


def priority_label(score):

    if score >= 10:
        return "HIGH"

    if score >= 6:
        return "MEDIUM"

    return "LOW"


# ============================================================
# DATABASE
# ============================================================

def find_profile(name):

    if supabase is None:
        return None

    try:

        response = (
            supabase
            .table("rv_profiles")
            .select("*")
            .eq("name", name)
            .limit(1)
            .execute()
        )

        if response.data:
            return response.data[0]

    except Exception:
        return None

    return None


def save_profile():

    if supabase is None:
        return

    try:

        data = {

            "name":
                st.session_state.student_name,

            "background":
                st.session_state.background,

            "start_time":
                readable_start_time(),

            "break_mode":
                st.session_state.break_mode.lower(),

            "custom_break_minutes":
                st.session_state.custom_break_minutes

        }

        existing = find_profile(
            st.session_state.student_name
        )

        if existing:

            (
                supabase
                .table("rv_profiles")
                .update(data)
                .eq(
                    "id",
                    existing["id"]
                )
                .execute()
            )

            st.session_state.profile = existing

        else:

            response = (
                supabase
                .table("rv_profiles")
                .insert(data)
                .execute()
            )

            if response.data:

                st.session_state.profile = (
                    response.data[0]
                )

    except Exception:
        pass


def load_saved_data():

    profile = st.session_state.profile

    if not profile:
        return

    if supabase is None:
        return

    try:

        topic_response = (
            supabase
            .table("rv_topics")
            .select("*")
            .eq(
                "profile_id",
                profile["id"]
            )
            .order("created_at")
            .execute()
        )

        st.session_state.topics = (
            topic_response.data or []
        )

    except Exception:
        pass

    try:

        progress_response = (
            supabase
            .table("rv_progress")
            .select("*")
            .eq(
                "profile_id",
                profile["id"]
            )
            .order("day_number")
            .execute()
        )

        st.session_state.progress_history = (
            progress_response.data or []
        )

    except Exception:
        pass


# ============================================================
# TOPICS
# ============================================================

def save_topic(
    subject,
    topic_name,
    confidence,
    exam_date
):

    local_topic = {

        "id":
            f"local_{datetime.now().timestamp()}",

        "profile_id":
            (
                st.session_state.profile["id"]
                if st.session_state.profile
                else None
            ),

        "subject":
            subject,

        "topic":
            topic_name,

        "confidence":
            confidence,

        "exam_date":
            str(exam_date),

        "last_studied":
            None,

        "last_completed":
            None,

        "review_count":
            0,

        "missed_sessions":
            0
    }

    if (
        supabase is not None
        and st.session_state.profile
    ):

        try:

            response = (
                supabase
                .table("rv_topics")
                .insert({

                    "profile_id":
                        st.session_state.profile["id"],

                    "subject":
                        subject,

                    "topic":
                        topic_name,

                    "confidence":
                        confidence,

                    "exam_date":
                        str(exam_date),

                    "review_count":
                        0,

                    "missed_sessions":
                        0

                })
                .execute()
            )

            if response.data:

                local_topic = response.data[0]

        except Exception:
            pass

    st.session_state.topics.append(
        local_topic
    )


# ============================================================
# PROGRESS
# ============================================================

def progress_already_saved(topic):

    topic_id = topic.get("id")

    for entry in st.session_state.progress_history:

        if (
            entry.get("topic_id")
            == topic_id
            and entry.get("day_number")
            == st.session_state.current_day
        ):

            return True

    return False


def save_progress(topic, result):

    if result == "Completed":

        topic["last_studied"] = (
            str(date.today())
        )

        topic["last_completed"] = True

        topic["review_count"] = (
            topic.get("review_count", 0)
            + 1
        )

        topic["missed_sessions"] = 0

    elif result == "Partially completed":

        topic["last_studied"] = (
            str(date.today())
        )

        topic["last_completed"] = False

        topic["missed_sessions"] = (
            topic.get(
                "missed_sessions",
                0
            ) + 1
        )

    else:

        topic["last_completed"] = False

        topic["missed_sessions"] = (
            topic.get(
                "missed_sessions",
                0
            ) + 1
        )

    entry = {

        "topic_id":
            topic["id"],

        "day_number":
            st.session_state.current_day,

        "result":
            result,

        "progress_date":
            str(date.today())
    }

    st.session_state.progress_history.append(
        entry
    )

    if (
        supabase is not None
        and st.session_state.profile
        and not str(
            topic["id"]
        ).startswith("local_")
    ):

        try:

            (
                supabase
                .table("rv_progress")
                .insert({

                    "profile_id":
                        st.session_state.profile["id"],

                    "topic_id":
                        topic["id"],

                    "day_number":
                        st.session_state.current_day,

                    "result":
                        result,

                    "progress_date":
                        str(date.today())

                })
                .execute()
            )

            (
                supabase
                .table("rv_topics")
                .update({

                    "last_studied":
                        topic["last_studied"],

                    "last_completed":
                        topic["last_completed"],

                    "review_count":
                        topic["review_count"],

                    "missed_sessions":
                        topic["missed_sessions"]

                })
                .eq(
                    "id",
                    topic["id"]
                )
                .execute()
            )

        except Exception:
            pass


# ============================================================
# PLAN
# ============================================================

def build_plan(
    topics,
    daily_minutes,
    start_minutes
):

    plan = []

    for day_number, available in enumerate(
        daily_minutes,
        start=1
    ):

        sessions = []

        remaining = available

        current_time = start_minutes

        ranked = sorted(
            topics,
            key=topic_score,
            reverse=True
        )

        index = 0

        while remaining >= 25:

            if not ranked:
                break

            topic = ranked[
                index % len(ranked)
            ]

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
                    priority_label(
                        topic_score(topic)
                    )

            })

            remaining -= session_length

            current_time += session_length

            index += 1

            if remaining >= 25:

                break_minutes = (
                    get_break_minutes(
                        available
                    )
                )

                current_time += (
                    break_minutes
                )

        plan.append({

            "day":
                day_number,

            "sessions":
                sessions
        })

    return plan


# ============================================================
# RV COACH
# ============================================================

def ask_rv(question):

    topics = st.session_state.topics

    name = (
        st.session_state.student_name
        or "there"
    )

    if not topics:

        return (
            f"Hey {name}! ✦ "
            "Add some topics first and "
            "I'll help you plan."
        )

    q = question.lower()

    ranked = sorted(
        topics,
        key=topic_score,
        reverse=True
    )

    weakest = min(
        topics,
        key=lambda x:
            x.get("confidence", 3)
    )

    closest = min(
        topics,
        key=lambda x:
            x.get(
                "exam_date",
                "9999-12-31"
            )
    )

    if (
        "weakest" in q
        or "least confident" in q
    ):

        return f"""
### 🧠 Your weakest topic

**{weakest['subject']} — {weakest['topic']}**

Confidence: **{weakest['confidence']}/5**

I'd give this topic some focused attention.
"""

    if (
        "toughest exam" in q
        or "closest exam" in q
        or "next exam" in q
    ):

        exam = closest.get(
            "exam_date"
        )

        if isinstance(exam, str):

            try:

                exam = datetime.strptime(
                    exam,
                    "%Y-%m-%d"
                ).date()

            except Exception:

                exam = date.today()

        days = (
            exam - date.today()
        ).days

        return f"""
### 📅 Your most urgent topic

**{closest['subject']} — {closest['topic']}**

Exam: **{exam.strftime('%d %B %Y')}**

Days remaining: **{max(days, 0)}**
"""

    if "progress" in q:

        completed = sum(
            1
            for x in st.session_state.progress_history
            if x.get("result")
            == "Completed"
        )

        partial = sum(
            1
            for x in st.session_state.progress_history
            if x.get("result")
            == "Partially completed"
        )

        return f"""
### 📈 Your progress

Completed: **{completed}**

Partially completed: **{partial}**

Keep updating RV — your progress helps
your future plan adapt.
"""

    if (
        "focus" in q
        or "study first" in q
        or "what should i study" in q
    ):

        first = ranked[0]

        return f"""
### ✦ I'd start here

**{first['subject']} — {first['topic']}**

Priority: **{priority_label(topic_score(first))}**

Try a focused **40–50 minute session**.
"""

    return f"""
### ✦ Hey {name}!

I'd start with:

**{ranked[0]['subject']} — {ranked[0]['topic']}**

Priority: **{priority_label(topic_score(ranked[0]))}**

You can also ask me about your weakest topic,
your exams, your progress, or what to study first.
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
# SLIDE 1 — NAME
# ============================================================

if st.session_state.setup_step == 1:

    st.header("👋 Welcome to RV")

    st.write(
        "Let's start with your full name."
    )

    st.text_input(
        "Full name",
        placeholder="Enter your full name",
        key="name_input"
    )

    if st.button(
        "Continue →",
        type="primary",
        use_container_width=True
    ):

        name = (
            st.session_state.name_input
            .strip()
        )

        if name:

            st.session_state.student_name = name

            existing = find_profile(name)

            if existing:

                st.session_state.profile = existing

                st.session_state.background = (
                    existing.get(
                        "background",
                        "White"
                    )
                )

                start_string = existing.get(
                    "start_time",
                    "04:00 PM"
                )

                try:

                    parsed = datetime.strptime(
                        start_string,
                        "%I:%M %p"
                    )

                    st.session_state.start_hour = (
                        parsed.hour % 12 or 12
                    )

                    st.session_state.start_minute = (
                        parsed.minute
                    )

                    st.session_state.start_ampm = (
                        "PM"
                        if parsed.hour >= 12
                        else "AM"
                    )

                except Exception:
                    pass

                load_saved_data()

            st.session_state.setup_step = 2

            st.rerun()

        else:

            st.warning(
                "Please enter your full name."
            )

    st.stop()


# ============================================================
# SLIDE 2 — PERSONALIZATION
# ============================================================

if st.session_state.setup_step == 2:

    st.header(
        "✨ Personalize your RV"
    )

    st.write(
        "You can change these settings whenever "
        "you want."
    )

    st.subheader("🎨 Background")

    st.selectbox(
        "Choose a background",
        [
            "White",
            "Pink",
            "Blue",
            "Green",
            "Yellow",
            "Orange",
            "Black"
        ],
        key="setup_background"
    )

    st.session_state.background = (
        st.session_state.setup_background
    )

    st.subheader("🕐 When do you usually start studying?")

    time_col1, time_col2, time_col3 = st.columns(3)

    with time_col1:

        st.selectbox(
            "Hour",
            list(range(1, 13)),
            key="setup_hour"
        )

    with time_col2:

        st.selectbox(
            "Minute",
            [
                0,
                15,
                30,
                45
            ],
            format_func=lambda x:
                f"{x:02d}",
            key="setup_minute"
        )

    with time_col3:

        st.selectbox(
            "AM / PM",
            [
                "AM",
                "PM"
            ],
            key="setup_ampm"
        )

    st.session_state.start_hour = (
        st.session_state.setup_hour
    )

    st.session_state.start_minute = (
        st.session_state.setup_minute
    )

    st.session_state.start_ampm = (
        st.session_state.setup_ampm
    )

    st.info(
        f"RV will start your plan at "
        f"**{readable_start_time()}**."
    )

    st.subheader("☕ Break settings")

    st.radio(
        "How should RV choose your breaks?",
        [
            "Automatic",
            "Custom"
        ],
        key="setup_break_mode"
    )

    st.session_state.break_mode = (
        st.session_state.setup_break_mode
    )

    if st.session_state.break_mode == "Custom":

        st.number_input(
            "Custom break length (minutes)",
            min_value=5,
            max_value=30,
            value=10,
            step=5,
            key="setup_custom_break"
        )

        st.session_state.custom_break_minutes = (
            st.session_state.setup_custom_break
        )

    else:

        st.caption(
            "RV automatically increases break time "
            "when your study day gets longer."
        )

    if st.button(
        "Save settings & continue →",
        type="primary",
        use_container_width=True
    ):

        save_profile()

        st.session_state.setup_step = 3

        st.rerun()

    st.stop()


# ============================================================
# SLIDE 3 — STUDY LIBRARY
# ============================================================

if st.session_state.setup_step == 3:

    st.header("📚 Build your study library")

    st.write(
        "Add one subject and topic at a time. "
        "After you save it, a fresh form will appear "
        "for your next topic."
    )

    # --------------------------------------------------------
    # CURRENT TOPICS
    # --------------------------------------------------------

    if st.session_state.topics:

        st.subheader("Your saved topics")

        for topic in st.session_state.topics:

            with st.container(border=True):

                st.markdown(
                    f"**{topic['subject']} — "
                    f"{topic['topic']}**"
                )

                st.write(
                    f"Confidence: "
                    f"{topic['confidence']}/5"
                )

                st.write(
                    f"Priority: "
                    f"{priority_label(topic_score(topic))}"
                )

        st.divider()

    # --------------------------------------------------------
    # NEW TOPIC
    # --------------------------------------------------------

    st.subheader(
        f"Add topic {st.session_state.topic_form_number}"
    )

    subject = st.text_input(
        "Subject",
        placeholder="Example: Biology",
        key=(
            f"subject_"
            f"{st.session_state.topic_form_number}"
        )
    )

    topic_name = st.text_input(
        "Topic",
        placeholder="Example: Genetics",
        key=(
            f"topic_"
            f"{st.session_state.topic_form_number}"
        )
    )

    confidence = st.slider(
        "How confident are you?",
        1,
        5,
        3,
        key=(
            f"confidence_"
            f"{st.session_state.topic_form_number}"
        )
    )

    exam_date = st.date_input(
        "Exam date",
        min_value=date.today(),
        value=(
            date.today()
            + timedelta(days=30)
        ),
        key=(
            f"exam_"
            f"{st.session_state.topic_form_number}"
        )
    )

    if st.button(
        "➕ Add topic",
        type="primary",
        use_container_width=True
    ):

        if (
            subject.strip()
            and topic_name.strip()
        ):

            save_topic(
                subject.strip(),
                topic_name.strip(),
                confidence,
                exam_date
            )

            st.session_state.topic_form_number += 1

            st.rerun()

        else:

            st.warning(
                "Please enter both a subject "
                "and a topic."
            )

    if st.session_state.topics:

        st.divider()

        if st.button(
            "✨ Continue to planner →",
            type="primary",
            use_container_width=True
        ):

            st.session_state.setup_step = 4

            st.rerun()

    st.stop()


# ============================================================
# SIDEBAR SETTINGS
# ============================================================

with st.sidebar:

    st.header("⚙️ RV Settings")

    st.write(
        f"👤 {st.session_state.student_name}"
    )

    st.divider()

    st.subheader("🎨 Background")

    new_background = st.selectbox(
        "Background",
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

    if new_background != (
        st.session_state.background
    ):

        st.session_state.background = (
            new_background
        )

        save_profile()

        st.rerun()

    st.divider()

    st.subheader("🕐 Start time")

    new_hour = st.selectbox(
        "Hour",
        list(range(1, 13)),
        index=(
            st.session_state.start_hour - 1
        ),
        key="sidebar_hour"
    )

    new_minute = st.selectbox(
        "Minute",
        [
            0,
            15,
            30,
            45
        ],
        index=[
            0,
            15,
            30,
            45
        ].index(
            st.session_state.start_minute
        ),
        format_func=lambda x:
            f"{x:02d}",
        key="sidebar_minute"
    )

    new_ampm = st.selectbox(
        "AM / PM",
        [
            "AM",
            "PM"
        ],
        index=[
            "AM",
            "PM"
        ].index(
            st.session_state.start_ampm
        ),
        key="sidebar_ampm"
    )

    if (
        new_hour
        != st.session_state.start_hour
        or new_minute
        != st.session_state.start_minute
        or new_ampm
        != st.session_state.start_ampm
    ):

        st.session_state.start_hour = new_hour

        st.session_state.start_minute = new_minute

        st.session_state.start_ampm = new_ampm

        save_profile()

    st.info(
        f"Start: **{readable_start_time()}**"
    )

    st.divider()

    st.subheader("☕ Break settings")

    new_break_mode = st.radio(
        "Break mode",
        [
            "Automatic",
            "Custom"
        ],
        index=[
            "Automatic",
            "Custom"
        ].index(
            st.session_state.break_mode
        )
    )

    if new_break_mode != (
        st.session_state.break_mode
    ):

        st.session_state.break_mode = (
            new_break_mode
        )

        save_profile()

    if (
        st.session_state.break_mode
        == "Custom"
    ):

        new_break = st.number_input(
            "Break length",
            min_value=5,
            max_value=30,
            value=(
                st.session_state.custom_break_minutes
            ),
            step=5
        )

        if new_break != (
            st.session_state.custom_break_minutes
        ):

            st.session_state.custom_break_minutes = (
                new_break
            )

            save_profile()

    else:

        st.caption(
            "Automatic breaks adapt to the "
            "length of your study day."
        )


# ============================================================
# PLANNER
# ============================================================

st.header(
    f"✨ {st.session_state.student_name}'s Planner"
)

st.subheader("⏰ Daily Study Time")

st.write(
    "Choose how much time you want to study "
    "on each day."
)

number_of_days = st.number_input(
    "Number of days",
    min_value=1,
    max_value=30,
    value=7,
    step=1
)

st.subheader("Days")

daily_minutes = []

for day_number in range(
    1,
    number_of_days + 1
):

    minutes = st.number_input(
        f"Day {day_number} — study time",
        min_value=25,
        max_value=600,
        value=60,
        step=5,
        key=f"day_minutes_{day_number}"
    )

    daily_minutes.append(minutes)


st.info(
    f"Your plan will begin at "
    f"**{readable_start_time()}**."
)


if st.button(
    "✨ Generate my RV plan",
    type="primary",
    use_container_width=True
):

    st.session_state.current_plan = (
        build_plan(
            st.session_state.topics,
            daily_minutes,
            get_start_minutes()
        )
    )

    st.session_state.plan_generated = True

    st.rerun()


# ============================================================
# PLAN DISPLAY
# ============================================================

if st.session_state.plan_generated:

    st.divider()

    st.header("📅 Your RV Study Plan")

    for day in st.session_state.current_plan:

        st.subheader(
            f"Day {day['day']}"
        )

        if not day["sessions"]:

            st.info(
                "No study sessions scheduled."
            )

            continue

        current_time = (
            get_start_minutes()
        )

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
                <div class="rv-card">

                <strong>
                {start} – {end}
                </strong>

                <br><br>

                📚 <strong>
                {session['subject']} —
                {session['topic']}
                </strong>

                <br><br>

                🎯 Priority:
                <strong>
                {session['priority']}
                </strong>

                <br>

                ⏱️
                {session['minutes']} minutes

                </div>
                """,
                unsafe_allow_html=True
            )

            current_time += (
                session["minutes"]
            )

            if index < (
                len(day["sessions"]) - 1
            ):

                break_minutes = (
                    get_break_minutes(
                        daily_minutes[
                            day["day"] - 1
                        ]
                    )
                )

                st.caption(
                    f"☕ Take a {break_minutes}-minute break"
                )

                current_time += (
                    break_minutes
                )


# ============================================================
# PROGRESS
# ============================================================

st.divider()

st.header(
    f"✅ Day {st.session_state.current_day}'s Progress"
)

st.write(
    "Tell RV how each topic went today."
)

unsaved_topics = [

    topic

    for topic in st.session_state.topics

    if not progress_already_saved(topic)

]

if unsaved_topics:

    for topic in unsaved_topics:

        st.markdown(
            f"**{topic['subject']} — "
            f"{topic['topic']}**"
        )

        result = st.selectbox(
            "How did this session go?",
            [
                "Not studied",
                "Partially completed",
                "Completed"
            ],
            key=f"progress_{topic['id']}"
        )

        if st.button(
            "Save progress",
            key=f"save_progress_{topic['id']}",
            use_container_width=True
        ):

            save_progress(
                topic,
                result
            )

            st.rerun()

else:

    st.success(
        f"Day {st.session_state.current_day} "
        "progress has been recorded. ✦"
    )

    if st.button(
        f"Move to Day "
        f"{st.session_state.current_day + 1} →",
        type="primary",
        use_container_width=True
    ):

        st.session_state.current_day += 1

        st.rerun()


# ============================================================
# HISTORY
# ============================================================

if st.session_state.progress_history:

    st.divider()

    st.header("📈 Previous Progress")

    days = sorted(
        set(
            entry["day_number"]
            for entry
            in st.session_state.progress_history
        ),
        reverse=True
    )

    tabs = st.tabs(
        [
            f"Day {day}"
            for day in days
        ]
    )

    for tab, day in zip(
        tabs,
        days
    ):

        with tab:

            entries = [

                entry

                for entry
                in st.session_state.progress_history

                if entry["day_number"]
                == day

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
                        topic["topic"]

                        for topic
                        in st.session_state.topics

                        if topic["id"]
                        == entry["topic_id"]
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

    "How is my progress?",

    "What should I focus on?"

]

columns = st.columns(2)

for index, question in enumerate(
    quick_questions
):

    with columns[
        index % 2
    ]:

        if st.button(
            question,
            key=f"quick_{index}",
            use_container_width=True
        ):

            st.session_state.rv_question = (
                question
            )

            st.session_state.rv_answer = (
                ask_rv(question)
            )

            st.rerun()


question = st.text_area(
    "Your question",
    value=st.session_state.rv_question,
    placeholder=(
        "Example: What should I study today?"
    ),
    height=100
)


if st.button(
    "Ask RV ✦",
    type="primary",
    use_container_width=True
):

    if question.strip():

        st.session_state.rv_question = (
            question
        )

        st.session_state.rv_answer = (
            ask_rv(question)
        )

        st.rerun()

    else:

        st.warning(
            "Choose a question or type one first."
        )


if st.session_state.rv_answer:

    st.markdown(
        st.session_state.rv_answer
    )


# ============================================================
# RESET
# ============================================================

st.divider()

with st.expander("Advanced"):

    if st.button(
        "Reset this RV profile"
    ):

        st.session_state.clear()

        st.rerun()
