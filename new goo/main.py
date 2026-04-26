"""
Google Workspace - Test Script
Run this to test your Google Workspace integration
"""
import sys
import io

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from google_workspace import (
    send_gmail,
    read_gmail,
    create_google_doc,
    read_google_doc,
    create_google_sheet,
    append_google_sheet,
    create_calendar_event,
    list_calendar_events,
    upload_drive_file
)

def main():
    print("=" * 50)
    print("Google Workspace Integration Test")
    print("=" * 50)
    
    # Test 1: List upcoming calendar events
    print("\n[Test 1] Listing upcoming calendar events...")
    events = list_calendar_events(max_results=5)
    print(f"Found {len(events)} events")
    for event in events:
        try:
            print(f"  - {event.get('summary', 'No title')}")
        except:
            print(f"  - [Event]")
    
    # Test 2: Create a Google Doc
    print("\n[Test 2] Creating a test Google Doc...")
    doc_result = create_google_doc(
        title="Test Document from Google Workspace API",
        content="Hello! This document was created using the Google Docs API."
    )
    print(f"Status: {doc_result.get('status')}")
    if doc_result.get('status') == 'success':
        print(f"Document Link: {doc_result.get('web_link')}")
    
    # Test 3: Create a Google Sheet
    print("\n[Test 3] Creating a test Google Sheet...")
    sheet_result = create_google_sheet(title="Test Sheet from Google Workspace API")
    print(f"Status: {sheet_result.get('status')}")
    if sheet_result.get('status') == 'success':
        print(f"Sheet Link: {sheet_result.get('web_link')}")
    
    print("\n" + "=" * 50)
    print("Tests completed!")
    print("=" * 50)

if __name__ == "__main__":
    main()
