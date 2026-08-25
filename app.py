import streamlit as st
from datetime import date, timedelta
from openai import OpenAI


# ============================================================
# PAGE SETUP
# ============================================================

st.set_page_config(
    page_title="RV",
    page_icon="✦",
    layout="wide"
)


# ============================================================
# RV STYLING
# ============================================================

st.markdown("""
<style>

.main {
    background-color: #fff8fc;
}

.rv-title {
    font-size: 52px;
    font-weight: 700;
    margin-bottom: 0;
}

.rv-subtitle {
    font-size: 18px;
    opacity: 0.7;
    margin-top: 0;
}

</style>
""", unsafe_allow_html=True)


# ============================================================
# SESSION STATE
# ============================================================

if "topics" not in st.session_state:
    st.session_state.topics = []

if "plan_generated" not in st.session_state:
    st.session_state.plan_generated = False

if "current_plan" not in st.session_state:
    st.session_state.current_plan = []


# ============================================================
# FUNCTIONS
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

    review_count = topic["review_count"]

    intervals = [1, 3, 7, 14, 30]

    if review_count < len(intervals):

        if days_since >= intervals[review_count]:
            return 5

    return 0


def calculate_score(topic):

    days_left = (
        topic["exam_date"] - date.today()
    ).days

    days_left = max(days_left, 0)

    urgency = calculate_urgency(days_left)

    confidence_need = 6 - topic["confidence"]

    review_bonus = spaced_repetition_bonus(topic)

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
# BUILD ADAPTIVE PLAN
# ============================================================

def build_plan(topics, daily_minutes):

    working_topics = []

    for topic in topics:

        copy = topic.copy()

        copy["score"] = calculate_score(copy)

        working_topics.append(copy)

    plan = []

    for day_number, available in enumerate(
        daily_minutes,
        start=1
    ):

        sessions = []

        remaining = available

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
                "subject": topic["subject"],
                "topic": topic["topic"],
                "minutes": session_length,
                "score": topic["score"]
            })

            remaining -= session_length

            topic["score"] = max(
                1,
                topic["score"] - 3
            )

        plan.append({
            "day": day_number,
            "sessions": sessions
        })

    return plan


# ============================================================
# AI COACH
# ============================================================

def ask_rv(question):

    try:

        if "OPENAI_API_KEY" not in st.secrets:

            return (
                "Your RV AI coach isn't connected yet. "
                "The planner itself still works!"
            )

        client = OpenAI(
            api_key=st.secrets["OPENAI_API_KEY"]
        )

        study_data = []

        for topic in st.session_state.topics:

            score = calculate_score(topic)

            study_data.append({
                "subject": topic["subject"],
                "topic": topic["topic"],
                "confidence": topic["confidence"],
                "exam_date": str(
                    topic["exam_date"]
                ),
                "priority": get_priority(score),
                "score": score,
                "review_count": topic["review_count"],
                "missed_sessions": topic[
                    "missed_sessions"
                ]
            })

        prompt = f"""
You are RV, a friendly adaptive study assistant.

Student study data:

{study_data}

Student question:

{question}

Give a concise and useful answer.

Use the student's actual study data.
Do not invent information.
Do not invent exam dates or grades.
Be encouraging but practical.

If the student asks what they should study,
prioritize topics using the information provided.
"""

        response = client.responses.create(
            model="gpt-5.6",
            input=prompt
        )

        return response.output_text

    except Exception:

        return (
            "I couldn't connect to RV's AI coach right now, "
            "but your study planner is still working."
        )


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

st.divider()


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.header("⚙️ Settings")

    student_name = st.text_input(
        "Your name",
        value="Student"
    )

    number_of_days = st.number_input(
        "Days to plan",
        min_value=1,
        max_value=30,
        value=7
    )

    st.divider()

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
    "Confidence",
    min_value=1,
    max_value=5,
    value=3,
    help="1 = I barely understand it, 5 = I feel very confident."
)

exam_date = st.date_input(
    "Exam date",
    min_value=date.today(),
    value=date.today() + timedelta(days=30)
)


if st.button(
    "➕ Add topic",
    use_container_width=True
):

    if subject.strip() and topic_name.strip():

        new_topic = {

            "subject": subject,

            "topic": topic_name,

            "confidence": confidence,

            "exam_date": exam_date,

            "last_studied": None,

            "last_completed": None,

            "review_count": 0,

            "missed_sessions": 0

        }

        st.session_state.topics.append(
            new_topic
        )

        st.success(
            f"Added {topic_name}!"
        )

        st.rerun()

    else:

        st.warning(
            "Please enter both a subject and topic."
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

        score = calculate_score(topic)

        priority = get_priority(score)

        days_left = (
            topic["exam_date"] - date.today()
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
# AVAILABLE TIME
# ============================================================

if st.session_state.topics:

    st.divider()

    st.header("⏰ Your availability")

    st.write(
        "Tell RV how much time you can study each day."
    )

    daily_minutes = []

    for day in range(
        number_of_days
    ):

        minutes = st.number_input(
            f"Day {day + 1} study time",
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
                daily_minutes
            )
        )

        st.session_state.plan_generated = True

        st.rerun()


# ============================================================
# SHOW PLAN
# ============================================================

if st.session_state.plan_generated:

    st.divider()

    st.header("✨ RV's adaptive plan")

    for day in st.session_state.current_plan:

        st.subheader(
            f"Day {day['day']}"
        )

        if not day["sessions"]:

            st.info(
                "🌙 No study scheduled."
            )

            continue

        current_time = 16 * 60

        for session in day["sessions"]:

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

🎯 Priority: {session['score']}

⏱️ {session['minutes']} minutes
"""
            )

            current_time += (
                session["minutes"]
            )

            st.caption(
                "☕ 10-minute break"
            )

            current_time += 10


# ============================================================
# PROGRESS
# ============================================================

if st.session_state.topics:

    st.divider()

    st.header("✅ Today's progress")

    st.write(
        "Tell RV what actually happened."
    )

    for index, topic in enumerate(
        st.session_state.topics
    ):

        st.write(
            f"**{topic['subject']} — "
            f"{topic['topic']}**"
        )

        result = st.selectbox(
            "What happened?",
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

                topic["last_completed"] = True

                topic["review_count"] += 1

                topic["missed_sessions"] = 0

                st.success(
                    "Completed! RV recorded it ✦"
                )

            elif result == "Partially completed":

                topic["last_studied"] = (
                    date.today()
                )

                topic["last_completed"] = False

                topic["missed_sessions"] += 1

                st.warning(
                    "RV will give this topic extra attention."
                )

            else:

                topic["last_completed"] = False

                topic["missed_sessions"] += 1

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

    question = st.text_area(
        "What do you need help with?",
        placeholder=(
            "What should I focus on most?"
        )
    )

    if st.button(
        "Ask RV ✦"
    ):

        if question.strip():

            answer = ask_rv(
                question
            )

            st.write(answer)


# ============================================================
# RESET
# ============================================================

st.divider()

if st.button("Reset RV"):

    st.session_state.topics = []

    st.session_state.plan_generated = False

    st.session_state.current_plan = []

    st.rerun()
