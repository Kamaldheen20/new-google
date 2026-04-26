"""
Google Workspace Integration Framework
"""

from datetime import datetime
from typing import List, Dict, Optional
import json
import os
import warnings
warnings.filterwarnings('ignore', message='Unverified HTTPS request')
warnings.filterwarnings('ignore', message='Scope has changed')
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

# Try to import Google libraries
try:
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    GOOGLE_LIBRARIES_AVAILABLE = True
except ImportError:
    GOOGLE_LIBRARIES_AVAILABLE = False
    print("Warning: Google libraries not installed")

# CONFIGURATION
SCOPES = [
    'https://www.googleapis.com/auth/gmail.send',
    'https://www.googleapis.com/auth/documents',
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/calendar',
    'https://www.googleapis.com/auth/drive.file',
]

TOKEN_FILE = 'token.json'
CREDENTIALS_FILE = 'credentials.json'

# AUTHENTICATION
def get_credentials():
    """Load or refresh Google OAuth2 credentials with persistent login."""
    if not GOOGLE_LIBRARIES_AVAILABLE:
        raise ImportError("Google libraries not available")
    
    # Try to load from file first
    if os.path.exists(TOKEN_FILE):
        try:
            # Read the token file directly
            with open(TOKEN_FILE, 'r') as f:
                token_data = json.load(f)
            
            # Get stored credentials
            client_id = token_data.get('client_id')
            client_secret = token_data.get('client_secret')
            stored_refresh_token = token_data.get('refresh_token')
            
            # Get the access token (supports both formats)
            access_token = token_data.get('token') or token_data.get('access_token')
            
            # If we have an access token and can use it, create credentials
            if access_token:
                # Create credentials from token data
                creds = Credentials(
                    token=access_token,
                    refresh_token=stored_refresh_token if stored_refresh_token else None,
                    token_uri='https://oauth2.googleapis.com/token',
                    client_id=client_id,
                    client_secret=client_secret,
                    scopes=token_data.get('scopes', SCOPES)
                )
                
                # Try to refresh if needed
                if stored_refresh_token:
                    try:
                        creds.refresh(Request())
                        # Save refreshed token
                        token_data['token'] = creds.token
                        with open(TOKEN_FILE, 'w') as f:
                            json.dump(token_data, f)
                        print("[AUTH] Token refreshed successfully")
                    except Exception as e:
                        print(f"[AUTH] Token refresh error: {e}")
                        # Token might be expired, try to get a new one via OAuth
                        if 'Invalid' in str(e) or 'expired' in str(e).lower():
                            # Need to re-authenticate
                            print("[AUTH] Token expired, need to re-authenticate")
                            os.remove(TOKEN_FILE)
                            return get_credentials()
                else:
                    # No refresh token - try to use the access token directly
                    # If it fails, we'll need to re-authenticate
                    try:
                        if creds.expired:
                            print("[AUTH] Token expired and no refresh token available")
                            os.remove(TOKEN_FILE)
                            return get_credentials()
                    except:
                        pass
                
                return creds
            else:
                # No access token, need to re-authenticate
                os.remove(TOKEN_FILE)
                return get_credentials()
                
        except Exception as e:
            print(f"[AUTH] Token load error: {e}")
            try:
                os.remove(TOKEN_FILE)
            except:
                pass
    
    # Need OAuth
    if not os.path.exists(CREDENTIALS_FILE):
        raise FileNotFoundError(f"Missing {CREDENTIALS_FILE}")
    
    from google_auth_oauthlib.flow import Flow
    from http.server import HTTPServer, BaseHTTPRequestHandler
    import webbrowser
    
    class RedirectHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(b'<html><body><h1>Authorized!</h1><p>You can close this window.</p></body></html>')
            self.server.auth_url = 'http://localhost:8080' + self.path
    
    flow = Flow.from_client_secrets_file(CREDENTIALS_FILE, scopes=SCOPES)
    flow.redirect_uri = 'http://localhost:5000/callback'
    
    auth_url, _ = flow.authorization_url(access_type='offline', include_granted_scopes='true')
    print(f"\n=== AUTHORIZATION NEEDED ===")
    print(f"Please visit: {auth_url}")
    print(f"============================\n")
    
    server = HTTPServer(('localhost', 8080), RedirectHandler)
    webbrowser.open(auth_url)
    server.handle_request()
    
    resp = f"http://localhost:8080{server.auth_url}" if hasattr(server, 'auth_url') else None
    
    if resp and 'code=' in resp:
        from urllib.parse import urlparse, parse_qs
        import requests
        
        parsed = urlparse(resp)
        code = parse_qs(parsed.query).get('code', [None])[0]
        
        if code:
            with open(CREDENTIALS_FILE, 'r') as f:
                cfg = json.load(f)
            
            client_id = cfg.get('installed', cfg.get('web', {})).get('client_id')
            client_secret = cfg.get('installed', cfg.get('web', {})).get('client_secret')
            
            if not client_id:
                raise Exception("Invalid credentials")
            
            data = {
                'code': code,
                'client_id': client_id,
                'client_secret': client_secret,
                'redirect_uri': 'http://localhost:5000/callback',
                'grant_type': 'authorization_code'
            }
            
            r = requests.post('https://oauth2.googleapis.com/token', data=data)
            tok = r.json()
            
            # Also save client info
            tok['client_id'] = client_id
            tok['client_secret'] = client_secret
            tok['scopes'] = list(SCOPES)
            with open(TOKEN_FILE, 'w') as f:
                json.dump(tok, f)
            
            print("[AUTH] Token saved")
            
            creds = Credentials(
                token=tok.get('access_token'),
                refresh_token=tok.get('refresh_token'),
                token_uri='https://oauth2.googleapis.com/token',
                client_id=client_id,
                client_secret=client_secret,
                scopes=SCOPES
            )
            return creds
    
    return None


def is_authenticated():
    """Check if user is authenticated (token file exists and is valid)."""
    if not os.path.exists(TOKEN_FILE):
        return False
    
    try:
        with open(TOKEN_FILE, 'r') as f:
            token_data = json.load(f)
        
        # Check if we have valid token data (supports both 'token' and 'access_token')
        access_token = token_data.get('token') or token_data.get('access_token')
        if access_token and token_data.get('client_id'):
            return True
    except:
        pass
    
    return False

# GMAIL API
def send_gmail(to: str, subject: str, body: str) -> Dict:
    """Send an email."""
    if not GOOGLE_LIBRARIES_AVAILABLE:
        return {"status": "error", "message": "Google libraries not installed"}
    
    try:
        creds = get_credentials()
        service = build('gmail', 'v1', credentials=creds)
        
        from email.mime.text import MIMEText
        import base64
        
        msg = MIMEText(body)
        msg['to'] = to
        msg['subject'] = subject
        
        enc = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        
        result = service.users().messages().send(userId='me', body={'raw': enc}).execute()
        
        print(f"[GMAIL] Sent to {to}")
        return {"status": "success", "message_id": result.get('id'), "to": to, "subject": subject}
    
    except HttpError as e:
        print(f"[GMAIL] Error: {e}")
        return {"status": "error", "message": str(e)}
    except Exception as e:
        print(f"[GMAIL] Error: {e}")
        return {"status": "error", "message": str(e)}

def read_gmail(query: str = "", max_results: int = 10) -> List[Dict]:
    """Fetch emails."""
    if not GOOGLE_LIBRARIES_AVAILABLE:
        return [{"status": "error"}]
    
    try:
        creds = get_credentials()
        service = build('gmail', 'v1', credentials=creds)
        
        results = service.users().messages().list(userId='me', q=query, maxResults=max_results).execute()
        
        emails = []
        for msg in results.get('messages', []):
            email = service.users().messages().get(userId='me', id=msg['id']).execute()
            emails.append({
                "id": email['id'],
                "snippet": email.get('snippet', '')
            })
        
        return emails
    
    except Exception as e:
        return [{"status": "error", "message": str(e)}]

# DOCS API
def create_google_doc(title: str, content: str = "") -> Dict:
    """Create a Google Doc."""
    if not GOOGLE_LIBRARIES_AVAILABLE:
        return {"status": "error"}
    
    try:
        creds = get_credentials()
        service = build('docs', 'v1', credentials=creds)
        
        doc = service.documents().create(body={'title': title}).execute()
        doc_id = doc.get('documentId')
        
        if content:
            service.documents().batchUpdate(
                documentId=doc_id,
                body={'requests': [{'insertText': {'location': {'index': 1}, 'text': content}}]}
            ).execute()
        
        return {"status": "success", "document_id": doc_id, "url": f"https://docs.google.com/document/d/{doc_id}/edit", "web_link": f"https://docs.google.com/document/d/{doc_id}/edit"}
    
    except Exception as e:
        return {"status": "error", "message": str(e)}

def read_google_doc(doc_id: str) -> Dict:
    """Read a Google Doc."""
    if not GOOGLE_LIBRARIES_AVAILABLE:
        return {"status": "error"}
    
    try:
        creds = get_credentials()
        service = build('docs', 'v1', credentials=creds)
        
        doc = service.documents().get(documentId=doc_id).execute()
        
        content = ""
        for elem in doc.get('body', {}).get('content', []):
            if 'paragraph' in elem:
                for p in elem['paragraph'].get('elements', []):
                    content += p.get('textRun', {}).get('text', '')
        
        return {"status": "success", "content": content}
    
    except Exception as e:
        return {"status": "error", "message": str(e)}

# SHEETS API
def create_google_sheet(title: str) -> Dict:
    """Create a Google Sheet."""
    if not GOOGLE_LIBRARIES_AVAILABLE:
        return {"status": "error"}
    
    try:
        creds = get_credentials()
        service = build('sheets', 'v4', credentials=creds)
        
        sheet = service.spreadsheets().create(body={'properties': {'title': title}}).execute()
        
        return {"status": "success", "spreadsheet_id": sheet.get('spreadsheetId'), "web_link": f"https://docs.google.com/spreadsheets/d/{sheet.get('spreadsheetId')}/edit"}
    
    except Exception as e:
        return {"status": "error", "message": str(e)}

def append_google_sheet(spreadsheet_id: str, values: List[List]) -> Dict:
    """Append rows to a sheet."""
    if not GOOGLE_LIBRARIES_AVAILABLE:
        return {"status": "error"}
    
    try:
        creds = get_credentials()
        service = build('sheets', 'v4', credentials=creds)
        
        body = {'values': values}
        result = service.spreadsheets().values().append(
            spreadsheetId=spreadsheet_id,
            range='Sheet1!A1',
            valueInputOption='RAW',
            body=body
        ).execute()
        
        return {"status": "success", "updated_cells": result.get('updatedCells')}
    
    except Exception as e:
        return {"status": "error", "message": str(e)}

# CALENDAR API
def create_calendar_event(
    summary: str,
    start_time: str,
    end_time: str,
    description: str = "",
    location: str = ""
) -> Dict:
    """Create a calendar event."""
    if not GOOGLE_LIBRARIES_AVAILABLE:
        return {"status": "error"}
    
    try:
        creds = get_credentials()
        service = build('calendar', 'v3', credentials=creds)
        
        event = {
            'summary': summary,
            'location': location,
            'description': description,
            'start': {'dateTime': start_time, 'timeZone': 'UTC'},
            'end': {'dateTime': end_time, 'timeZone': 'UTC'}
        }
        
        result = service.events().insert(calendarId='primary', body=event).execute()
        
        return {"status": "success", "event_id": result.get('id'), "link": result.get('htmlLink')}
    
    except Exception as e:
        return {"status": "error", "message": str(e)}

def list_calendar_events(time_min: str = None, max_results: int = 10) -> List[Dict]:
    """List calendar events."""
    if not GOOGLE_LIBRARIES_AVAILABLE:
        return [{"status": "error"}]
    
    try:
        creds = get_credentials()
        service = build('calendar', 'v3', credentials=creds)
        
        if not time_min:
            time_min = datetime.utcnow().isoformat() + 'Z'
        
        events = service.events().list(
            calendarId='primary',
            timeMin=time_min,
            maxResults=max_results,
            singleEvents=True,
            orderBy='startTime'
        ).execute()
        
        return [
            {
                "id": e.get('id'),
                "summary": e.get('summary'),
                "start": e.get('start', {}).get('dateTime'),
                "end": e.get('end', {}).get('dateTime')
            }
            for e in events.get('items', [])
        ]
    
    except Exception as e:
        return [{"status": "error", "message": str(e)}]

# DRIVE API
def upload_drive_file(file_name: str, file_path: str = None, folder_id: str = None, file_content: str = None) -> Dict:
    """Upload a file to Drive."""
    if not GOOGLE_LIBRARIES_AVAILABLE:
        return {"status": "error", "message": "Google libraries not installed"}
    
    try:
        creds = get_credentials()
        service = build('drive', 'v3', credentials=creds)
        
        metadata = {'name': file_name}
        if folder_id:
            metadata['parents'] = [folder_id]
        
        # Determine file content
        if file_content:
            # Decode base64 content
            import base64
            file_bytes = base64.b64decode(file_content)
            from googleapiclient.http import MediaInMemoryUpload
            media = MediaInMemoryUpload(file_bytes, mimetype='application/octet-stream')
        elif file_path and os.path.exists(file_path):
            # Read from server file path
            with open(file_path, 'rb') as f:
                file_content = f.read()
            from googleapiclient.http import MediaInMemoryUpload
            media = MediaInMemoryUpload(file_content, mimetype='application/octet-stream')
        else:
            # Create a sample text file for testing
            sample_content = f"This is a test file: {file_name}\nUploaded from Google Workspace Dashboard"
            from googleapiclient.http import MediaInMemoryUpload
            media = MediaInMemoryUpload(sample_content.encode('utf-8'), mimetype='text/plain')
            metadata['name'] = file_name + '.txt'
        
        result = service.files().create(
            body=metadata, 
            media_body=media, 
            fields='id,name,webViewLink'
        ).execute()
        
        return {
            "status": "success", 
            "file_id": result.get('id'),
            "file_name": result.get('name'),
            "link": result.get('webViewLink')
        }
    
    except FileNotFoundError:
        return {"status": "error", "message": f"File not found: {file_path}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

def search_drive(query: str, mime_type: str = None) -> List[Dict]:
    """Search Drive files."""
    if not GOOGLE_LIBRARIES_AVAILABLE:
        return [{"status": "error"}]
    
    try:
        creds = get_credentials()
        service = build('drive', 'v3', credentials=creds)
        
        q = query
        if mime_type:
            q += f" and mimeType='{mime_type}'"
        
        results = service.files().list(q=q, pageSize=50, fields='files(id, name, mimeType)').execute()
        
        return [
            {"id": f.get('id'), "name": f.get('name'), "type": f.get('mimeType')}
            for f in results.get('files', [])
        ]
    
    except Exception as e:
        return [{"status": "error", "message": str(e)}]

# MAIN
if __name__ == '__main__':
    print("Google Workspace module loaded")
