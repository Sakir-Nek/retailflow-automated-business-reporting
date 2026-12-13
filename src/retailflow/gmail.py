
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build


# REUSABLE CORE
# CONFIGURATION

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CREDENTIALS_FILE = (
    PROJECT_ROOT
    / "config"
    / "secrets"
    / "google_oauth_credentials.json"
)

TOKEN_FILE = (
    PROJECT_ROOT
    / "config"
    / "secrets"
    / "google_gmail_token.json"
)

GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.send"
]


def get_gmail_service():
    """Authenticate and return a Gmail API service."""

    credentials = None

    if TOKEN_FILE.exists():
        credentials = Credentials.from_authorized_user_file(
            str(TOKEN_FILE),
            GMAIL_SCOPES
        )

    if credentials and credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())

    if not credentials or not credentials.valid:
        flow = InstalledAppFlow.from_client_secrets_file(
            str(CREDENTIALS_FILE),
            GMAIL_SCOPES
        )

        credentials = flow.run_local_server(port=0)

    TOKEN_FILE.write_text(
        credentials.to_json(),
        encoding="utf-8"
    )

    service = build(
        "gmail",
        "v1",
        credentials=credentials
    )

    print("Gmail authentication successful.")

    return service







def send_email_with_attachments(
    recipients,
    subject,
    body,
    attachment_paths,
    approved=False
):
    """Send an approved email with file attachments through Gmail."""

    import base64
    import mimetypes

    from email.message import EmailMessage

    if not approved:
        raise PermissionError(
            "Email sending requires explicit approval."
        )

    if not recipients:
        raise ValueError("At least one email recipient is required.")

    attachment_paths = [Path(path) for path in attachment_paths]

    for file_path in attachment_paths:
        if not file_path.is_file():
            raise FileNotFoundError(
                f"Email attachment not found: {file_path}"
            )

    message = EmailMessage()

    message["To"] = ", ".join(recipients)
    message["Subject"] = subject
    message.set_content(body)

    for file_path in attachment_paths:

        mime_type, _ = mimetypes.guess_type(str(file_path))

        if mime_type:
            main_type, sub_type = mime_type.split("/", 1)
        else:
            main_type, sub_type = "application", "octet-stream"

        with open(file_path, "rb") as file:
            file_data = file.read()

        message.add_attachment(
            file_data,
            maintype=main_type,
            subtype=sub_type,
            filename=file_path.name
        )

    encoded_message = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode("utf-8")

    service = get_gmail_service()

    result = service.users().messages().send(
        userId="me",
        body={"raw": encoded_message}
    ).execute()

    print("Email sent successfully.")
    print(f"Gmail Message ID: {result['id']}")

    return {
        "message_id": result["id"],
        "thread_id": result.get("threadId"),
        "recipients": recipients,
        "subject": subject
    }





def send_category_report_email(
    category,
    recipients,
    report_directory,
    approved=False
):
    """Send the Excel and PDF reports for one reporting category."""
    from pathlib import Path

    if category not in ("Sales", "Inventory"):
        raise ValueError("Category must be 'Sales' or 'Inventory'.")

    if not approved:
        raise PermissionError(
            "Email delivery requires explicit approval."
        )

    report_directory = Path(report_directory)

    report_name = f"Weekly_{category}_Performance"

    attachment_paths = [
        report_directory / "excel" / f"{report_name}.xlsx",
        report_directory / "pdf" / f"{report_name}.pdf"
    ]

    subject = f"RetailFlow | Weekly {category} Performance Report"

    body = (
        f"Hello,\n\n"
        f"Please find attached the weekly {category.lower()} "
        f"performance reports in Excel and PDF formats.\n\n"
        f"Regards,\n"
        f"RetailFlow Reporting"
    )

    return send_email_with_attachments(
        recipients=recipients,
        subject=subject,
        body=body,
        attachment_paths=attachment_paths,
        approved=approved
    )
