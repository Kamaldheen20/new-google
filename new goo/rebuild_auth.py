"""
Script to rebuild the get_credentials function in google_workspace.py
"""

# Build the function as a list of lines to avoid escaping issues
new_function_lines = [
    'def get_credentials():',
    '    """',
    '    Load or refresh Google OAuth2 credentials.',
    '    ',
    '    Returns:',
    '        Credentials object for Google API access',
    '    """',
    '    if not GOOGLE_LIBRARIES_AVAILABLE:',
    '        raise ImportError("Google libraries not available. Install requirements.txt")',
    '    ',
    '    creds = None',
    '    ',
    '    # Load existing token - be lenient about validation',
    '    if os.path.exists(TOKEN_FILE):',
    '        try:',
    '            creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)',
    '            # Check if we have a token',
    '            if creds and creds.token:',
    '                if not creds.expired:',
    '                    print("[AUTH] Using cached token (not expired)")',
    '                    return creds',
    '                elif creds.refresh_token:',
    '                    print("[AUTH] Token expired, refreshing...")',
    '                    creds.refresh(Request())',
    '                    with open(TOKEN_FILE, \'w\') as token:',
    '                        token.write(creds.to_json())',
    '                    print("[AUTH] Token refreshed and saved")',
    '                    return creds',
    '        except Exception as e:',
    '            print(f"[AUTH] Token error: {e}")',
    '            try:',
    '                os.remove(TOKEN_FILE)',
    '            except:',
    '                pass',
    '    ',
    '    # Need to authenticate - start OAuth flow',
    '    if not os.path.exists(CREDENTIALS_FILE):',
    '        raise FileNotFoundError(',
    '            f"Missing {CREDENTIALS_FILE}. Download from Google Cloud Console"',
    '        )',
    '    ',
    '    from google_auth_oauthlib.flow import Flow',
    '    from http.server import HTTPServer, BaseHTTPRequestHandler',
    '    import webbrowser',
    '    ',
    '    class RedirectHandler(BaseHTTPRequestHandler):',
    '        def do_GET(self):',
    '            self.send_response(200)',
    '            self.send_header(\'Content-type\', \'text/html\')',
    '            self.end_headers()',
    '            self.wfile.write(b\'<html><body><h1>Authorization successful!</h1><p>You can close this window.</p></body></html>\')',
    '            self.server.auth_url = \'http://localhost:8080\' + self.path',
    '    ',
    '    flow = Flow.from_client_secrets_file(CREDENTIALS_FILE, scopes=SCOPES)',
    '    flow.redirect_uri = \'http://localhost:8080/callback\'',
    '    ',
    '    authorization_url, state = flow.authorization_url(',
    '        access_type=\'offline\',',
    '        include_granted_scopes=\'true\'',
    '    )',
    '    ',
    '    print("\\nPlease visit this URL to authorize:\\n" + authorization_url + "\\n")',
    '    ',
    '    server = HTTPServer((\'localhost\', 8080), RedirectHandler)',
    '    webbrowser.open(authorization_url)',
    '    server.handle_request()',
    '    ',
    '    authorization_response = f"http://localhost:8080{server.auth_url}" if hasattr(server, \'auth_url\') else None',
    '    ',
    '    if authorization_response and \'code=\' in authorization_response:',
    '        from urllib.parse import urlparse, parse_qs',
    '        import requests',
    '        ',
    '        parsed = urlparse(authorization_response)',
    '        params = parse_qs(parsed.query)',
    '        auth_code = params.get(\'code\', [None])[0]',
    '        ',
    '        if auth_code:',
    '            import json',
    '            with open(CREDENTIALS_FILE, \'r\') as f:',
    '                client_config = json.load(f)',
    '            ',
    '            if \'installed\' in client_config:',
    '                client_id = client_config[\'installed\'][\'client_id\']',
    '                client_secret = client_config[\'installed\'][\'client_secret\']',
    '            elif \'web\' in client_config:',
    '                client_id = client_config[\'web\'][\'client_id\']',
    '                client_secret = client_config[\'web\'][\'client_secret\']',
    '            else:',
    '                raise Exception("Invalid credentials format")',
    '            ',
    '            token_url = \'https://oauth2.googleapis.com/token\'',
    '            data = {',
    '                \'code\': auth_code,',
    '                \'client_id\': client_id,',
    '                \'client_secret\': client_secret,',
    '                \'redirect_uri\': \'http://localhost:8080/callback\',',
    '                \'grant_type\': \'authorization_code\'',
    '            }',
    '            ',
    '            response = requests.post(token_url, data=data)',
    '            token_data = response.json()',
    '            ',
    '            creds = Credentials(',
    '                token=token_data.get(\'access_token\'),',
    '                refresh_token=token_data.get(\'refresh_token\'),',
    '                token_uri=token_url,',
    '                client_id=client_id,',
    '                client_secret=client_secret,',
    '                scopes=SCOPES',
    '            )',
    '    ',
    '    if creds:',
    '        with open(TOKEN_FILE, \'w\') as token:',
    '            token.write(creds.to_json())',
    '        print("[AUTH] Token saved")',
    '    ',
    '    return creds',
    ''
]

new_function = '\n'.join(new_function_lines)

# Read the original file
with open('google_workspace.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Find and replace the function
import re

# Pattern to match the entire get_credentials function
pattern = r'def get_credentials\(\):.*?(?=\n\ndef |\n\n# ===|\Z)'

# Replace with new function
new_content = re.sub(pattern, new_function + '\n', content, flags=re.DOTALL)

# Write back
with open('google_workspace.py', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("Function replaced!")
