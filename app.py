import streamlit as st
from datetime import date, timedelta


# ============================================================
# PAGE SETUP
# ============================================================

st.set_page_config(
    page_title="RV",
    page_icon="✦",
    layout="wide"
)


# ============================================================
# SESSION STATE
# ============================================================

if "topics" not in st.session_state:
    st.session_state.topics = []

if "plan_generated" not in st.session_state:
    st.session_state.plan_generated = False

if "current_plan" not in st.session_state:
    st.session_state.current_plan = []

if "student_name" not in st.session_state:
    st.session_state.student_name = ""

if "background" not in st.session_state:
    st.session_state.background = "Pink"


# ============================================================
# BACKGROUND THEMES
# ============================================================

themes = {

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
# HELPER FUNCTIONS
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

    else:
        return 1


def spaced_repetition_bonus(topic):

    if topic["last_studied"] is None:
        return 3

    days_since = (
        date.today() - topic["last_studied"]
    ).days

    intervals = [
        1,
        3,
        7,
        14,
        30
    ]

    review_count = topic["review_count"]

    if review_count < len(intervals):

        if days_since >= intervals[review_count]:

            return 5

    return 0


def calculate_score(topic):

    days_left = (
        topic["exam_date"] - date.today()
    ).days

    days_left = max(
        days_left,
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

    else:
        return "LOW"


def format_time(total_minutes):

    total_minutes = total_minutes % (
        24 * 60
    )

    hour = total_minutes // 60

    minute = total_minutes % 60

    suffix = "AM"

    if hour >= 12:

        suffix = "PM"

    display_hour = hour % 12

    if display_hour == 0:

        display_hour = 12

    return (
        f"{display_hour}:"
        f"{minute:02d} "
        f"{suffix}"
    )


# ============================================================
# BUILD ADAPTIVE PLAN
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

        working_topics.append(
            copy
        )

    plan = []

    for day_number, available in enumerate(
        daily_minutes,
        start=1
    ):

        sessions = []

        remaining = available

        current_time = start_minutes

        while remaining > 0:

            if not working_topics:

                break

            working_topics.sort(
                key=lambda x: x["score"],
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

                "score":
                    topic["score"]

            })

            remaining -= (
                session_length
            )

            current_time += (
                session_length
            )

            topic["score"] = max(
                1,
                topic["score"] - 3
            )

            if remaining > 0:

                current_time += 10

        plan.append({

            "day":
                day_number,

            "sessions":
                sessions
        })

    return plan


# ============================================================
# LOCAL RV COACH
# ============================================================

def local_rv_coach(question):

    question_lower = (
        question.lower()
    )

    topics = (
        st.session_state.topics
    )

    name = (
        st.session_state.student_name
        or "there"
    )

    if not topics:

        return (
            f"Hey {name}! ✦ "
            "Add some topics first and "
            "I'll help you decide what "
            "to study."
        )

    ranked_topics = sorted(
        topics,
        key=lambda topic:
            calculate_score(topic),
        reverse=True
    )

    highest_priority = (
        ranked_topics[0]
    )

    weakest_topic = min(
        topics,
        key=lambda topic:
            topic["confidence"]
    )

    closest_exam_topic = min(
        topics,
        key=lambda topic:
            topic["exam_date"]
    )

    review_topics = []

    for topic in topics:

        if (
            spaced_repetition_bonus(topic)
            > 0
        ):

            review_topics.append(
                topic
            )

    # --------------------------------------------------------
    # STUDY TODAY
    # --------------------------------------------------------

    if (
        "what should i study"
        in question_lower

        or "what do i study"
        in question_lower

        or "study today"
        in question_lower

        or "study now"
        in question_lower

        or "focus on"
        in question_lower
    ):

        score = calculate_score(
            highest_priority
        )

        return f"""
### ✦ Hey {name}!

Your first priority should be:

**{highest_priority['subject']} — {highest_priority['topic']}**

🎯 Priority: **{get_priority(score)}**

🧠 Confidence:
**{highest_priority['confidence']}/5**

📅 Exam:
**{highest_priority['exam_date'].strftime('%d %b %Y')}**

I'd give this topic around **40–50 minutes**.

Then take a short break before moving on.

You've got this, {name}. ✦
"""

    # --------------------------------------------------------
    # WEAKEST
    # --------------------------------------------------------

    if (
        "weakest"
        in question_lower

        or "least confident"
        in question_lower

        or "struggle"
        in question_lower
    ):

        return f"""
### 🧠 {name}'s weakest area

**{weakest_topic['subject']} — {weakest_topic['topic']}**

Confidence:
**{weakest_topic['confidence']}/5**

I'd focus on understanding this topic first.

Try:

1. Review the core ideas.
2. Close your notes.
3. Explain the topic from memory.
4. Do practice questions.
5. Check your mistakes.

Then update your confidence in RV.
"""

    # --------------------------------------------------------
    # CLOSEST EXAM
    # --------------------------------------------------------

    if (
        "closest exam"
        in question_lower

        or "next exam"
        in question_lower

        or "nearest exam"
        in question_lower
    ):

        days_left = (
            closest_exam_topic["exam_date"]
            - date.today()
        ).days

        return f"""
### 📅 {name}'s closest exam

**{closest_exam_topic['subject']} — {closest_exam_topic['topic']}**

Exam:
**{closest_exam_topic['exam_date'].strftime('%d %B %Y')}**

Days remaining:
**{max(days_left, 0)}**

As the exam gets closer, RV will automatically
increase the priority of this topic.
"""

    # --------------------------------------------------------
    # REVIEW
    # --------------------------------------------------------

    if (
        "review"
        in question_lower

        or "spaced repetition"
        in question_lower
    ):

        if review_topics:

            response = f"""
### 🔄 Topics ready for review

Hey {name}, RV thinks these deserve another look:

"""

            for topic in review_topics[:5]:

                response += (
                    f"• **{topic['subject']} — "
                    f"{topic['topic']}**\n"
                )

            response += """

Try active recall instead of only rereading notes.

**Recall → Questions → Check mistakes → Review**

"""

            return response

        return (
            f"Nothing is currently overdue "
            f"for review, {name}! ✦"
        )

    # --------------------------------------------------------
    # MISSED SESSIONS
    # --------------------------------------------------------

    if (
        "missed"
        in question_lower

        or "behind"
        in question_lower
    ):

        missed_topics = [

            topic

            for topic in topics

            if topic[
                "missed_sessions"
            ] > 0

        ]

        if missed_topics:

            response = f"""
### 🫶 Don't panic, {name}.

RV found these topics with missed sessions:

"""

            for topic in missed_topics[:5]:

                response += (
                    f"• **{topic['subject']} — "
                    f"{topic['topic']}** "
                    f"({topic['missed_sessions']} missed)\n"
                )

            response += """

Don't try to cram everything into one day.

RV will increase their priority and spread
the work across your available time.
"""

            return response

        return (
            f"You're currently not showing "
            f"any missed sessions, {name}! ✦"
        )

    # --------------------------------------------------------
    # PRIORITY
    # --------------------------------------------------------

    if (
        "priority"
        in question_lower

        or "important"
        in question_lower

        or "prioritize"
        in question_lower

        or "prioritise"
        in question_lower
    ):

        response = (
            f"### 🎯 {name}'s priorities\n\n"
        )

        for topic in ranked_topics[:5]:

            score = calculate_score(
                topic
            )

            response += (
                f"**{get_priority(score)}** — "
                f"{topic['subject']} — "
                f"{topic['topic']} "
                f"(score: {score})\n\n"
            )

        return response

    # --------------------------------------------------------
    # CONFIDENCE
    # --------------------------------------------------------

    if (
        "confidence"
        in question_lower

        or "confident"
        in question_lower
    ):

        average_confidence = (
            sum(
                topic["confidence"]
                for topic in topics
            )
            / len(topics)
        )

        return f"""
### 🧠 {name}'s confidence

Average confidence:

**{average_confidence:.1f}/5**

Lowest-confidence topic:

**{weakest_topic['subject']} —
{weakest_topic['topic']}**

Confidence:
**{weakest_topic['confidence']}/5**

Keep updating your confidence after studying
so RV can adapt your plan.
"""

    # --------------------------------------------------------
    # DEFAULT
    # --------------------------------------------------------

    return f"""
### ✦ Hey {name}!

I can help you with:

**"What should I study today?"**

**"What is my weakest topic?"**

**"What is my closest exam?"**

**"What topics need review?"**

**"I've fallen behind — what should I do?"**

**"What should I prioritize?"**

**"How confident am I?"**

Ask me one of those and I'll use your
actual RV study data. 🧠✨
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
# SIDEBAR
# ============================================================

with st.sidebar:

    st.header("⚙️ Personalize RV")

    name_input = st.text_input(
        "What's your name?",
        value=st.session_state.student_name,
        placeholder="Enter your name"
    )

    if name_input:

        st.session_state.student_name = (
            name_input
        )

    st.divider()

    selected_background = st.selectbox(
        "🎨 Background",
        [
            "Pink",
            "Blue",
            "Green",
            "Yellow",
            "Orange",
            "Black"
        ],
        index=[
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

    if (
        selected_background
        != st.session_state.background
    ):

        st.session_state.background = (
            selected_background
        )

        st.rerun()

    st.divider()

    number_of_days = st.number_input(
        "📅 Days to plan",
        min_value=1,
        max_value=30,
        value=7
    )

    st.write("### RV considers")

    st.write("""
🧠 Confidence

📅 Exam date

⏰ Available time

🔄 Previous progress

📖 Spaced repetition

❌ Missed sessions
""")


# ============================================================
# WELCOME
# ============================================================

if st.session_state.student_name:

    st.success(
        f"Welcome back, "
        f"{st.session_state.student_name}! ✦"
    )


# ============================================================
# ADD TOPIC
# ============================================================

st.header("📚 Build your study library")

subject = st.text_input(
    "Subject",
    placeholder="Biology"
)

topic_name = st.text_input(
    "Topic",
    placeholder="Genetics"
)

confidence = st.slider(
    "🧠 How confident are you?",
    min_value=1,
    max_value=5,
    value=3,

    help=(
        "1 = I barely understand it\n"
        "5 = I feel very confident"
    )
)

exam_date = st.date_input(
    "📅 Exam date",
    min_value=date.today(),
    value=(
        date.today()
        + timedelta(days=30)
    )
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

        st.session_state.topics.append(
            new_topic
        )

        st.success(
            f"Added {topic_name}! ✦"
        )

        st.rerun()

    else:

        st.warning(
            "Please enter both a subject "
            "and a topic."
        )


# ============================================================
# TOPIC LIST
# ============================================================

if st.session_state.topics:

    st.divider()

    st.header("🧠 Your topics")

    for index, topic in enumerate(
        st.session_state.topics
    ):

        score = calculate_score(
            topic
        )

        priority = get_priority(
            score
        )

        days_left = (
            topic["exam_date"]
            - date.today()
        ).days

        with st.container(
            border=True
        ):

            col1, col2, col3 = (
                st.columns(
                    [3, 2, 1]
                )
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
                    f"📅 {days_left} days"
                )

            with col3:

                st.write(
                    f"**{priority}**"
                )

                st.write(
                    f"Score: {score}"
                )

            if st.button(
                "🗑️ Remove",
                key=f"remove_{index}"
            ):

                st.session_state.topics.pop(
                    index
                )

                st.rerun()


# ============================================================
# AVAILABLE TIME + START TIME
# ============================================================

if st.session_state.topics:

    st.divider()

    st.header("⏰ Your availability")

    st.write(
        "Tell RV when you can start studying "
        "and how much time you have."
    )

    start_time = st.time_input(
        "🕐 What time do you usually start?",
        value=(
            __import__("datetime")
            .time(16, 0)
        )
    )

    start_minutes = (
        start_time.hour * 60
        + start_time.minute
    )

    daily_minutes = []

    for day in range(
        number_of_days
    ):

        minutes = st.number_input(

            f"Day {day + 1} — "
            "study time (minutes)",

            min_value=0,

            max_value=600,

            value=60,

            key=f"minutes_{day}"

        )

        daily_minutes.append(
            minutes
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

        st.session_state.current_plan = (
            build_plan(
                st.session_state.topics,
                daily_minutes,
                start_minutes
            )
        )

        st.session_state.plan_generated = (
            True
        )

        st.rerun()


# ============================================================
# SHOW PLAN
# ============================================================

if st.session_state.plan_generated:

    st.divider()

    name = (
        st.session_state.student_name
        or "there"
    )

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
                "🌙 No study scheduled."
            )

            continue

        current_time = start_minutes

        for session in (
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

📚 **{session['subject']} —
{session['topic']}**

🎯 Priority:
**{session['score']}**

⏱️ {session['minutes']} minutes
"""
            )

            current_time += (
                session["minutes"]
            )

            if (
                current_time
                < start_minutes
                + daily_minutes[
                    day["day"] - 1
                ]
            ):

                st.caption(
                    "☕ 10-minute break"
                )

                current_time += 10


# ============================================================
# PROGRESS
# ============================================================

if st.session_state.topics:

    st.divider()

    st.header(
        "✅ Today's progress"
    )

    name = (
        st.session_state.student_name
        or "there"
    )

    st.write(
        f"How did studying go today, {name}?"
    )

    for index, topic in enumerate(
        st.session_state.topics
    ):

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
            key=f"result_{index}"
        )

        if st.button(
            "Save progress",
            key=f"save_{index}"
        ):

            if result == "Completed":

                topic["last_studied"] = (
                    date.today()
                )

                topic["last_completed"] = (
                    True
                )

                topic["review_count"] += (
                    1
                )

                topic["missed_sessions"] = (
                    0
                )

                st.success(
                    f"Great job, {name}! "
                    "RV recorded it. ✦"
                )

            elif (
                result
                == "Partially completed"
            ):

                topic["last_studied"] = (
                    date.today()
                )

                topic["last_completed"] = (
                    False
                )

                topic["missed_sessions"] += (
                    1
                )

                st.warning(
                    "RV will give this topic "
                    "extra attention."
                )

            else:

                topic["last_completed"] = (
                    False
                )

                topic["missed_sessions"] += (
                    1
                )

                st.info(
                    "No worries — RV will adapt."
                )

            st.rerun()


# ============================================================
# ASK RV
# ============================================================

if st.session_state.topics:

    st.divider()

    st.header("🤖 Ask RV")

    st.write(
        "Ask RV about your study plan, "
        "priorities or progress."
    )

    question = st.text_area(
        "What do you want to know?",
        placeholder=(
            "e.g. What should I study today?"
        )
    )

    if st.button(
        "Ask RV ✦",
        use_container_width=True
    ):

        if question.strip():

            answer = local_rv_coach(
                question
            )

            st.markdown(
                answer
            )

        else:

            st.warning(
                "Type a question first! ✦"
            )


# ============================================================
# RESET
# ============================================================

st.divider()

if st.button(
    "Reset RV"
):

    st.session_state.topics = []

    st.session_state.plan_generated = (
        False
    )

    st.session_state.current_plan = []

    st.rerun()
