import streamlit as st
from supabase import create_client
from datetime import date, timedelta, datetime


# ============================================================
# PAGE
# ============================================================

st.set_page_config(
    page_title="RV",
    page_icon="✦",
    layout="wide"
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

    "profile": None,

    "topics": [],

    "progress_history": [],

    "current_day": 1,

    "student_name": "",

    "background": "White",

    "start_time": datetime.strptime(
        "4:00 PM",
        "%I:%M %p"
    ).time(),

    "break_mode": "Automatic",

    "custom_break_minutes": 10,

    "plan_generated": False,

    "current_plan": [],

    "rv_question": "",

    "topic_form_number": 1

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
        "text": "#222222"
    },

    "Pink": {
        "background": "#fff4fa",
        "text": "#222222"
    },

    "Blue": {
        "background": "#f2f7ff",
        "text": "#222222"
    },

    "Green": {
        "background": "#f2fff6",
        "text": "#222222"
    },

    "Yellow": {
        "background": "#fffdf0",
        "text": "#222222"
    },

    "Orange": {
        "background": "#fff7ef",
        "text": "#222222"
    },

    "Black": {
        "background": "#111111",
        "text": "#ffffff"
    }
}


theme = themes.get(
    st.session_state.background,
    themes["White"]
)


# ============================================================
# STYLE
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
        opacity: 0.7;
    }}

    </style>
    """,
    unsafe_allow_html=True
)


# ============================================================
# TIME
# ============================================================

def format_time(minutes):

    minutes = minutes % (24 * 60)

    hour = minutes // 60
    minute = minutes % 60

    suffix = "AM"

    if hour >= 12:
        suffix = "PM"

    display_hour = hour % 12

    if display_hour == 0:
        display_hour = 12

    return f"{display_hour}:{minute:02d} {suffix}"


def time_to_minutes(t):

    return t.hour * 60 + t.minute


# ============================================================
# BREAKS
# ============================================================

def get_break_minutes(total_study):

    if st.session_state.break_mode == "Custom":

        return st.session_state.custom_break_minutes

    if total_study <= 60:
        return 10

    if total_study <= 120:
        return 10

    if total_study <= 180:
        return 15

    if total_study <= 240:
        return 15

    return 20


# ============================================================
# PRIORITY
# ============================================================

def score_topic(topic):

    score = 0

    if topic.get("exam_date"):

        days_left = (
            topic["exam_date"]
            - date.today()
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

    score += 6 - topic.get(
        "confidence",
        3
    )

    score += topic.get(
        "missed_sessions",
        0
    ) * 2

    return score


def priority(score):

    if score >= 10:
        return "HIGH"

    if score >= 6:
        return "MEDIUM"

    return "LOW"


# ============================================================
# DATABASE HELPERS
# ============================================================

def find_profile(name):

    if supabase is None:
        return None

    try:

        result = (
            supabase
            .table("rv_profiles")
            .select("*")
            .eq("name", name)
            .limit(1)
            .execute()
        )

        if result.data:
            return result.data[0]

    except Exception:
        pass

    return None


def save_profile_to_database():

    if supabase is None:
        return

    try:

        existing = find_profile(
            st.session_state.student_name
        )

        data = {

            "name":
                st.session_state.student_name,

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

        if existing:

            (
                supabase
                .table("rv_profiles")
                .update(data)
                .eq("id", existing["id"])
                .execute()
            )

            st.session_state.profile = existing

        else:

            result = (
                supabase
                .table("rv_profiles")
                .insert(data)
                .execute()
            )

            if result.data:

                st.session_state.profile = (
                    result.data[0]
                )

    except Exception:
        pass


def load_topics():

    if not st.session_state.profile:
        return

    if supabase is None:
        return

    try:

        result = (
            supabase
            .table("rv_topics")
            .select("*")
            .eq(
                "profile_id",
                st.session_state.profile["id"]
            )
            .order("created_at")
            .execute()
        )

        st.session_state.topics = (
            result.data or []
        )

    except Exception:
        pass


def load_progress():

    if not st.session_state.profile:
        return

    if supabase is None:
        return

    try:

        result = (
            supabase
            .table("rv_progress")
            .select("*")
            .eq(
                "profile_id",
                st.session_state.profile["id"]
            )
            .order("day_number")
            .execute()
        )

        st.session_state.progress_history = (
            result.data or []
        )

    except Exception:
        pass


# ============================================================
# SAVE TOPIC
# ============================================================

def add_topic(
    subject,
    topic_name,
    confidence,
    exam_date
):

    # Always keep the topic locally first.
    new_topic = {

        "id":
            f"local_{len(st.session_state.topics)}_"
            f"{datetime.now().timestamp()}",

        "profile_id":
            st.session_state.profile.get("id")
            if st.session_state.profile
            else None,

        "subject":
            subject,

        "topic":
            topic_name,

        "confidence":
            confidence,

        "exam_date":
            exam_date,

        "last_studied":
            None,

        "last_completed":
            None,

        "review_count":
            0,

        "missed_sessions":
            0

    }

    if supabase is not None and st.session_state.profile:

        try:

            result = (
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

                    "last_studied":
                        None,

                    "last_completed":
                        None,

                    "review_count":
                        0,

                    "missed_sessions":
                        0

                })
                .execute()
            )

            if result.data:

                new_topic = result.data[0]

        except Exception:
            pass

    st.session_state.topics.append(
        new_topic
    )


# ============================================================
# SAVE PROGRESS
# ============================================================

def save_progress(topic, result):

    # Update local memory first.

    topic["last_studied"] = (
        str(date.today())
        if result != "Not studied"
        else topic.get("last_studied")
    )

    if result == "Completed":

        topic["last_completed"] = True

        topic["review_count"] = (
            topic.get("review_count", 0)
            + 1
        )

        topic["missed_sessions"] = 0

    elif result == "Partially completed":

        topic["last_completed"] = False

        topic["missed_sessions"] = (
            topic.get("missed_sessions", 0)
            + 1
        )

    else:

        topic["last_completed"] = False

        topic["missed_sessions"] = (
            topic.get("missed_sessions", 0)
            + 1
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

    # Try permanent save.

    if supabase is None:
        return

    if not st.session_state.profile:
        return

    try:

        if not str(topic["id"]).startswith("local_"):

            supabase.table(
                "rv_progress"
            ).insert({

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

            }).execute()

            supabase.table(
                "rv_topics"
            ).update({

                "last_studied":
                    topic["last_studied"],

                "last_completed":
                    topic["last_completed"],

                "review_count":
                    topic["review_count"],

                "missed_sessions":
                    topic["missed_sessions"]

            }).eq(
                "id",
                topic["id"]
            ).execute()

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

        remaining = available

        current_time = start_minutes

        sessions = []

        ranked = sorted(
            topics,
            key=score_topic,
            reverse=True
        )

        topic_index = 0

        while remaining >= 25:

            if not ranked:
                break

            topic = ranked[
                topic_index % len(ranked)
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
                    priority(
                        score_topic(topic)
                    )

            })

            remaining -= session_length

            current_time += session_length

            topic_index += 1

            if remaining >= 25:

                break_length = (
                    get_break_minutes(
                        available
                    )
                )

                current_time += (
                    break_length
                )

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

def ask_rv(question):

    topics = st.session_state.topics

    name = (
        st.session_state.student_name
        or "there"
    )

    if not topics:

        return (
            f"Hey {name}! ✦ "
            "Add some topics first."
        )

    q = question.lower()

    ranked = sorted(
        topics,
        key=score_topic,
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
            x.get("exam_date") or date.max
    )

    if (
        "weakest" in q
        or "least confident" in q
    ):

        return f"""
### 🧠 Your weakest topic

**{weakest['subject']} — {weakest['topic']}**

Confidence: **{weakest['confidence']}/5**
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
### 📅 Your most urgent topic

**{closest['subject']} — {closest['topic']}**

Exam: **{closest['exam_date'].strftime('%d %B %Y')}**

Days remaining: **{max(days, 0)}**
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
### 📈 Your progress

Completed: **{completed}**

Partially completed: **{partial}**

RV is using your progress to adapt your plan.
"""

    return f"""
### ✦ Hey {name}!

I'd recommend starting with:

**{ranked[0]['subject']} — {ranked[0]['topic']}**

Priority: **{priority(score_topic(ranked[0]))}**

Try a focused 40–50 minute session.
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
        "First, tell RV your full name."
    )

    st.text_input(
        "Full name",
        placeholder="Enter your full name",
        key="name_setup"
    )

    if st.button(
        "Continue →",
        type="primary",
        use_container_width=True
    ):

        if st.session_state.name_setup.strip():

            st.session_state.student_name = (
                st.session_state.name_setup.strip()
            )

            existing = find_profile(
                st.session_state.student_name
            )

            if existing:

                st.session_state.profile = existing

                st.session_state.background = (
                    existing.get(
                        "background",
                        "White"
                    )
                )

                try:

                    st.session_state.start_time = (
                        datetime.strptime(
                            existing.get(
                                "start_time",
                                "04:00 PM"
                            ),
                            "%I:%M %p"
                        ).time()
                    )

                except Exception:
                    pass

                st.session_state.current_day = (
                    existing.get(
                        "current_day",
                        1
                    )
                    or 1
                )

                load_topics()
                load_progress()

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
        f"✨ Welcome, {st.session_state.student_name}"
    )

    st.write(
        "Now let's personalize your RV."
    )

    st.subheader("🎨 Background")

    st.selectbox(
        "Choose your background",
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

    st.subheader("🕐 Study start time")

    st.time_input(
        "When do you usually start studying?",
        value=st.session_state.start_time,
        key="setup_start_time"
    )

    st.session_state.start_time = (
        st.session_state.setup_start_time
    )

    st.caption(
        "Times are shown in 12-hour format, "
        "such as 4:00 PM or 1:00 AM."
    )

    st.subheader("☕ Breaks")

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

    else:

        st.caption(
            "RV will adjust break length based "
            "on how long you study."
        )

    if st.button(
        "Save & continue →",
        type="primary",
        use_container_width=True
    ):

        save_profile_to_database()

        st.session_state.setup_step = 3

        st.rerun()

    st.stop()


# ============================================================
# SLIDE 3 — STUDY LIBRARY
# ============================================================

if st.session_state.setup_step == 3:

    st.header("📚 Build your study library")

    st.write(
        "Add one subject and topic at a time."
    )

    if st.session_state.topics:

        st.success(
            f"{len(st.session_state.topics)} "
            "topic(s) saved ✦"
        )

    st.subheader(
        "Add a subject + topic"
    )

    subject = st.text_input(
        "Subject",
        placeholder="e.g. Biology",
        key=f"subject_{st.session_state.topic_form_number}"
    )

    topic_name = st.text_input(
        "Topic",
        placeholder="e.g. Genetics",
        key=f"topic_{st.session_state.topic_form_number}"
    )

    confidence = st.slider(
        "🧠 Confidence",
        1,
        5,
        3,
        key=f"confidence_{st.session_state.topic_form_number}"
    )

    exam_date = st.date_input(
        "📅 Exam date",
        min_value=date.today(),
        value=date.today() + timedelta(days=30),
        key=f"exam_{st.session_state.topic_form_number}"
    )

    if st.button(
        "➕ Add topic",
        type="primary",
        use_container_width=True
    ):

        if subject.strip() and topic_name.strip():

            add_topic(
                subject.strip(),
                topic_name.strip(),
                confidence,
                exam_date
            )

            st.session_state.topic_form_number += 1

            st.rerun()

        else:

            st.warning(
                "Please enter both a subject and topic."
            )

    if st.session_state.topics:

        st.divider()

        st.subheader(
            "📖 Your saved topics"
        )

        for topic in st.session_state.topics:

            with st.container(border=True):

                st.write(
                    f"**{topic['subject']}**"
                )

                st.write(
                    f"📚 {topic['topic']}"
                )

                st.write(
                    f"Confidence: "
                    f"{topic['confidence']}/5"
                )

                st.write(
                    f"Priority: "
                    f"{priority(score_topic(topic))}"
                )

        st.divider()

        if st.button(
            "✨ Continue to my planner",
            type="primary",
            use_container_width=True
        ):

            st.session_state.setup_step = 4

            st.rerun()

    st.stop()


# ============================================================
# MAIN APP
# ============================================================

st.sidebar.header("⚙️ RV Settings")

st.sidebar.write(
    f"👤 {st.session_state.student_name}"
)

st.sidebar.divider()

background = st.sidebar.selectbox(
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

    save_profile_to_database()

    st.rerun()


st.sidebar.divider()

st.sidebar.subheader("☕ Break settings")

st.sidebar.radio(
    "Break mode",
    [
        "Automatic",
        "Custom"
    ],
    key="main_break_mode"
)

st.session_state.break_mode = (
    st.session_state.main_break_mode
)

if st.session_state.break_mode == "Custom":

    st.sidebar.number_input(
        "Break length",
        min_value=5,
        max_value=30,
        value=10,
        step=5,
        key="main_custom_break"
    )

    st.session_state.custom_break_minutes = (
        st.session_state.main_custom_break
    )


st.sidebar.divider()

st.sidebar.subheader(
    "🕐 Study start time"
)

st.sidebar.time_input(
    "Start time",
    value=st.session_state.start_time,
    key="main_start_time"
)

st.session_state.start_time = (
    st.session_state.main_start_time
)


# ============================================================
# PLANNER
# ============================================================

st.header(
    f"✨ {st.session_state.student_name}'s Planner"
)

st.subheader("⏰ Daily study time")

number_of_days = st.number_input(
    "Days to plan",
    min_value=1,
    max_value=30,
    value=7
)

daily_minutes = []

for day in range(number_of_days):

    minutes = st.number_input(
        f"Day {day + 1}",
        min_value=25,
        max_value=600,
        value=60,
        step=5,
        key=f"daily_{day}"
    )

    daily_minutes.append(minutes)


if st.button(
    "✨ Generate RV Plan",
    type="primary",
    use_container_width=True
):

    st.session_state.current_plan = build_plan(
        st.session_state.topics,
        daily_minutes,
        time_to_minutes(
            st.session_state.start_time
        )
    )

    st.session_state.plan_generated = True

    st.rerun()


# ============================================================
# SHOW PLAN
# ============================================================

if st.session_state.plan_generated:

    st.divider()

    st.header("📅 Your Study Plan")

    for day in st.session_state.current_plan:

        st.subheader(
            f"Day {day['day']}"
        )

        current_time = time_to_minutes(
            st.session_state.start_time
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
**{start} – {end}**

📚 **{session['subject']} — {session['topic']}**

🎯 Priority: **{session['priority']}**

⏱️ {session['minutes']} minutes
"""
            )

            current_time += session["minutes"]

            if index < len(
                day["sessions"]
            ) - 1:

                break_minutes = get_break_minutes(
                    daily_minutes[
                        day["day"] - 1
                    ]
                )

                st.caption(
                    f"☕ {break_minutes}-minute break"
                )

                current_time += break_minutes


# ============================================================
# PROGRESS
# ============================================================

st.divider()

st.header(
    f"✅ Day {st.session_state.current_day}'s Progress"
)

st.write(
    "Update RV after you've studied."
)

for topic in st.session_state.topics:

    already_saved = any(

        x["topic_id"] == topic["id"]

        and x["day_number"]
        == st.session_state.current_day

        for x in st.session_state.progress_history

    )

    if already_saved:
        continue

    st.write(
        f"**{topic['subject']} — "
        f"{topic['topic']}**"
    )

    result = st.selectbox(
        "How did it go?",
        [
            "Not studied",
            "Partially completed",
            "Completed"
        ],
        key=f"result_{topic['id']}"
    )

    if st.button(
        "Save",
        key=f"progress_button_{topic['id']}"
    ):

        save_progress(
            topic,
            result
        )

        st.rerun()


# ============================================================
# HISTORY
# ============================================================

if st.session_state.progress_history:

    st.divider()

    st.header("📈 Previous Progress")

    days = sorted(
        set(
            x["day_number"]
            for x in st.session_state.progress_history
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

                x

                for x in st.session_state.progress_history

                if x["day_number"] == day

            ]

            for entry in entries:

                icon = "⚪"

                if entry["result"] == "Completed":
                    icon = "✅"

                elif entry["result"] == "Partially completed":
                    icon = "🟡"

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

st.divider()

st.header("🤖 Ask RV")

questions = [

    "What should I study today?",

    "What's my weakest topic?",

    "What's my toughest exam?",

    "What should I study first?",

    "How is my progress?",

    "What should I focus on?"

]

cols = st.columns(2)

for i, q in enumerate(questions):

    with cols[i % 2]:

        if st.button(
            q,
            key=f"ask_{i}",
            use_container_width=True
        ):

            st.session_state.rv_question = q


question = st.text_area(
    "Your question",
    value=st.session_state.rv_question,
    placeholder="Ask RV anything..."
)

if st.button(
    "Ask RV ✦",
    use_container_width=True
):

    if question.strip():

        st.markdown(
            ask_rv(question)
        )


# ============================================================
# RESET
# ============================================================

st.divider()

if st.button("Reset RV"):

    st.session_state.clear()

    st.rerun()
