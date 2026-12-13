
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
    / "google_drive_token.json"
)

SCOPES = [
    "https://www.googleapis.com/auth/drive.file"
]


def get_google_drive_service():
    """Authenticate and return a Google Drive API service."""

    credentials = None

    if TOKEN_FILE.exists():
        credentials = Credentials.from_authorized_user_file(
            str(TOKEN_FILE),
            SCOPES
        )

    if credentials and credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())

    if not credentials or not credentials.valid:
        flow = InstalledAppFlow.from_client_secrets_file(
            str(CREDENTIALS_FILE),
            SCOPES
        )

        credentials = flow.run_local_server(port=0)

    TOKEN_FILE.write_text(credentials.to_json(), encoding="utf-8")

    service = build("drive", "v3", credentials=credentials)

    return service


def test_google_drive_connection():
    """Check whether Google Drive authentication is working."""

    service = get_google_drive_service()

    results = service.files().list(
        pageSize=10,
        fields="files(id, name, mimeType)"
    ).execute()

    files = results.get("files", [])

    print("Google Drive connection successful.")
    print(f"Files returned: {len(files)}")

    return files



def get_or_create_folder(service, folder_name, parent_id=None):
    """Find an existing folder or create it in Google Drive."""

    query = (
        "mimeType = 'application/vnd.google-apps.folder' "
        "and trashed = false "
        f"and name = '{folder_name}'"
    )

    if parent_id:
        query += f" and '{parent_id}' in parents"

    results = service.files().list(
        q=query,
        pageSize=100,
        fields="files(id, name)"
    ).execute()

    folders = results.get("files", [])

    if folders:
        return folders[0]["id"]

    folder_metadata = {
        "name": folder_name,
        "mimeType": "application/vnd.google-apps.folder"
    }

    if parent_id:
        folder_metadata["parents"] = [parent_id]

    folder = service.files().create(
        body=folder_metadata,
        fields="id, name"
    ).execute()

    print(f"Created folder: {folder_name}")

    return folder["id"]


def create_demo_client_folders():
    """Create the RetailFlow reporting folder structure."""

    service = get_google_drive_service()

    root_id = get_or_create_folder(
        service,
        "RetailFlow Reports"
    )

    client_id = get_or_create_folder(
        service,
        "Demo Client",
        root_id
    )

    sales_id = get_or_create_folder(
        service,
        "Sales",
        client_id
    )

    inventory_id = get_or_create_folder(
        service,
        "Inventory",
        client_id
    )

    folder_ids = {
        "root": root_id,
        "client": client_id,
        "sales": sales_id,
        "inventory": inventory_id
    }

    print("\nGoogle Drive folder structure is ready.")

    return folder_ids





def save_demo_client_folder_ids(folder_ids):
    """Save Google Drive folder IDs in the Demo Client configuration."""

    import json

    config_path = (
        PROJECT_ROOT
        / "config"
        / "demo_client"
        / "delivery_settings.json"
    )

    with open(config_path, "r", encoding="utf-8") as file:
        settings = json.load(file)

    settings["google_drive"].update({
        "root_folder_id": folder_ids["root"],
        "client_folder_id": folder_ids["client"],
        "sales_folder_id": folder_ids["sales"],
        "inventory_folder_id": folder_ids["inventory"]
    })

    with open(config_path, "w", encoding="utf-8") as file:
        json.dump(settings, file, indent=4)

    print("Google Drive folder IDs saved to delivery_settings.json.")





def upload_report_to_drive(local_file_path, folder_id):
    """Upload a report or replace the existing file with the same name."""

    import mimetypes

    from googleapiclient.http import MediaFileUpload

    file_path = Path(local_file_path)

    if not file_path.is_file():
        raise FileNotFoundError(
            f"Report file not found: {file_path}"
        )

    service = get_google_drive_service()

    file_name = file_path.name

    # CONFIGURATION
    mime_type, _ = mimetypes.guess_type(str(file_path))

    if mime_type is None:
        mime_type = "application/octet-stream"

    escaped_name = file_name.replace("\\", "\\\\").replace("'", "\\'")

    query = (
        f"name = '{escaped_name}' "
        f"and '{folder_id}' in parents "
        "and trashed = false"
    )

    results = service.files().list(
        q=query,
        pageSize=100,
        fields="files(id, name, webViewLink)"
    ).execute()

    existing_files = results.get("files", [])

    media = MediaFileUpload(
        str(file_path),
        mimetype=mime_type,
        resumable=True
    )

    if existing_files:
        file_id = existing_files[0]["id"]

        uploaded_file = service.files().update(
            fileId=file_id,
            media_body=media,
            fields="id, name, webViewLink"
        ).execute()

        action = "Replaced existing file"

    else:
        file_metadata = {
            "name": file_name,
            "parents": [folder_id]
        }

        uploaded_file = service.files().create(
            body=file_metadata,
            media_body=media,
            fields="id, name, webViewLink"
        ).execute()

        action = "Uploaded new file"

    print(f"{action}: {uploaded_file['name']}")

    return {
        "file_id": uploaded_file["id"],
        "file_name": uploaded_file["name"],
        "web_view_link": uploaded_file.get("webViewLink"),
        "action": action
    }
