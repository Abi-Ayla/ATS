import streamlit as st
import requests

# ==========================
# CONFIG
# ==========================

BASE_URL = "http://localhost:8000"

st.set_page_config(
    page_title="ATS System",
    page_icon="💼",
    layout="wide"
)

# ==========================
# SESSION STATE INIT
# ==========================

if "token" not in st.session_state:
    st.session_state.token = None
if "role" not in st.session_state:
    st.session_state.role = None
if "username" not in st.session_state:
    st.session_state.username = None
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "current_page" not in st.session_state:
    st.session_state.current_page = "dashboard"

# ==========================
# HELPER FUNCTIONS
# ==========================

def auth_header():
    return {"Authorization": f"Bearer {st.session_state.token}"}

def api_get(endpoint):
    try:
        return requests.get(f"{BASE_URL}{endpoint}")
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to FastAPI. Make sure it is running on localhost:8000.")
        return None

def api_post(endpoint, data):
    try:
        return requests.post(f"{BASE_URL}{endpoint}", json=data)
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to FastAPI.")
        return None

def api_post_auth(endpoint, data=None):
    try:
        return requests.post(
            f"{BASE_URL}{endpoint}",
            json=data,
            headers=auth_header()
        )
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to FastAPI.")
        return None

def api_put(endpoint, data):
    try:
        return requests.put(f"{BASE_URL}{endpoint}", json=data)
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to FastAPI.")
        return None

def api_delete(endpoint):
    try:
        return requests.delete(f"{BASE_URL}{endpoint}")
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to FastAPI.")
        return None

def get_error(res):
    try:
        return res.json().get("detail", "Something went wrong.")
    except Exception:
        return f"Error (status {res.status_code})"

# ==========================
# PAGE — LOGIN / REGISTER
# ==========================

def page_auth():
    st.title("💼 ATS — Applicant Tracking System")
    st.caption("Login or register to get started.")
    st.markdown("---")

    tab_login, tab_register = st.tabs(["🔐 Login", "📝 Register"])

    with tab_login:
        st.subheader("Login")
        username = st.text_input("Username", key="login_user")
        password = st.text_input("Password", type="password", key="login_pass")
        role = st.selectbox("I am logging in as", ["candidate", "company"], key="login_role")

        if st.button("Login", use_container_width=True, type="primary"):
            if not username or not password:
                st.warning("Please enter both username and password.")
            else:
                res = api_post("/login", {
                    "username": username,
                    "password": password,
                    "role": role
                })
                if res is None:
                    pass
                elif res.status_code == 200:
                    data = res.json()
                    st.session_state.token = data["access_token"]
                    st.session_state.role = role
                    st.session_state.username = username
                    st.session_state.logged_in = True
                    st.session_state.current_page = "dashboard"
                    st.rerun()
                else:
                    st.error(f"❌ {get_error(res)}")

    with tab_register:
        st.subheader("Create Account")
        new_user = st.text_input("Choose a Username", key="reg_user")
        new_pass = st.text_input("Choose a Password", type="password", key="reg_pass")
        new_role = st.selectbox("I am a", ["candidate", "company"], key="reg_role")

        if st.button("Register", use_container_width=True, type="primary"):
            if not new_user or not new_pass:
                st.warning("Please fill in all fields.")
            else:
                res = api_post("/register", {
                    "username": new_user,
                    "password": new_pass,
                    "role": new_role
                })
                if res is None:
                    pass
                elif res.status_code == 200:
                    st.success("✅ Registered! Now go to the Login tab and sign in.")
                else:
                    st.error(f"❌ {get_error(res)}")

# ==========================
# PAGE — DASHBOARD
# ==========================

def page_dashboard():
    st.header("📊 Dashboard")
    st.markdown("---")
    st.info(
        f"Welcome, **{st.session_state.username}**! "
        f"You are logged in as `{st.session_state.role}`."
    )

    res = api_get("/dashboard")
    if res and res.status_code == 200:
        data = res.json()
        col1, col2, col3 = st.columns(3)
        col1.metric("📋 Total Jobs", data["total_jobs"])
        col2.metric("📨 Total Applications", data["total_applications"])
        col3.metric("✅ Hired Candidates", data["hired_candidates"])
    else:
        st.error("Could not load dashboard data.")

# ==========================
# PAGE — JOBS
# ==========================

def page_jobs():
    st.header("📋 Job Listings")
    st.markdown("---")

    if st.session_state.role == "company":
        with st.expander("➕ Post a New Job"):
            title = st.text_input("Job Title", key="job_title")
            description = st.text_area("Job Description", key="job_desc")
            location = st.text_input("Location", key="job_loc")

            if st.button("Post Job", type="primary"):
                if not title or not description or not location:
                    st.warning("Please fill in all fields.")
                elif not st.session_state.token:
                    st.error("❌ Session expired. Please logout and login again.")
                else:
                    res = api_post_auth("/job", {
                        "title": title,
                        "description": description,
                        "location": location
                    })
                    if res and res.status_code == 200:
                        st.success("✅ Job posted!")
                        st.rerun()
                    elif res and res.status_code == 401:
                        st.error("❌ Session expired. Please logout and login again.")
                    elif res and res.status_code == 403:
                        st.error("❌ Only company accounts can post jobs.")
                    elif res:
                        st.error(f"❌ {get_error(res)}")

    res = api_get("/jobs")
    if res and res.status_code == 200:
        jobs = res.json()
        if not jobs:
            st.info("No jobs posted yet.")
        else:
            for job in jobs:
                with st.container(border=True):
                    col1, col2 = st.columns([4, 1])
                    with col1:
                        st.markdown(f"### {job['title']}")
                        st.markdown(f"📍 {job['location']}")
                        st.markdown(f"📝 {job['description']}")
                    with col2:
                        st.markdown("**Job ID**")
                        st.markdown(f"### `{job['id']}`")
    else:
        st.error("Could not load jobs.")

# ==========================
# PAGE — CANDIDATES
# ==========================

def page_candidates():
    st.header("👤 Candidate Management")
    st.markdown("---")

    tab_all, tab_add, tab_search, tab_update, tab_delete = st.tabs([
        "All", "Add", "Search", "Update Status", "Delete"
    ])

    with tab_all:
        res = api_get("/candidates")
        if res and res.status_code == 200:
            candidates = res.json()
            if not candidates:
                st.info("No candidates yet.")
            else:
                for c in candidates:
                    with st.container(border=True):
                        col1, col2, col3, col4 = st.columns([2, 3, 2, 1])
                        col1.markdown(f"**{c['name']}**")
                        col2.markdown(c['email'])
                        col3.markdown(f"`{c['status']}`")
                        col4.markdown(f"ID: `{c['id']}`")

    with tab_add:
        name = st.text_input("Full Name", key="add_name")
        email = st.text_input("Email", key="add_email")
        status = st.selectbox("Status", [
            "applied", "shortlisted", "interview", "hired", "rejected"
        ], key="add_status")

        if st.button("Add Candidate", type="primary"):
            if not name or not email:
                st.warning("Name and email are required.")
            else:
                res = api_post("/candidate", {
                    "name": name,
                    "email": email,
                    "status": status
                })
                if res and res.status_code == 200:
                    st.success("✅ Candidate added!")
                elif res:
                    st.error(f"❌ {get_error(res)}")

    with tab_search:
        s_name = st.text_input("Name (optional)", key="s_name")
        s_email = st.text_input("Email (optional)", key="s_email")
        s_status = st.selectbox("Status (optional)", [
            "", "applied", "shortlisted", "interview", "hired", "rejected"
        ], key="s_status")

        if st.button("Search", type="primary"):
            params = {}
            if s_name:   params["name"] = s_name
            if s_email:  params["email"] = s_email
            if s_status: params["status"] = s_status
            try:
                res = requests.get(f"{BASE_URL}/candidates/search", params=params)
                results = res.json()
                if not results:
                    st.info("No candidates matched.")
                else:
                    for c in results:
                        st.markdown(
                            f"- **{c['name']}** | {c['email']} | "
                            f"`{c['status']}` | ID: `{c['id']}`"
                        )
            except Exception as e:
                st.error(f"Search failed: {e}")

    with tab_update:
        cand_id = st.number_input(
            "Candidate ID", min_value=1, step=1, key="upd_id"
        )
        new_status = st.selectbox("New Status", [
            "applied", "shortlisted", "interview", "hired", "rejected"
        ], key="upd_status")
        if st.button("Update Status", type="primary"):
            res = api_put(
                f"/candidate_update/{int(cand_id)}",
                {"status": new_status}
            )
            if res and res.status_code == 200:
                st.success("✅ Status updated!")
            elif res:
                st.error(f"❌ {get_error(res)}")

    with tab_delete:
        del_id = st.number_input(
            "Candidate ID to delete", min_value=1, step=1, key="del_id"
        )
        st.warning("⚠️ This permanently removes the candidate.")
        if st.button("Delete Candidate", type="primary"):
            res = api_delete(f"/candidate/{int(del_id)}")
            if res and res.status_code == 200:
                st.success("✅ Deleted.")
            elif res:
                st.error(f"❌ {get_error(res)}")

# ==========================
# PAGE — APPLY FOR JOB
# FIX 1: Added token check before submitting
# FIX 2: Unique filename using candidate_id + job_id
#         to prevent file overwrite collisions
# FIX 3: Explicit status code error messages
#         so 401/403/400 are clearly communicated
# FIX 4: auth_header() called inline (not via helper)
#         to ensure latest token is always used
# ==========================

def page_apply():
    st.header("📨 Apply for a Job")
    st.markdown("---")

    # Token guard — catch expired sessions before the form
    if not st.session_state.token:
        st.error("❌ Your session has expired. Please logout and login again.")
        return

    res = api_get("/jobs")
    if not res or res.status_code != 200:
        st.error("Could not load jobs.")
        return

    jobs = res.json()
    if not jobs:
        st.info("No jobs available right now.")
        return

    job_options = {
        f"{j['title']} (ID: {j['id']}) — {j['location']}": j['id']
        for j in jobs
    }
    selected_label = st.selectbox("Select a Job", list(job_options.keys()))
    selected_job_id = job_options[selected_label]

    st.markdown("---")
    candidate_id = st.number_input(
        "Your Candidate ID",
        min_value=1,
        step=1,
        help="Get this from Candidates → All, after adding your profile."
    )

    resume_file = st.file_uploader(
        "Upload Resume (PDF only)",
        type=["pdf"]
    )

    if resume_file:
        st.caption(f"📄 Selected: `{resume_file.name}` ({resume_file.size} bytes)")

    if st.button("Submit Application", use_container_width=True, type="primary"):

        if not resume_file:
            st.warning("Please upload your resume PDF.")

        elif not st.session_state.token:
            st.error(
                "❌ Your session has expired. Please logout and login again."
            )

        else:
            try:
                # FIX: Unique filename to prevent overwriting other resumes
                safe_filename = f"{int(candidate_id)}_{selected_job_id}_{resume_file.name}"

                files = {
                    "file": (
                        safe_filename,
                        resume_file.getvalue(),
                        "application/pdf"
                    )
                }

                # candidate_id and job_id go as query params — FastAPI reads them from URL
                params = {
                    "candidate_id": int(candidate_id),
                    "job_id": selected_job_id
                }

                # FIX: auth_header() called inline to ensure fresh token is sent
                headers = {"Authorization": f"Bearer {st.session_state.token}"}

                res = requests.post(
                    f"{BASE_URL}/job_apply",
                    files=files,
                    params=params,
                    headers=headers
                )

                if res.status_code == 200:
                    data = res.json()
                    st.success("✅ Application submitted successfully!")

                    matched = data.get("matched_skills", [])
                    st.markdown("### 🎯 Matched Skills")
                    if matched:
                        for skill in matched:
                            st.success(f"✅ {skill}")
                    else:
                        st.info(
                            "No skills matched from the job description. "
                            "The system checks for: python, sql, fastapi, react, machine learning. "
                            "Make sure your resume clearly lists these keywords."
                        )

                elif res.status_code == 400:
                    st.error(
                        "❌ You have already applied for this job. "
                        "Each candidate can only apply once per job."
                    )

                elif res.status_code == 401:
                    st.error(
                        "❌ Session expired or invalid token. "
                        "Please logout and login again."
                    )

                elif res.status_code == 403:
                    st.error(
                        "❌ Only candidate accounts can apply for jobs. "
                        "You may be logged in as a company account."
                    )

                elif res.status_code == 404:
                    st.error(
                        f"❌ Job ID {selected_job_id} not found. "
                        "It may have been removed."
                    )

                else:
                    st.error(f"❌ {get_error(res)}")

            except requests.exceptions.ConnectionError:
                st.error(
                    "❌ Cannot connect to FastAPI. "
                    "Make sure it is running on localhost:8000."
                )
            except Exception as e:
                st.error(f"❌ Unexpected error: {e}")

# ==========================
# PAGE — APPLICATIONS
# ==========================

def page_applications():
    st.header("📁 Applications")
    st.markdown("---")

    tab_all, tab_by_job, tab_update = st.tabs([
        "All Applications", "Filter by Job", "Update Status"
    ])

    with tab_all:
        res = api_get("/applications")
        if res and res.status_code == 200:
            apps = res.json()
            if not apps:
                st.info("No applications yet.")
            else:
                for a in apps:
                    with st.container(border=True):
                        col1, col2, col3, col4 = st.columns([1, 1, 1, 2])
                        col1.markdown(f"**App ID:** `{a['id']}`")
                        col2.markdown(f"**Candidate:** `{a['candidate_id']}`")
                        col3.markdown(f"**Job:** `{a['job_id']}`")
                        col4.markdown(f"Status: `{a['status']}`")
                        if a.get("resume_text"):
                            with st.expander(f"Resume preview — App {a['id']}"):
                                preview = a["resume_text"][:800]
                                st.text(
                                    preview + (
                                        "..." if len(a["resume_text"]) > 800 else ""
                                    )
                                )

    with tab_by_job:
        job_id_input = st.number_input("Job ID", min_value=1, step=1)
        if st.button("Fetch Applications", type="primary"):
            res = api_get(f"/applications/job/{int(job_id_input)}")
            if res and res.status_code == 200:
                apps = res.json()
                if not apps:
                    st.info(f"No applications for Job ID {job_id_input}.")
                else:
                    st.markdown(f"**{len(apps)} application(s) found:**")
                    for a in apps:
                        with st.container(border=True):
                            col1, col2, col3 = st.columns(3)
                            col1.markdown(f"**App ID:** `{a['id']}`")
                            col2.markdown(f"**Candidate ID:** `{a['candidate_id']}`")
                            col3.markdown(f"**Status:** `{a['status']}`")

    with tab_update:
        app_id = st.number_input("Application ID", min_value=1, step=1)
        new_status = st.selectbox("New Status", [
            "applied", "screening", "interview", "hired", "rejected"
        ])
        if st.button("Update Application Status", type="primary"):
            res = api_put(
                f"/application_update/{int(app_id)}",
                {"status": new_status}
            )
            if res and res.status_code == 200:
                st.success("✅ Status updated!")
            elif res:
                st.error(f"❌ {get_error(res)}")

# ==========================
# SIDEBAR NAVIGATION
# ==========================

def sidebar():
    with st.sidebar:
        st.markdown("## 💼 ATS System")
        st.markdown("---")

        if st.session_state.logged_in:
            st.success(f"👤 **{st.session_state.username}**")
            st.caption(f"Role: `{st.session_state.role}`")
            st.markdown("---")

            if st.session_state.role == "company":
                nav = {
                    "📊 Dashboard":    "dashboard",
                    "📋 Jobs":         "jobs",
                    "👤 Candidates":   "candidates",
                    "📁 Applications": "applications",
                }
            else:
                nav = {
                    "📊 Dashboard":    "dashboard",
                    "📋 Browse Jobs":  "jobs",
                    "📨 Apply":        "apply",
                    "📁 Applications": "applications",
                }

            for label, key in nav.items():
                is_active = st.session_state.current_page == key
                if st.button(
                    label,
                    key=f"nav_{key}",
                    use_container_width=True,
                    type="primary" if is_active else "secondary"
                ):
                    st.session_state.current_page = key
                    st.rerun()

            st.markdown("---")
            if st.button("🚪 Logout", use_container_width=True):
                for key in ["token", "role", "username"]:
                    st.session_state[key] = None
                st.session_state.logged_in = False
                st.session_state.current_page = "dashboard"
                st.rerun()

        else:
            st.info("Please login to continue.")

# ==========================
# MAIN
# ==========================

def main():
    sidebar()

    if not st.session_state.logged_in:
        page_auth()
        return

    page = st.session_state.current_page

    if page == "dashboard":
        page_dashboard()
    elif page == "jobs":
        page_jobs()
    elif page == "candidates":
        page_candidates()
    elif page == "apply":
        page_apply()
    elif page == "applications":
        page_applications()

if __name__ == "__main__":
    main()