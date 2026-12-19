
import streamlit as st
import pandas as pd
import requests
from supabase import create_client

st.set_page_config(
    page_title="SEREM COMPUTER INSTITUTE - Student Portal",
    page_icon="🎓",
    layout="wide"
)

# Connect to Supabase
try:
    SUPABASE_URL = st.secrets["SUPABASE_URL"]
    SUPABASE_KEY = st.secrets["SUPABASE_KEY"]
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
except Exception as e:
    st.error(f"Supabase connection error: {e}")
    st.stop()

# Initialize login session
if "access_token" not in st.session_state:
    st.session_state.access_token = None

if "refresh_token" not in st.session_state:
    st.session_state.refresh_token = None

if "student_id" not in st.session_state:
    st.session_state.student_id = None


def show_activation():
    st.title("SEREM COMPUTER INSTITUTE")
    st.subheader("Activate Your Student Account")

    token = st.query_params.get("activate")

    if not token:
        st.error("Invalid or missing activation link.")
        return

    st.write("Create a password for your student account.")

    with st.form("activation_form"):
        password = st.text_input(
            "Create Password",
            type="password"
        )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password"
        )

        submitted = st.form_submit_button(
            "Activate Account",
            use_container_width=True
        )

    if submitted:
        if len(password) < 8:
            st.warning("Your password must contain at least 8 characters.")
            return

        if password != confirm_password:
            st.error("Your passwords do not match.")
            return

        try:
            response = requests.post(
                st.secrets["ACTIVATION_FUNCTION_URL"],
                json={
                    "token": token,
                    "password": password
                },
                headers={
                    "apikey": st.secrets["SUPABASE_KEY"],
                    "Authorization": (
                        "Bearer " + st.secrets["SUPABASE_KEY"]
                    ),
                    "Content-Type": "application/json"
                },
                timeout=30
            )

            if response.ok:
                st.success(
                    "Your account has been activated successfully!"
                )
                st.info(
                    "You can now log in using your Student ID "
                    "and new password."
                )
            else:
                st.error(
                    "Activation failed. Please contact SEREM CAFE "
                    "for assistance."
                )

        except Exception:
            st.error(
                "Unable to contact the activation service. "
                "Please try again later."
            )

def show_login():
    st.title("SEREM COMPUTER INSTITUTE")
    st.subheader("Student Portal")
    st.write("Login with your Student ID and password.")

    with st.form("student_login"):
        student_id = st.text_input(
            "Student ID",
            placeholder="Example: SEREM-2026-0001"
        ).strip()

        password = st.text_input(
            "Password",
            type="password"
        )

        submitted = st.form_submit_button(
            "Login",
            use_container_width=True
        )

    if submitted:
        if not student_id or not password:
            st.warning("Enter your Student ID and password.")
            return

        email = student_id.lower() + "@students.serem.local"

        try:
            result = supabase.auth.sign_in_with_password({
                "email": email,
                "password": password
            })

            session = result.session

            st.session_state.access_token = session.access_token
            st.session_state.refresh_token = session.refresh_token
            st.session_state.student_id = student_id.upper()

            st.rerun()

        except Exception:
            st.error("Login failed. Check your Student ID and password.")


def show_dashboard(client):
    st.title("SEREM COMPUTER INSTITUTE")
    st.subheader("Student Dashboard")

    try:
        user_result = client.auth.get_user()
        user = user_result.user

        student_result = (
            client.table("students")
            .select("*")
            .eq("auth_user_id", user.id)
            .execute()
        )

        if not student_result.data:
            st.error("Your student profile could not be found.")
            return

        student = student_result.data[0]

    except Exception:
        st.error("Your session has expired. Please log in again.")
        st.session_state.access_token = None
        st.session_state.refresh_token = None
        st.session_state.student_id = None
        st.rerun()
        return

    st.write(f"Welcome, **{student.get('full_name', 'Student')}**")

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Student ID", student.get("student_id", "N/A"))

    with col2:
        st.metric("Student Status", student.get("status", "N/A"))

    st.divider()

    profile_tab, payments_tab, attendance_tab = st.tabs([
        "My Profile",
        "My Payments",
        "My Attendance"
    ])

    with profile_tab:
        st.subheader("Student Information")

        # Display student's passport photograph securely
        passport_path = student.get("passport_url")

        if passport_path:
            try:
                passport_result = (
                    client.storage
                    .from_("student-passports")
                    .create_signed_url(passport_path, 3600)
                )

                passport_url = (
                    passport_result.get("signedURL")
                    or passport_result.get("signedUrl")
                )

                if passport_url:
                    st.image(
                        passport_url,
                        caption="Student Passport Photograph",
                        width=180
                    )
                else:
                    st.info("Passport photograph is unavailable.")

            except Exception:
                st.info("Unable to load passport photograph.")
        else:
            st.info("No passport photograph uploaded.")

        st.write("**Full Name:**", student.get("full_name", "N/A"))
        st.write("**Phone Number:**", student.get("phone", "N/A"))
        st.write("**Address:**", student.get("address", "N/A"))
        st.write("**Registration Date:**", student.get("registration_date", "N/A"))
        st.write("**Start Date:**", student.get("start_date", "N/A"))
        st.write("**End Date:**", student.get("end_date", "N/A"))

        st.divider()
        st.subheader("Course Information")

        course_id = student.get("course_id")

        if course_id:
            try:
                course_result = (
                    client.table("courses")
                    .select("*")
                    .eq("id", course_id)
                    .execute()
                )

                if course_result.data:
                    course = course_result.data[0]
                    st.write(
                        "**Programme:**",
                        course.get("course_name", course.get("name", "N/A"))
                    )
                    st.write(
                        "**Course Fee:**",
                        f"₦{float(course.get('fee', 0)):,.2f}"
                    )
                else:
                    st.info("Course information is not available.")
            except Exception:
                st.info("Unable to load course information.")

    with payments_tab:
        st.subheader("My Payment Records")

        try:
            payment_result = (
                client.table("payments")
                .select("*")
                .eq("student_id", student["id"])
                .execute()
            )

            payments = payment_result.data or []

            if payments:
                st.dataframe(
                    pd.DataFrame(payments),
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.info("No payment records found.")

        except Exception:
            st.error("Unable to load your payment records.")

    with attendance_tab:
        st.subheader("My Attendance Records")

        try:
            attendance_result = (
                client.table("attendance")
                .select("*")
                .eq("student_id", student["id"])
                .execute()
            )

            attendance = attendance_result.data or []

            if attendance:
                st.dataframe(
                    pd.DataFrame(attendance),
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.info("No attendance records found.")

        except Exception:
            st.error("Unable to load your attendance records.")

    st.divider()

    if st.button("Logout", type="primary"):
        try:
            client.auth.sign_out()
        except Exception:
            pass

        st.session_state.access_token = None
        st.session_state.refresh_token = None
        st.session_state.student_id = None
        st.rerun()



# Main application
if st.query_params.get("activate"):
    show_activation()

elif not st.session_state.access_token:
    show_login()

else:
    try:
        supabase.auth.set_session(
            st.session_state.access_token,
            st.session_state.refresh_token
        )

        show_dashboard(supabase)

    except Exception:
        st.session_state.access_token = None
        st.session_state.refresh_token = None
        st.session_state.student_id = None
        st.rerun()

