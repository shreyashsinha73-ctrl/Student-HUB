"""Student Hub: a Streamlit frontend for the student FastAPI backend."""
import html
import re

import pandas as pd
import plotly.express as px
import streamlit as st

import api_client as api

PAGES = ["Dashboard", "All Students", "Add Student", "Search Student",
         "Edit Student", "Delete Student", "Analytics", "API Status"]
COLUMNS = ["id", "name", "age", "course", "marks", "grade", "email"]
LABELS = {"id": "Student ID", "name": "Name", "age": "Age", "course": "Course",
          "marks": "Marks", "grade": "Grade", "email": "Email"}
GRADES = ["A+", "A", "B+", "B", "C", "F"]
COLORS = {"A+": "#22C55E", "A": "#4ADE80", "B+": "#38BDF8",
          "B": "#818CF8", "C": "#FBBF24", "F": "#F87171"}
CSS = """
<style>
.stApp {background: radial-gradient(1000px 500px at 85% -10%, #2a1f55 0%, #111218 60%);}
[data-testid="stSidebar"] {background:#0F1016; border-right:1px solid #262938;}
[data-testid="stMetric"], [data-testid="stForm"], .profile {
  background:#1B1D27; border:1px solid #2B2E40; border-radius:14px;
  padding:18px; box-shadow:0 8px 24px #0005;}
[data-testid="stMetric"] {border-top:2px solid #8B5CF6;}
.brand {font-size:1.5rem; font-weight:800; color:#A78BFA;}
.profile h3 {margin:0;} .profile p {margin:6px 0; color:#B9BCCB;}
.badge {padding:3px 12px; border-radius:20px; color:#10111A; font-weight:700;}
</style>
"""


# ---------- data helpers ----------
def grade_for(marks):
    """Mirror the backend's grade rule (grades are not stored in students.json)."""
    if marks >= 90:
        return "A+"
    for limit, grade in ((80, "A"), (70, "B+"), (60, "B"), (50, "C")):
        if marks > limit:
            return grade
    return "F"


def to_frame(records):
    """Accept {id: info} or [info, ...] and return a table with grades."""
    if isinstance(records, dict):
        records = [{"id": key, **value} for key, value in records.items()]
    frame = pd.DataFrame(records, columns=COLUMNS)
    frame["grade"] = frame["marks"].map(grade_for)
    return frame


@st.cache_data(ttl=15, show_spinner=False)
def fetch(name, *args):
    """Cached read. Errors are raised, so they are never cached."""
    return getattr(api, name)(*args)


def all_students():
    return to_frame(fetch("get_students"))


def validate(data):
    """Return a list of problems with a complete student record."""
    errors = []
    name, course = data["name"], data["course"]
    if not 2 <= len(name) <= 50 or not name.replace(" ", "").isalpha():
        errors.append("Name must be 2 to 50 characters, letters and spaces only.")
    if not 2 <= len(course) <= 50:
        errors.append("Course must be 2 to 50 characters.")
    if not 0 < data["age"] <= 100:
        errors.append("Age must be between 1 and 100.")
    if not 0 <= data["marks"] <= 100:
        errors.append("Marks must be between 0 and 100.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}", data["email"]):
        errors.append("Enter a valid email address.")
    return errors


# ---------- shared UI ----------
def go_to(page):
    st.session_state.page = page


def finish(message, student_id=None):
    """After a change: clear the cache, reset forms and show a notice."""
    fetch.clear()
    st.session_state.nonce += 1
    st.session_state.flash = (message, student_id)
    st.rerun()


def empty_state():
    st.info("No students yet. Add your first student to get started.")
    st.button("Add the first student", type="primary",
              on_click=go_to, args=("Add Student",))


def table(frame):
    styled = frame[COLUMNS].rename(columns=LABELS).style.map(
        lambda g: f"color: {COLORS.get(g, 'white')}; font-weight: 700", subset=["Grade"])
    st.dataframe(styled, hide_index=True)


def profile(student):
    safe = {key: html.escape(str(value)) for key, value in student.items()}
    grade = grade_for(student["marks"])
    st.markdown(
        f"""<div class="profile"><h3>{safe['name']}</h3><p>ID: {safe['id']}</p>
        <p>Course: {safe['course']}</p><p>Age: {safe['age']}</p>
        <p>Email: {safe['email']}</p><p>Marks: <b>{safe['marks']}</b>
        <span class="badge" style="background:{COLORS[grade]}">{grade}</span></p></div>""",
        unsafe_allow_html=True)


def pick_student(key):
    """Select an existing ID (type to search). Returns the record or None."""
    frame = all_students()
    if frame.empty:
        empty_state()
        return None
    student_id = st.selectbox("Student ID", sorted(frame["id"]), index=None,
                              placeholder="Choose or type an ID", key=key)
    if not student_id:
        return None
    return {"id": student_id, **api.get_student(student_id)}


def charts(frame):
    by_course = frame.groupby("course", as_index=False).agg(
        students=("id", "count"), average=("marks", "mean"))
    grades = frame["grade"].value_counts().reindex(GRADES, fill_value=0).reset_index()
    grades.columns = ["grade", "students"]
    top = frame.nlargest(5, "marks")

    figures = [
        px.bar(by_course, x="course", y="students", title="Students by course"),
        px.histogram(frame, x="marks", nbins=10, title="Marks distribution"),
        px.bar(grades, x="grade", y="students", color="grade",
               color_discrete_map=COLORS, title="Grade distribution"),
        px.bar(by_course, x="course", y="average", range_y=[0, 100],
               title="Average marks by course"),
        px.bar(top, x="marks", y="id", orientation="h", hover_data=["name"],
               range_x=[0, 100], title="Top 5 performers"),
    ]
    figures[-1].update_yaxes(autorange="reversed", type="category")
    columns = st.columns(2)
    for index, figure in enumerate(figures):
        figure.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                             plot_bgcolor="rgba(0,0,0,0)", showlegend=False,
                             colorway=["#8B5CF6", "#3B82F6"])
        columns[index % 2].plotly_chart(figure)


# ---------- pages ----------
def dashboard():
    frame = all_students()
    if frame.empty:
        return empty_state()
    metrics = [
        ("Total students", len(frame)),
        ("Average marks", f"{frame['marks'].mean():.1f}"),
        ("Highest marks", int(frame["marks"].max())),
        ("Lowest marks", int(frame["marks"].min())),
        ("Courses", frame["course"].str.lower().nunique()),
        ("Average age", f"{frame['age'].mean():.1f}"),
    ]
    columns = st.columns(3)
    for index, (label, value) in enumerate(metrics):
        columns[index % 3].metric(label, value)
    st.subheader("Students")
    table(frame)
    charts(frame)


def students_page():
    frame = all_students()
    if frame.empty:
        return empty_state()
    courses = sorted(frame["course"].unique(), key=str.lower)
    first, second, third, fourth = st.columns(4)
    course = first.selectbox("Course", ["All courses", *courses])
    sort_by = second.selectbox("Sort by", ["none", "marks", "age", "name"])
    order = third.selectbox("Order", ["asc", "desc"], disabled=sort_by == "none")
    limit = fourth.selectbox("Rows per page", [5, 10, 25, 50], index=1)
    search = st.text_input("Search name or ID").strip().lower()

    # /paginate cannot filter or sort, so use it only when neither is requested.
    if course == "All courses" and sort_by == "none" and not search:
        pages = max(1, -(-len(frame) // limit))
        page = st.number_input("Page", 1, pages, 1)
        result = to_frame(fetch("paginate_students", page, limit)["students"])
        st.caption(f"Page {page} of {pages}. Server-side pagination (/paginate).")
        return table(result)

    notes = []
    if sort_by != "none":
        result = to_frame(fetch("sort_students", sort_by, order))
        notes.append("Sorting: server (/sort)")
    else:
        result = frame
    if course != "All courses":
        matching = fetch("filter_students", course)
        result = result[result["id"].isin(matching)]
        notes.append("Course filter: server (/filter), combined here by ID")
    if search:
        text = result["name"] + " " + result["id"]
        result = result[text.str.lower().str.contains(search, regex=False)]
        notes.append("Search: client")
    pages = max(1, -(-len(result) // limit))
    page = st.number_input("Page", 1, pages, 1)
    notes.append("Pagination: client")
    st.caption(f"{len(result)} matches, page {page} of {pages}. " + ". ".join(notes) + ".")
    table(result.iloc[(page - 1) * limit: page * limit])


def add_page():
    nonce = st.session_state.nonce
    with st.form(f"add_{nonce}"):
        left, right = st.columns(2)
        student_id = left.text_input("Student ID", placeholder="S001", key=f"id_{nonce}")
        name = right.text_input("Full name", key=f"name_{nonce}")
        age = left.number_input("Age", 1, 100, 18, key=f"age_{nonce}")
        course = right.text_input("Course", max_chars=50, key=f"course_{nonce}")
        marks = left.number_input("Marks", 0, 100, 0, key=f"marks_{nonce}")
        email = right.text_input("Email", key=f"email_{nonce}")
        submitted = st.form_submit_button("CREATE STUDENT", type="primary")
    if not submitted:
        return
    data = {"id": student_id.strip(), "name": name.strip(), "age": int(age),
            "course": course.strip(), "marks": int(marks), "email": email.strip()}
    errors = validate(data)
    if not re.fullmatch(r"[A-Za-z0-9_-]+", data["id"]):
        errors.insert(0, "Student ID is required: letters, numbers, - or _ only.")
    if errors:
        for error in errors:
            st.error(error)
        return
    with st.spinner("Creating student..."):
        fetch.clear()
        if data["id"] in fetch("get_students"):
            return st.error("That Student ID already exists.")
        api.create_student(data)
    finish("Student created.", data["id"])


def search_page():
    with st.form("search"):
        student_id = st.text_input("Student ID", placeholder="S001").strip()
        st.form_submit_button("Find student", type="primary")
    if not student_id:
        return
    if not re.fullmatch(r"[A-Za-z0-9_ -]+", student_id):
        return st.error("That ID contains characters that are not supported.")
    profile({"id": student_id, **api.get_student(student_id)})


def edit_page():
    nonce = st.session_state.nonce
    current = pick_student("edit_id")
    if current is None:
        return
    key = f"{current['id']}_{nonce}"
    with st.form(f"edit_{key}"):
        st.caption(f"Editing {current['id']}. The ID cannot be changed.")
        values = {
            "name": st.text_input("Full name", current["name"], key=f"n_{key}").strip(),
            "age": int(st.number_input("Age", 1, 100, current["age"], key=f"a_{key}")),
            "course": st.text_input("Course", current["course"], key=f"c_{key}").strip(),
            "marks": int(st.number_input("Marks", 0, 100, current["marks"], key=f"m_{key}")),
            "email": st.text_input("Email", current["email"], key=f"e_{key}").strip(),
        }
        submitted = st.form_submit_button("Save changes", type="primary")
    if not submitted:
        return
    changes = {k: v for k, v in values.items() if v != current[k]}
    if not changes:
        return st.info("Nothing changed.")
    errors = validate(values)
    if changes.get("age") == 100:
        errors.append("The update endpoint only accepts a new age below 100.")
    if errors:
        for error in errors:
            st.error(error)
        return
    # The backend's update model requires `email`, even when it is unchanged.
    with st.spinner("Saving..."):
        api.update_student(current["id"], {**changes, "email": values["email"]})
    finish("Student updated.", current["id"])


def delete_page():
    current = pick_student("delete_id")
    if current is None:
        return
    profile(current)
    confirmed = st.checkbox(
        f"I want to permanently delete {current['id']}",
        key=f"confirm_{current['id']}_{st.session_state.nonce}")
    if st.button("Delete student", type="primary", disabled=not confirmed):
        with st.spinner("Deleting..."):
            api.delete_student(current["id"])
        finish(f"Student {current['id']} deleted.")


def analytics_page():
    frame = all_students()
    if frame.empty:
        return empty_state()
    averages = frame.groupby("course")["marks"].mean()
    first, second, third = st.columns(3)
    first.metric("Pass rate (grade above F)", f"{(frame['grade'] != 'F').mean():.0%}")
    second.metric("Median marks", f"{frame['marks'].median():.1f}")
    third.metric("A or A+ students", int(frame["grade"].isin(["A+", "A"]).sum()))
    st.success(f"Strongest course: {averages.idxmax()} (average {averages.max():.1f})")
    charts(frame)


def status_page():
    st.caption(f"Backend: {api.BASE_URL}")
    st.button("Check again")
    for path in ("/", "/student"):
        online, latency, message = api.ping(path)
        show = st.success if online else st.error
        show(f"GET {path}: {'online' if online else 'offline'}, {latency} ms. {message}")
    st.caption("POST, PUT and DELETE are not probed because they would change data.")


def login_screen():
    st.markdown('<div class="brand">STUDENT HUB</div>', unsafe_allow_html=True)
    st.caption("Sign in to manage student records.")

    tab_login, tab_register = st.tabs(["Login", "Register"])

    with tab_login:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign in", type="primary")
        if submitted:
            if not username or not password:
                st.error("Enter both username and password.")
            else:
                try:
                    data = api.login_user(username.strip(), password)
                    st.session_state["access_token"] = data["access_token"]
                    st.session_state["username"] = username.strip()
                    fetch.clear()
                    st.rerun()
                except api.APIError as exc:
                    st.error(str(exc))

    with tab_register:
        with st.form("register_form"):
            new_user = st.text_input("Username", key="reg_user")
            new_email = st.text_input("Email", key="reg_email")
            new_password = st.text_input("Password", type="password", key="reg_pass")
            submitted = st.form_submit_button("Create account", type="primary")
        if submitted:
            if not new_user or not new_email or not new_password:
                st.error("All fields are required.")
            else:
                try:
                    api.register_user(new_user.strip(), new_email.strip(), new_password)
                    st.success("Account created! Switch to the Login tab to sign in.")
                except api.APIError as exc:
                    st.error(str(exc))

def main():
    st.set_page_config(page_title="Student Hub", page_icon="🎓", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    st.session_state.setdefault("nonce", 0)

    if not st.session_state.get("access_token"):
        login_screen()
        return

    st.sidebar.markdown('<div class="brand">STUDENT HUB</div>', unsafe_allow_html=True)
    st.sidebar.caption(f"Signed in as {st.session_state.get('username', 'user')}")
    page = st.sidebar.radio("Navigation", PAGES, key="page")
    st.sidebar.button("Refresh data", on_click=fetch.clear)
    if st.sidebar.button("Logout"):
        st.session_state.pop("access_token", None)
        st.session_state.pop("username", None)
        fetch.clear()
        st.rerun()

    st.title(page)

    if "flash" in st.session_state:
        message, student_id = st.session_state.pop("flash")
        st.success(message)
        if student_id:
            try:
                profile({"id": student_id, **api.get_student(student_id)})
            except api.APIError as exc:
                st.warning(str(exc))

    renderers = [dashboard, students_page, add_page, search_page,
                 edit_page, delete_page, analytics_page, status_page]
    try:
        renderers[PAGES.index(page)]()
    except api.APIError as exc:
        if str(exc).startswith("401:"):
            st.session_state.pop("access_token", None)
            st.session_state.pop("username", None)
            fetch.clear()
            st.rerun()
        st.error(str(exc))
    except (KeyError, TypeError, ValueError):
        st.error("Some student data is incomplete or malformed. Check students.json.")


if __name__ == "__main__":
    main()