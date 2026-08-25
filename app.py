import streamlit as st
from datetime import date, timedelta, datetime
from supabase import create_client
import uuid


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


supabase = get_supabase()


# ============================================================
# SESSION STATE
# ============================================================

defaults = {

    "profile_id": None,

    "student_name": "",

    "background": "Pink",

    "topics": [],

    "plan_generated": False,

    "current_plan": [],

    "current_day": 1,

    "progress_history": {},

    "today_progress": {},

    "rv_question": "",

    "show_add_topic": True,

    "start_time": datetime.strptime(
        "04:00 PM",
        "%I:%M %p"
    ).time(),

    "break_mode": "Automatic",

    "custom_break_minutes": 10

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


theme = themes[
    st.session_state.background
]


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
# PROFILE ID
# ============================================================

def make_profile_id(name):

    return str(
        uuid.uuid5(
            uuid.NAMESPACE_URL,
            "rv-" + name.strip().lower()
        )
    )


# ============================================================
# LOAD PROFILE
# ============================================================

def load_profile(name):

    if not name.strip():

        return

    profile_id = make_profile_id(name)

    try:

        result = (
            supabase
            .table("rv_profiles")
            .select("*")
            .eq("id", profile_id)
            .execute()
        )

        if result.data:

            profile = result.data[0]

            st.session_state.profile_id = profile_id

            st.session_state.student_name = (
                profile.get("name", name)
            )

            st.session_state.background = (
                profile.get(
                    "background",
                    "Pink"
                )
            )

            st.session_state.current_day = (
                profile.get(
                    "current_day",
                    1
                )
            )

            st.session_state.break_mode = (
                profile.get(
                    "break_mode",
                    "Automatic"
                )
            )

            st.session_state.custom_break_minutes = (
                profile.get(
                    "custom_break_minutes",
                    10
                )
            )

            saved_time = profile.get(
                "start_time"
            )

            if saved_time:

                try:

                    st.session_state.start_time = (
                        datetime.strptime(
                            saved_time[:5],
                            "%H:%M"
                        ).time()
                    )

                except Exception:

                    pass

        else:

            supabase.table(
                "rv_profiles"
            ).insert({

                "id": profile_id,

                "name": name,

                "background": "Pink",

                "start_time": "16:00",

                "break_mode": "Automatic",

                "custom_break_minutes": 10,

                "current_day": 1

            }).execute()

            st.session_state.profile_id = profile_id

    except Exception as error:

        st.error(
            "RV couldn't load your profile from Supabase."
        )


# ============================================================
# SAVE PROFILE
# ============================================================

def save_profile():

    if not st.session_state.profile_id:

        return

    start_time = st.session_state.start_time

    start_string = (
        start_time.strftime("%H:%M")
    )

    try:

        supabase.table(
            "rv_profiles"
        ).upsert({

            "id":
                st.session_state.profile_id,

            "name":
                st.session_state.student_name,

            "background":
                st.session_state.background,

            "start_time":
                start_string,

            "break_mode":
                st.session_state.break_mode,

            "custom_break_minutes":
                st.session_state.custom_break_minutes,

            "current_day":
                st.session_state.current_day

        }).execute()

    except Exception:

        st.warning(
            "RV couldn't save your profile right now."
        )


# ============================================================
# LOAD TOPICS
# ============================================================

def load_topics():

    if not st.session_state.profile_id:

        return

    try:

        result = (
            supabase
            .table("rv_topics")
            .select("*")
            .eq(
                "profile_id",
                st.session_state.profile_id
            )
            .execute()
        )

        topics = []

        for item in result.data:

            topics.append({

                "id":
                    item.get("id"),

                "subject":
                    item.get("subject", ""),

                "topic":
                    item.get("topic", ""),

                "confidence":
                    item.get("confidence", 3),

                "exam_date":
                    date.fromisoformat(
                        item["exam_date"]
                    ),

                "last_studied":
                    (
                        date.fromisoformat(
                            item["last_studied"]
                        )
                        if item.get("last_studied")
                        else None
                    ),

                "last_completed":
                    item.get(
                        "last_completed"
                    ),

                "review_count":
                    item.get(
                        "review_count",
                        0
                    ),

                "missed_sessions":
                    item.get(
                        "missed_sessions",
                        0
                    )

            })

        st.session_state.topics = topics

    except Exception:

        st.warning(
            "RV couldn't load your topics."
        )


# ============================================================
# SAVE TOPIC
# ============================================================

def save_topic(topic):

    try:

        data = {

            "profile_id":
                st.session_state.profile_id,

            "subject":
                topic["subject"],

            "topic":
                topic["topic"],

            "confidence":
                topic["confidence"],

            "exam_date":
                str(topic["exam_date"]),

            "last_studied":
                (
                    str(topic["last_studied"])
                    if topic["last_studied"]
                    else None
                ),

            "last_completed":
                topic["last_completed"],

            "review_count":
                topic["review_count"],

            "missed_sessions":
                topic["missed_sessions"]

        }

        if topic.get("id"):

            (
                supabase
                .table("rv_topics")
                .update(data)
                .eq(
                    "id",
                    topic["id"]
                )
                .execute()
            )

        else:

            result = (
                supabase
                .table("rv_topics")
                .insert(data)
                .execute()
            )

            if result.data:

                topic["id"] = (
                    result.data[0]["id"]
                )

    except Exception:

        st.error(
            "RV couldn't save this topic."
        )


# ============================================================
# DELETE TOPIC
# ============================================================

def delete_topic(topic):

    if topic.get("id"):

        try:

            (
                supabase
                .table("rv_topics")
                .delete()
                .eq(
                    "id",
                    topic["id"]
                )
                .execute()
            )

        except Exception:

            pass


# ============================================================
# TIME
# ============================================================

def time_to_minutes(t):

    return (
        t.hour * 60
        + t.minute
    )


def format_time(total_minutes):

    total_minutes %= (
        24 * 60
    )

    hour = total_minutes // 60

    minute = total_minutes % 60

    suffix = (
        "PM"
        if hour >= 12
        else "AM"
    )

    display_hour = hour % 12

    if display_hour == 0:

        display_hour = 12

    return (
        f"{display_hour}:"
        f"{minute:02d} "
        f"{suffix}"
    )


# ============================================================
# BREAK SYSTEM
# ============================================================

def calculate_break(study_minutes):

    if st.session_state.break_mode == "Custom":

        return (
            st.session_state
            .custom_break_minutes
        )

    # Automatic break system

    if study_minutes <= 30:

        return 5

    elif study_minutes <= 60:

        return 10

    elif study_minutes <= 90:

        return 15

    elif study_minutes <= 120:

        return 20

    else:

        return 25


# ============================================================
# PRIORITY
# ============================================================

def calculate_urgency(days_left):

    if days_left <= 3:

        return 10

    elif days_left <= 7:

        return 8

    elif days_left <= 14:

        return 6

    elif days_left <= 30:

        return 4

    elif days_left <= 60:

        return 2

    return 1


def spaced_repetition_bonus(topic):

    if not topic["last_studied"]:

        return 3

    days_since = (
        date.today()
        - topic["last_studied"]
    ).days

    intervals = [
        1,
        3,
        7,
        14,
        30
    ]

    count = topic["review_count"]

    if count < len(intervals):

        if days_since >= intervals[count]:

            return 5

    return 0


def calculate_score(topic):

    days_left = max(
        (
            topic["exam_date"]
            - date.today()
        ).days,
        0
    )

    urgency = calculate_urgency(
        days_left
    )

    confidence_need = (
        6 - topic["confidence"]
    )

    review_bonus = (
        spaced_repetition_bonus(topic)
    )

    missed_bonus = (
        topic["missed_sessions"] * 2
    )

    unfinished_bonus = 0

    if topic["last_completed"] is False:

        unfinished_bonus = 3

    return (
        urgency
        + confidence_need
        + review_bonus
        + missed_bonus
        + unfinished_bonus
    )


def get_priority(score):

    if score >= 15:

        return "VERY HIGH"

    elif score >= 11:

        return "HIGH"

    elif score >= 7:

        return "MEDIUM"

    return "LOW"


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

        copy["score"] = (
            calculate_score(copy)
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

            if not working_topics:

                break

            working_topics.sort(
                key=lambda x:
                    x["score"],
                reverse=True
            )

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

            remaining -= (
                session_length
            )

            topic["score"] = max(
                1,
                topic["score"] - 3
            )

            if remaining >= 25:

                current_time += (
                    session_length
                )

                current_time += (
                    calculate_break(
                        session_length
                    )
                )

        plan.append({

            "day":
                day_number,

            "sessions":
                sessions

        })

    return plan


# ============================================================
# SAVE PROGRESS
# ============================================================

def save_progress(
    topic,
    result,
    day
):

    today = date.today()

    if result == "Completed":

        topic["last_studied"] = today

        topic["last_completed"] = True

        topic["review_count"] += 1

        topic["missed_sessions"] = 0

    elif result == "Partially completed":

        topic["last_studied"] = today

        topic["last_completed"] = False

        topic["missed_sessions"] += 1

    else:

        topic["last_completed"] = False

        topic["missed_sessions"] += 1

    save_topic(topic)

    try:

        supabase.table(
            "rv_progress"
        ).insert({

            "profile_id":
                st.session_state.profile_id,

            "topic_id":
                topic.get("id"),

            "day_number":
                day,

            "result":
                result,

            "progress_date":
                str(today)

        }).execute()

    except Exception:

        st.error(
            "RV couldn't save this progress entry."
        )

    if day not in st.session_state.progress_history:

        st.session_state.progress_history[day] = []

    st.session_state.progress_history[day].append({

        "subject":
            topic["subject"],

        "topic":
            topic["topic"],

        "result":
            result,

        "date":
            str(today)

    })

    st.session_state.today_progress[
        topic["id"]
    ] = result


# ============================================================
# LOAD PROGRESS
# ============================================================

def load_progress():

    if not st.session_state.profile_id:

        return

    try:

        result = (
            supabase
            .table("rv_progress")
            .select("*")
            .eq(
                "profile_id",
                st.session_state.profile_id
            )
            .order(
                "day_number"
            )
            .execute()
        )

        history = {}

        for item in result.data:

            day = item["day_number"]

            if day not in history:

                history[day] = []

            topic_name = ""

            for topic in st.session_state.topics:

                if topic.get("id") == item.get(
                    "topic_id"
                ):

                    topic_name = (
                        topic["topic"]
                    )

            history[day].append({

                "subject": "",

                "topic": topic_name,

                "result":
                    item["result"],

                "date":
                    item.get(
                        "progress_date",
                        ""
                    )

            })

        st.session_state.progress_history = history

    except Exception:

        pass


# ============================================================
# RV COACH
# ============================================================

def rv_coach(question):

    name = (
        st.session_state.student_name
        or "there"
    )

    topics = st.session_state.topics

    if not topics:

        return (
            f"Hey {name}! ✦ "
            "Add some topics first and I'll help you."
        )

    ranked = sorted(
        topics,
        key=lambda x:
            calculate_score(x),
        reverse=True
    )

    weakest = min(
        topics,
        key=lambda x:
            x["confidence"]
    )

    closest_exam = min(
        topics,
        key=lambda x:
            x["exam_date"]
    )

    q = question.lower()

    if (
        "weakest" in q
        or "least confident" in q
        or "struggle" in q
    ):

        return f"""
### 🧠 Your weakest topic

**{weakest['subject']} — {weakest['topic']}**

Confidence: **{weakest['confidence']}/5**

Try:

**Recall → Questions → Check mistakes → Review**

You don't need to master everything at once. ✦
"""

    if (
        "toughest exam" in q
        or "closest exam" in q
        or "next exam" in q
    ):

        days = (
            closest_exam["exam_date"]
            - date.today()
        ).days

        return f"""
### 📅 Your most urgent exam

**{closest_exam['subject']} — {closest_exam['topic']}**

Exam date:
**{closest_exam['exam_date'].strftime('%d %B %Y')}**

Days remaining:
**{max(days, 0)}**
"""

    if (
        "review" in q
        or "spaced" in q
    ):

        review = [

            topic

            for topic in topics

            if spaced_repetition_bonus(topic) > 0

        ]

        if not review:

            return (
                f"Nothing is currently due for review, "
                f"{name}! ✦"
            )

        answer = (
            f"### 🔄 Review time, {name}!\n\n"
        )

        for topic in review[:6]:

            answer += (
                f"• **{topic['subject']} — "
                f"{topic['topic']}**\n"
            )

        return answer

    if (
        "progress" in q
    ):

        completed = 0
        partial = 0

        for entries in (
            st.session_state
            .progress_history
            .values()
        ):

            for entry in entries:

                if entry["result"] == "Completed":

                    completed += 1

                elif (
                    entry["result"]
                    == "Partially completed"
                ):

                    partial += 1

        return f"""
### 📈 {name}'s progress

Completed sessions: **{completed}**

Partially completed: **{partial}**

Current RV day: **Day {st.session_state.current_day}**

RV is using this history when calculating
future priorities. ✦
"""

    if (
        "confidence" in q
        or "confident" in q
    ):

        average = (
            sum(
                t["confidence"]
                for t in topics
            )
            / len(topics)
        )

        return f"""
### 🧠 Your confidence

Average confidence:
**{average:.1f}/5**

Lowest-confidence topic:

**{weakest['subject']} — {weakest['topic']}**

Confidence: **{weakest['confidence']}/5**
"""

    # Default = what to study

    top = ranked[0]

    return f"""
### ✦ Hey {name}!

I'd start with:

**{top['subject']} — {top['topic']}**

Priority: **{get_priority(calculate_score(top))}**

Confidence: **{top['confidence']}/5**

Exam:
**{top['exam_date'].strftime('%d %b %Y')}**

I'd give it a focused **40–50 minute session**,
then take a proper break.

You've got this. ✦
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
# NAME
# ============================================================

if not st.session_state.student_name:

    st.header("👋 Let's set up RV")

    name = st.text_input(
        "What's your name?",
        placeholder="Enter your name"
    )

    if st.button(
        "Continue ✦",
        type="primary"
    ):

        if name.strip():

            st.session_state.student_name = (
                name.strip()
            )

            load_profile(
                name.strip()
            )

            load_topics()

            load_progress()

            st.rerun()

        else:

            st.warning(
                "Please enter your name."
            )

else:

    # Make sure profile is loaded

    if not st.session_state.profile_id:

        load_profile(
            st.session_state.student_name
        )

        load_topics()

        load_progress()


# ============================================================
# SIDEBAR
# ============================================================

if st.session_state.student_name:

    with st.sidebar:

        st.header("⚙️ Personalize RV")

        st.write(
            f"Hi, **{st.session_state.student_name}** ✦"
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

        if background != (
            st.session_state.background
        ):

            st.session_state.background = (
                background
            )

            save_profile()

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

        st.session_state.break_mode = (
            break_mode
        )

        if break_mode == "Automatic":

            st.info(
                """
                RV automatically adjusts breaks:

                • Up to 30 min → 5 min break
                • 31–60 min → 10 min
                • 61–90 min → 15 min
                • 91–120 min → 20 min
                • 120+ min → 25 min
                """
            )

        else:

            custom_break = st.number_input(

                "Your break length",

                min_value=5,

                max_value=60,

                value=int(
                    st.session_state
                    .custom_break_minutes
                ),

                step=5

            )

            st.session_state.custom_break_minutes = (
                custom_break
            )

        if st.button(
            "Save settings",
            use_container_width=True
        ):

            save_profile()

            st.success(
                "Saved permanently ✦"
            )

        st.divider()

        number_of_days = st.number_input(

            "📅 Days to plan",

            min_value=1,

            max_value=30,

            value=7

        )


# ============================================================
# MAIN APP
# ============================================================

if st.session_state.student_name:

    name = st.session_state.student_name

    st.success(
        f"Welcome back, {name}! ✦"
    )


    # ========================================================
    # STUDY LIBRARY
    # ========================================================

    st.header("📚 Build your study library")

    if st.session_state.show_add_topic:

        subject = st.text_input(
            "Subject",
            placeholder="e.g. Biology",
            key="subject_input"
        )

        topic_name = st.text_input(
            "Topic",
            placeholder="e.g. Genetics",
            key="topic_input"
        )

        confidence = st.slider(
            "🧠 Confidence",
            1,
            5,
            3,
            key="confidence_input"
        )

        exam_date = st.date_input(
            "📅 Exam date",
            min_value=date.today(),
            value=date.today()
            + timedelta(days=30),
            key="exam_input"
        )

        if st.button(
            "➕ Add topic",
            use_container_width=True
        ):

            if (
                subject.strip()
                and topic_name.strip()
            ):

                new_topic = {

                    "id": None,

                    "subject":
                        subject.strip(),

                    "topic":
                        topic_name.strip(),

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

                save_topic(
                    new_topic
                )

                st.session_state.topics.append(
                    new_topic
                )

                st.success(
                    f"Added {topic_name}! ✦"
                )

                st.session_state.subject_input = ""

                st.session_state.topic_input = ""

                st.rerun()


    if st.session_state.topics:

        if st.button(
            "Done adding topics ✓",
            use_container_width=True
        ):

            st.session_state.show_add_topic = False

            st.rerun()


    # ========================================================
    # TOPICS
    # ========================================================

    if st.session_state.topics:

        st.divider()

        st.header("🧠 Your topics")

        for index, topic in enumerate(
            st.session_state.topics
        ):

            priority = get_priority(
                calculate_score(topic)
            )

            days_left = (
                topic["exam_date"]
                - date.today()
            ).days

            with st.container(
                border=True
            ):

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
                    key=f"remove_{index}"
                ):

                    delete_topic(
                        topic
                    )

                    st.session_state.topics.pop(
                        index
                    )

                    st.rerun()


    # ========================================================
    # AVAILABILITY
    # ========================================================

    if st.session_state.topics:

        st.divider()

        st.header("⏰ Your availability")

        start_time = st.time_input(

            "When do you start studying?",

            value=(
                st.session_state.start_time
            )

        )

        st.session_state.start_time = (
            start_time
        )

        save_profile()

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

                key=f"daily_{day}"

            )

            daily_minutes.append(
                minutes
            )


    # ========================================================
    # GENERATE PLAN
    # ========================================================

    if st.session_state.topics:

        st.divider()

        if st.button(
            "✨ Generate my RV plan",
            type="primary",
            use_container_width=True
        ):

            st.session_state.current_plan = (
                build_plan(

                    st.session_state.topics,

                    daily_minutes,

                    time_to_minutes(
                        start_time
                    )

                )
            )

            st.session_state.plan_generated = True

            st.rerun()


    # ========================================================
    # SHOW PLAN
    # ========================================================

    if st.session_state.plan_generated:

        st.divider()

        st.header(
            f"✨ {name}'s RV plan"
        )

        for day in (
            st.session_state.current_plan
        ):

            st.subheader(
                f"Day {day['day']}"
            )

            if not day["sessions"]:

                st.info(
                    "No study scheduled."
                )

                continue

            current_time = time_to_minutes(
                st.session_state.start_time
            )

            for i, session in enumerate(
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

                current_time += (
                    session["minutes"]
                )

                if i < len(
                    day["sessions"]
                ) - 1:

                    break_time = calculate_break(
                        session["minutes"]
                    )

                    st.caption(
                        f"☕ {break_time}-minute break"
                    )

                    current_time += (
                        break_time
                    )


    # ========================================================
    # TODAY'S PROGRESS
    # ========================================================

    if st.session_state.topics:

        st.divider()

        current_day = (
            st.session_state.current_day
        )

        st.header(
            f"✅ Day {current_day}'s Progress"
        )

        st.write(
            f"How did your studying go today, {name}?"
        )

        unsaved = [

            topic

            for topic in st.session_state.topics

            if topic.get("id")
            not in st.session_state.today_progress

        ]

        if unsaved:

            for topic in unsaved:

                st.write(
                    f"**{topic['subject']} — "
                    f"{topic['topic']}**"
                )

                result = st.selectbox(

                    "Session result",

                    [
                        "Not studied",
                        "Partially completed",
                        "Completed"
                    ],

                    key=f"result_{topic['id']}"

                )

                if st.button(
                    "Save progress",
                    key=f"save_{topic['id']}"
                ):

                    save_progress(

                        topic,

                        result,

                        current_day

                    )

                    st.success(
                        "Saved permanently to RV memory! ✦"
                    )

                    st.rerun()

        else:

            st.success(
                f"Day {current_day} is complete! 🎉"
            )

            if st.button(
                f"Move to Day {current_day + 1} →",
                use_container_width=True
            ):

                st.session_state.current_day += 1

                st.session_state.today_progress = {}

                save_profile()

                st.rerun()


    # ========================================================
    # PROGRESS HISTORY
    # ========================================================

    if st.session_state.progress_history:

        st.divider()

        st.header("📈 Progress History")

        days = sorted(
            st.session_state
            .progress_history
            .keys(),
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

                for entry in (
                    st.session_state
                    .progress_history[day]
                ):

                    if entry["result"] == "Completed":

                        icon = "✅"

                    elif (
                        entry["result"]
                        == "Partially completed"
                    ):

                        icon = "🟡"

                    else:

                        icon = "⚪"

                    st.write(
                        f"{icon} "
                        f"**{entry['topic']}**"
                    )

                    st.caption(
                        entry["result"]
                    )


    # ========================================================
    # ASK RV
    # ========================================================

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

            "How confident am I?",

            "What should I revise tomorrow?",

            "Which topic am I falling behind on?",

            "What should I review before my exam?",

            "Am I spending enough time on my weakest topics?",

            "What should I do after my next study session?"

        ]

        columns = st.columns(2)

        for index, question in enumerate(
            quick_questions
        ):

            with columns[index % 2]:

                if st.button(
                    question,
                    key=f"question_{index}",
                    use_container_width=True
                ):

                    st.session_state.rv_question = (
                        question
                    )

                    st.rerun()


        question = st.text_area(

            "Your question",

            value=(
                st.session_state.rv_question
            ),

            placeholder=(
                "Ask RV about your study plan..."
            )

        )


        if st.button(
            "Ask RV ✦",
            use_container_width=True
        ):

            if question.strip():

                st.session_state.rv_question = (
                    question
                )

                answer = rv_coach(
                    question
                )

                st.markdown(
                    answer
                )

            else:

                st.warning(
                    "Choose a question or type one first."
                )


    # ========================================================
    # RESET
    # ========================================================

    st.divider()

    if st.button(
        "Reset RV"
    ):

        st.session_state.clear()

        st.rerun()
