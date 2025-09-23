# notion_register.py

import requests
import json
import os
import base64
import hashlib
import secrets
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

CLIENT_FILE = "client_info.json"
PKCE_FILE = "pkce.json"
TOKEN_FILE = "tokens.json"


def register_client():
    url = "https://mcp.notion.com/register"
    payload = {
        "redirect_uris": ["http://localhost:9553/oauth/callback"]
    }

    headers = {"Content-Type": "application/json"}
    response = requests.post(url, headers=headers, json=payload)

    if response.status_code == 201:
        data = response.json()
        print("✅ Registration successful.")

        client_info = {
            "client_id": data.get("client_id"),
            "client_secret": data.get("client_secret"),
            "registration_client_uri": data.get("registration_client_uri"),
            "redirect_uris": data.get("redirect_uris"),
            "grant_types": data.get("grant_types"),
            "response_types": data.get("response_types"),
            "token_endpoint_auth_method": data.get("token_endpoint_auth_method"),
            "client_id_issued_at": data.get("client_id_issued_at")
        }

        with open(CLIENT_FILE, "w") as f:
            json.dump(client_info, f, indent=4)

        print("Client info stored in client_info.json")
        return client_info
    else:
        print(f"❌ Failed to register. Status code: {response.status_code}")
        print(response.text)
        return None


def generate_code_challenge():
    code_verifier = secrets.token_urlsafe(64)
    code_challenge = base64.urlsafe_b64encode(
        hashlib.sha256(code_verifier.encode()).digest()
    ).rstrip(b'=').decode('utf-8')
    return code_verifier, code_challenge


def open_authorization_url(resource="https://mcp.notion.com"):
    if not os.path.exists(CLIENT_FILE):
        print("❌ client_info.json not found. Run registration first.")
        return

    with open(CLIENT_FILE, "r") as f:
        client_info = json.load(f)

    client_id = client_info["client_id"]
    redirect_uri = client_info["redirect_uris"][0]

    code_verifier, code_challenge = generate_code_challenge()

    # Save verifier for later token exchange
    with open(PKCE_FILE, "w") as f:
        json.dump({"code_verifier": code_verifier}, f)

    auth_url = (
        "https://mcp.notion.com/authorize?"
        f"response_type=code&"
        f"client_id={client_id}&"
        f"redirect_uri={redirect_uri}&"
        f"code_challenge={code_challenge}&"
        f"code_challenge_method=S256&"
        f"resource={resource}"
    )

    print("🔗 Open this URL in browser to authorize:")
    print(auth_url)
    webbrowser.open(auth_url)
    return redirect_uri


def exchange_code_for_token(auth_code, resource="https://mcp.notion.com"):
    if not os.path.exists(CLIENT_FILE) or not os.path.exists(PKCE_FILE):
        print("❌ Required files missing.")
        return

    with open(CLIENT_FILE, "r") as f:
        client_info = json.load(f)

    with open(PKCE_FILE, "r") as f:
        pkce_data = json.load(f)

    client_id = client_info["client_id"]
    redirect_uri = client_info["redirect_uris"][0]
    code_verifier = pkce_data["code_verifier"]
    client_secret = client_info.get("client_secret")

    url = "https://mcp.notion.com/token"
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    data = {
        "grant_type": "authorization_code",
        "code": auth_code,
        "redirect_uri": redirect_uri,
        "client_id": client_id,
        "code_verifier": code_verifier,
        "resource": resource,
        "client_secret": client_secret
    }

    response = requests.post(url, headers=headers, data=data)

    if response.status_code == 200:
        tokens = response.json()
        print("✅ Token exchange successful.")
        with open(TOKEN_FILE, "w") as f:
            json.dump(tokens, f, indent=4)
        print("Tokens stored in tokens.json")
        return tokens
    else:
        print(f"❌ Failed to exchange token. Status code: {response.status_code}")
        print(response.text)
        return None


# ------------------- Automatic Code Capture -------------------
class OAuthCallbackHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed_path = urlparse(self.path)
        query = parse_qs(parsed_path.query)
        if "code" in query:
            auth_code = query["code"][0]
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(b"<html><body><h1>Authorization successful!</h1>"
                             b"You can close this tab.</body></html>")
            print(f"\n🔑 Authorization code received: {auth_code}")
            # Exchange token automatically
            exchange_code_for_token(auth_code)
            # Stop the server
            os._exit(0)
        else:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"Missing code parameter.")


def start_local_server():
    server_address = ("", 9553)
    httpd = HTTPServer(server_address, OAuthCallbackHandler)
    print("🌐 Waiting for authorization redirect on http://localhost:9553/oauth/callback ...")
    httpd.serve_forever()


if __name__ == "__main__":
    if not os.path.exists(CLIENT_FILE):
        register_client()

    redirect_uri = open_authorization_url()
    start_local_server()
