# Google Workspace Integration Framework

A Python framework for integrating with Google Workspace APIs (Gmail, Docs, Sheets, Calendar, Drive).

## Features

- **Gmail API**: Send emails, read/search inbox
- **Google Docs API**: Create and read documents
- **Google Sheets API**: Create spreadsheets, append data
- **Google Calendar API**: Create events, list upcoming events
- **Google Drive API**: Upload files, search Drive

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Get Google API credentials:
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project
   - Enable these APIs:
     - Gmail API
     - Google Docs API
     - Google Sheets API
     - Google Calendar API
     - Google Drive API
   - Go to "Credentials" → "Create Credentials" → "OAuth Client ID"
   - Download the JSON file
   - Save it as `credentials.json` in this directory

3. Run the script to authenticate:
```bash
python google_workspace.py
```

## Usage

```python
from google_workspace import (
    send_gmail,
    read_gmail,
    create_google_doc,
    read_google_doc,
    create_google_sheet,
    append_google_sheet,
    create_calendar_event,
    list_calendar_events,
    upload_drive_file,
    search_drive
)

# Send an email
result = send_gmail(
    to="recipient@example.com",
    subject="Hello",
    body="This is a test email"
)

# Create a document
doc = create_google_doc(
    title="My Document",
    content="Hello, World!"
)

# Create a spreadsheet
sheet = create_google_sheet(title="Expenses")

# Add data to spreadsheet
append_google_sheet(
    spreadsheet_id=sheet["spreadsheet_id"],
    values=[["Date", "Amount", "Description"], ["2026-02-28", "500", "Lunch"]]
)

# Create a calendar event
event = create_calendar_event(
    title="Team Meeting",
    start_time="2026-03-01T10:00:00",
    end_time="2026-03-01T11:00:00",
    description="Weekly sync",
    location="Conference Room A"
)

# Upload a file to Drive
file = upload_drive_file(
    file_name="report.pdf",
    file_path="./report.pdf"
)

# Search Drive
results = search_drive(query="name contains 'report'")
```

## Important Notes

- First run will open a browser for OAuth authentication
- Credentials are saved to `token.json` for future use
- Token expires; re-authentication may be needed periodically
- Delete `token.json` to force re-authentication

## Security

- Never commit `credentials.json` or `token.json` to version control
- Add these to your `.gitignore`:
```
credentials.json
token.json
```
