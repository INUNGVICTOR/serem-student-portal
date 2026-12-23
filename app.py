
import streamlit as st
import pandas as pd
import requests
from io import BytesIO
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
)
from supabase import create_client


def make_pdf(title, rows, passport_bytes=None):
    """Create a simple A4 PDF document and return its bytes."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=18 * mm, leftMargin=18 * mm,
        topMargin=16 * mm, bottomMargin=16 * mm
    )
    styles = getSampleStyleSheet()
    heading = ParagraphStyle(
        "SEREMHeading", parent=styles["Title"],
        alignment=TA_CENTER, textColor=colors.HexColor("#17365D"),
        fontSize=17, leading=21, spaceAfter=5
    )
    subheading = ParagraphStyle(
        "SEREMSubheading", parent=styles["Normal"],
        alignment=TA_CENTER, fontSize=10, leading=14,
        textColor=colors.HexColor("#555555")
    )
    story = [
        Paragraph("SEREM COMPUTER INSTITUTE", heading),
        Paragraph(title, subheading),
        Spacer(1, 10 * mm)
    ]

    if passport_bytes:
        try:
            photo = Image(BytesIO(passport_bytes), width=32 * mm, height=38 * mm)
            photo.hAlign = "RIGHT"
            story.extend([photo, Spacer(1, 4 * mm)])
        except Exception:
            pass

    table_data = [["DETAIL", "INFORMATION"]]
    for label, value in rows:
        safe_label = str(label).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        safe_value = str(value if value not in (None, "") else "N/A")
        safe_value = safe_value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        table_data.append([Paragraph(safe_label, styles["BodyText"]),
                           Paragraph(safe_value, styles["BodyText"])])

    table = Table(table_data, colWidths=[55 * mm, 115 * mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#B7C9D6")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F6F9")]),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(table)
    story.extend([
        Spacer(1, 12 * mm),
        Paragraph("Official student document — generated from the SEREM Student Portal.",
                  styles["Italic"])
    ])
    doc.build(story)
    return buffer.getvalue()


def get_student_passport_bytes(client, student):
    """Fetch this student's own passport using their authenticated session."""
    passport_path = student.get("passport_url")
    if not passport_path:
        return None
    try:
        result = client.storage.from_("student-passports").create_signed_url(
            passport_path, 300
        )
        url = result.get("signedURL") or result.get("signedUrl")
        if url:
            response = requests.get(url, timeout=20)
            if response.ok:
                return response.content
    except Exception:
        return None
    return None


def display_value(value):
    if value is None or value == "":
        return "N/A"
    if isinstance(value, (dict, list)):
        return str(value)
    return str(value)
def call_payment_function(function_name, access_token, payload):
    """Securely communicate with the Supabase payment functions."""
    function_url = (
        SUPABASE_URL.rstrip("/")
        + "/functions/v1/"
        + function_name
    )

    response = requests.post(
        function_url,
        json=payload,
        headers={
            "apikey": SUPABASE_KEY,
            "Authorization": "Bearer " + access_token,
            "Content-Type": "application/json"
        },
        timeout=60
    )

    try:
        result = response.json()
    except ValueError:
        raise Exception("Invalid response from payment service.")

    if not response.ok or not result.get("success"):
        raise Exception(
            result.get("error", "Payment service request failed.")
        )

    return result
st.set_page_config(
    page_title="SEREM COMPUTER INSTITUTE - Student Portal",
    page_icon="🎓",
    layout="wide"
)

# SEREM STUDENT PORTAL - BACKGROUND DESIGN
st.markdown("""
<style>
.stApp {
    background:
        radial-gradient(circle at top right,
        rgba(30, 100, 190, 0.10), transparent 35%),
        linear-gradient(135deg, #ffffff 0%,
        #f1f6ff 55%, #e5efff 100%);
}

[data-testid="stHeader"] {
    background: rgba(255, 255, 255, 0.85);
}

[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg, #173f78 0%, #0b2850 100%
    );
}

[data-testid="stSidebar"] * {
    color: white;
}

h1, h2, h3 {
    color: #173f78;
}

.stButton > button {
    background: linear-gradient(90deg, #173f78, #2868b2);
    color: white;
    border: 1px solid #d6ae45;
    border-radius: 9px;
    font-weight: bold;
}

.stButton > button:hover {
    border: 1px solid #d6ae45;
    color: #ffffff;
}
</style>
""", unsafe_allow_html=True)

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

def show_public_certificate_application():
    st.subheader("Public Certificate Application")
    st.write("Apply for a SEREM Computer Institute certificate without creating a student account.")
    st.info("Certificate application fee: ₦5,000")

    courses = [
        "Computer Appreciation",
        "Microsoft Word",
        "Microsoft Excel",
        "CorelDRAW",
        "Graphic Design",
        "Desktop Publishing",
        "Computer Maintenance",
        "Internet and Online Services",
        "Web Design",
        "Artificial Intelligence",
        "App Development",
    ]

    reference = st.query_params.get("reference")

    if reference and reference.startswith("SEREM-CERT-"):
        if st.session_state.get("last_public_payment_reference") != reference:
            try:
                response = requests.post(
                    "https://shvtvelzigcirzjbnqwb.supabase.co/functions/v1/verify-public-certificate-payment",
                    headers={
                        "apikey": st.secrets["SUPABASE_KEY"],
                        "Authorization": "Bearer " + st.secrets["SUPABASE_KEY"],
                        "Content-Type": "application/json",
                    },
                    json={"reference": reference},
                    timeout=60,
                )

                result = response.json()

                if response.ok and result.get("success"):
                    st.session_state.last_public_payment_reference = reference
                    st.success("Payment verified successfully!")
                    st.info("Your application is awaiting SEREM administrator approval.")
                else:
                    st.error(result.get("error", "Payment verification was unsuccessful."))

            except Exception:
                st.error("Unable to verify payment right now. Please try again later.")

    with st.form("public_certificate_application"):
        full_name = st.text_input("Applicant's Full Name")
        email = st.text_input("Email Address")
        phone = st.text_input("Phone Number")
        course_name = st.selectbox("Course Completed", courses)

        completed = st.checkbox(
            "I confirm that I have completed this course and that my information is correct."
        )

        submitted = st.form_submit_button(
            "Apply and Proceed to Payment",
            use_container_width=True
        )

    if submitted:
        if not full_name.strip() or not email.strip() or not phone.strip():
            st.warning("Please complete your name, email address and phone number.")
            return

        if not completed:
            st.warning("Please confirm that you have completed the selected course.")
            return

        try:
            response = requests.post(
                "https://shvtvelzigcirzjbnqwb.supabase.co/functions/v1/initialize-public-certificate-payment",
                headers={
                    "apikey": st.secrets["SUPABASE_KEY"],
                    "Authorization": "Bearer " + st.secrets["SUPABASE_KEY"],
                    "Content-Type": "application/json",
                },
                json={
                    "full_name": full_name.strip(),
                    "email": email.strip(),
                    "phone": phone.strip(),
                    "course_name": course_name,
                },
                timeout=60,
            )

            result = response.json()

            if response.ok and result.get("success"):
                st.success("Your application has been created.")
                st.write("Application Reference:", result["application_reference"])
                st.link_button(
                    "Proceed to Paystack Payment (₦5,000)",
                    result["authorization_url"],
                    use_container_width=True
                )
            else:
                st.error(result.get("error", "Unable to create your application."))

        except Exception:
            st.error("Connection error. Please try again later.")

    st.divider()
def show_login():
    st.title("SEREM COMPUTER INSTITUTE")
    st.subheader("Student Portal")
    st.write("Login with your Student ID and password.")
    show_public_certificate_application()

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

    profile_tab, payments_tab, attendance_tab, documents_tab = st.tabs([
        "My Profile",
        "My Payments",
        "My Attendance",
        "Forms & PDF Printing"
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

        st.subheader("Tuition Fee Summary")

        try:
            course_result = (
                client.table("courses")
                .select("fee")
                .eq("id", student.get("course_id"))
                .single()
                .execute()
            )

            payment_result = (
                client.table("payments")
                .select("amount")
                .eq("student_id", student["id"])
                .execute()
            )

            total_fee = float(course_result.data.get("fee") or 0)

            total_paid = sum(
                float(payment.get("amount") or 0)
                for payment in (payment_result.data or [])
            )

            balance = max(0, total_fee - total_paid)

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Total Course Fee",
                f"₦{total_fee:,.2f}"
            )

            col2.metric(
                "Amount Paid",
                f"₦{total_paid:,.2f}"
            )

            col3.metric(
                "Outstanding Balance",
                f"₦{balance:,.2f}"
            )

            if balance <= 0:
                st.success("Tuition payment status: FULLY PAID")
            else:
                st.warning("Tuition payment status: PAYMENT PENDING")

        except Exception as e:
            st.error(f"Unable to load tuition summary: {e}")

        st.divider()
        st.subheader("Pay School Fees Online")

        st.write(
            "Make secure payments using your ATM card or other "
            "available Paystack payment methods."
        )

        if st.button(
            "Pay Tuition Fee with Paystack",
            type="primary",
            use_container_width=True
        ):
            try:
                payment = call_payment_function(
                    "initialize-paystack-payment",
                    st.session_state.access_token,
                    {"purpose": "tuition"}
                )

                st.session_state.paystack_reference = payment["reference"]

                st.success("Payment link generated successfully.")
                st.link_button(
                    "Proceed to Pay ₦{:,.2f}".format(
                        float(payment["amount"])
                    ),
                    payment["authorization_url"]
                )

            except Exception as e:
                st.error(str(e))

        if st.session_state.get("paystack_reference"):
            st.info(
                "After completing payment, return here and verify it."
            )

            if st.button("Verify My Paystack Payment"):
                try:
                    verification = call_payment_function(
                        "verify-paystack-payment",
                        st.session_state.access_token,
                        {
                            "reference":
                                st.session_state.paystack_reference
                        }
                    )

                    st.success(
                        verification.get(
                            "message",
                            "Payment verified successfully."
                        )
                    )

                    st.session_state.paystack_reference = None
                    st.rerun()

                except Exception as e:
                    st.error(str(e))
        st.divider()
        st.subheader("Certificate Generation")

        st.write("Certificate generation fee: ₦3,000")

        if st.button(
            "Pay ₦3,000 Certificate Fee with Paystack",
            use_container_width=True
        ):
            try:
                certificate_payment = call_payment_function(
                    "initialize-paystack-payment",
                    st.session_state.access_token,
                    {"purpose": "certificate"}
                )

                st.session_state.certificate_reference = (
                    certificate_payment["reference"]
                )

                st.success("Certificate payment link generated.")

                st.link_button(
                    "Proceed to Pay ₦3,000",
                    certificate_payment["authorization_url"]
                )

            except Exception as e:
                st.error(str(e))

        
        # Verify certificate payments using saved database references
        try:
            certificate_transactions = (
                client.table("payment_transactions")
                .select("*")
                .eq("student_id", student["id"])
                .eq("purpose", "certificate")
                .order("created_at", desc=True)
                .execute()
            )

            certificate_records = certificate_transactions.data or []

            for transaction in certificate_records:
                if transaction["payment_status"] == "success":
                    st.success("Certificate payment successfully verified.")

                elif transaction["payment_status"] == "pending":
                    st.warning("Certificate payment is awaiting verification.")

                    if st.button(
                        "Verify Certificate Payment",
                        key=f"verify_certificate_{transaction['id']}",
                        use_container_width=True
                    ):
                        try:
                            verification = call_payment_function(
                                "verify-paystack-payment",
                                st.session_state.access_token,
                                {
                                    "reference": transaction["reference"]
                                }
                            )

                            st.success(
                                verification.get(
                                    "message",
                                    "Certificate payment verified."
                                )
                            )
                            st.rerun()

                        except Exception as e:
                            st.error(str(e))

                elif transaction["payment_status"] == "failed":
                    st.error("This certificate payment was unsuccessful.")

        except Exception as e:
            st.error(f"Unable to check certificate payment: {e}")
        # Download existing certificate generated by Admin Dashboard
        st.subheader("Download Your Certificate")

        try:
            if any(
                transaction.get("payment_status") == "success"
                and transaction.get("purpose") == "certificate"
                for transaction in certificate_records
            ):
                certificate_result = (
                    client.table("certificates")
                    .select("certificate_number, issue_date, file_url")
                    .eq("student_id", student["id"])
                    .order("id", desc=True)
                    .limit(1)
                    .execute()
                )

                issued_certificates = certificate_result.data or []

                if issued_certificates:
                    issued_certificate = issued_certificates[0]

                    certificate_file = (
                        client.storage
                        .from_("student-certificates")
                        .download(issued_certificate["file_url"])
                    )

                    st.success(
                        "Your certificate is available."
                    )

                    st.download_button(
                        "DOWNLOAD MY CERTIFICATE",
                        data=certificate_file,
                        file_name=f'{issued_certificate["certificate_number"]}.pdf',
                        mime="application/pdf",
                        use_container_width=True,
                    )
                else:
                    st.info(
                        "Your payment is verified, but your certificate "
                        "has not yet been generated by the administrator."
                    )
            else:
                st.info(
                    "Complete and verify your certificate payment "
                    "to access your certificate."
                )

        except Exception as e:
            st.error(f"Unable to load your certificate: {e}")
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

                st.subheader("Download Payment Receipts")
                for index, payment in enumerate(payments):
                    receipt_rows = [
                        ("Student Name", student.get("full_name")),
                        ("Student ID", student.get("student_id")),
                    ]
                    for key, value in payment.items():
                        if key == "student_id":
                            continue
                        label = key.replace("_", " ").title()
                        if "amount" in key.lower() or "paid" in key.lower():
                            try:
                                value = f"₦{float(value):,.2f}"
                            except (TypeError, ValueError):
                                pass
                        receipt_rows.append((label, display_value(value)))

                    receipt_pdf = make_pdf(
                        "STUDENT PAYMENT RECEIPT",
                        receipt_rows
                    )
                    receipt_name = f"SEREM_Receipt_{student.get('student_id', 'Student')}_{index + 1}.pdf"
                    st.download_button(
                        "Download Receipt " + str(index + 1),
                        data=receipt_pdf,
                        file_name=receipt_name,
                        mime="application/pdf",
                        key=f"receipt_download_{index}"
                    )
            else:
                st.info("No payment records found.")

        except Exception:
            st.error("Unable to load your payment records.")

    with documents_tab:
        st.subheader("Student Forms & PDF Printing")
        st.write(
            "Download or print your official registration form and payment receipts."
        )

        course_name = "N/A"
        course_fee = "N/A"
        if student.get("course_id"):
            try:
                course_info = (
                    client.table("courses")
                    .select("*")
                    .eq("id", student.get("course_id"))
                    .execute()
                )
                if course_info.data:
                    course_record = course_info.data[0]
                    course_name = course_record.get(
                        "course_name", course_record.get("name", "N/A")
                    )
                    if course_record.get("fee") is not None:
                        course_fee = f"₦{float(course_record.get('fee')):,.2f}"
            except Exception:
                pass

        registration_rows = [
            ("Student ID", student.get("student_id")),
            ("Full Name", student.get("full_name")),
            ("Phone Number", student.get("phone")),
            ("Address", student.get("address")),
            ("Programme", course_name),
            ("Course Fee", course_fee),
            ("Registration Date", student.get("registration_date")),
            ("Start Date", student.get("start_date")),
            ("End Date", student.get("end_date")),
            ("Parent/Guardian Name", student.get("parent_guardian_name")),
            ("Relationship", student.get("relationship")),
            ("Guardian Phone", student.get("guardian_phone")),
            ("Guardian Address", student.get("guardian_address")),
            ("Student Status", student.get("status")),
        ]

        passport_bytes = get_student_passport_bytes(client, student)
        registration_pdf = make_pdf(
            "STUDENT REGISTRATION FORM",
            registration_rows,
            passport_bytes
        )
        st.download_button(
            "Download Registration Form (PDF)",
            data=registration_pdf,
            file_name=f"SEREM_Registration_{student.get('student_id', 'Student')}.pdf",
            mime="application/pdf",
            type="primary",
            key="registration_form_pdf"
        )
        st.caption(
            "After downloading, open the PDF and select Print. "
            "Payment receipts are available in the My Payments tab."
        )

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

