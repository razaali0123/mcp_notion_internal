from openai import OpenAI
import requests
import webbrowser
import json
import os
from urllib.parse import urlencode, parse_qs, urlparse
import hashlib
import base64
import secrets

import config as cfg

# Notion OAuth Configuration
NOTION_CLIENT_ID = cfg.NOTION_CLIENT_ID
NOTION_CLIENT_SECRET = cfg.NOTION_CLIENT_SECRET
NOTION_REDIRECT_URI = cfg.NOTION_REDIRECT_URI
NOTION_AUTH_URL = "https://mcp.notion.com/authorize"
notion_auth_url_ours = "https://api.notion.com/v1/oauth/authorize?client_id=25ad872b-594c-8067-a5d5-0037f7c57d97&response_type=code&owner=user&redirect_uri=http%3A%2F%2Flocalhost%3A8080%2Fcallback"
NOTION_TOKEN_URL = "https://mcp.notion.com/token"

# Your server URL (replace with your actual URL)
url = 'https://0909318d2b96.ngrok-free.app'
url2 = 'https://metal-parents-sneeze.loca.lt'

url3 ='https://mcp.notion.com/mcp'

PKCE_CODE_VERIFIER = None

def _generate_pkce_pair():
    """Generate PKCE code_verifier and S256 code_challenge"""
    code_verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b'=').decode('ascii')
    challenge = hashlib.sha256(code_verifier.encode('ascii')).digest()
    code_challenge = base64.urlsafe_b64encode(challenge).rstrip(b'=').decode('ascii')
    return code_verifier, code_challenge

def get_notion_auth_url(resource_uri: str, code_challenge: str):
    """Generate Notion OAuth authorization URL with resource and PKCE"""
    params = {
        'client_id': NOTION_CLIENT_ID,
        'redirect_uri': NOTION_REDIRECT_URI,
        'response_type': 'code',
        'owner': 'user',
        'resource': resource_uri,
        'code_challenge': code_challenge,
        'code_challenge_method': 'S256'
    }
    return f"{NOTION_AUTH_URL}?{urlencode(params)}"

def exchange_code_for_token(auth_code, resource_uri: str, code_verifier: str):
    """Exchange authorization code for access token"""
    from urllib.parse import unquote

    # The auth code may arrive URL-encoded from the redirect URL; decode it to avoid double-encoding
    cleaned_auth_code = unquote(auth_code)

    data = {
        'grant_type': 'authorization_code',
        'code': cleaned_auth_code,
        'redirect_uri': NOTION_REDIRECT_URI,
        'resource': resource_uri,
        'code_verifier': code_verifier
    }
    
    print(f"🔄 Sending token exchange request...")
    print(f"📤 Request data: {data}")
    
    try:
        response = requests.post(
            NOTION_TOKEN_URL,
            data=data,
            auth=(NOTION_CLIENT_ID, NOTION_CLIENT_SECRET),
            headers={'Content-Type': 'application/x-www-form-urlencoded'}
        )
        
        print(f"📥 Response status: {response.status_code}")
        print(f"📥 Response headers: {dict(response.headers)}")
        print(f"📥 Response text: {response.text}")
        
        if response.status_code == 200:
            try:
                token_data = response.json()
                print(f"✅ Token data received: {token_data}")
                return token_data
            except json.JSONDecodeError as e:
                print(f"❌ Failed to parse JSON response: {e}")
                print(f"📄 Raw response: {response.text}")
                raise Exception("Invalid JSON response from Notion API")
        else:
            print(f"❌ Token exchange failed with status {response.status_code}")
            print(f"📄 Error response: {response.text}")
            raise Exception(f"Token exchange failed: {response.status_code} - {response.text}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Network error during token exchange: {e}")
        raise Exception(f"Network error: {e}")
    except Exception as e:
        print(f"❌ Unexpected error during token exchange: {e}")
        raise Exception(f"Unexpected error: {e}")

def authenticate_notion():
    """Complete Notion OAuth flow"""
    print("🔐 Starting Notion OAuth authentication...")
    
    # Step 1: Generate PKCE and authorization URL (MCP spec requires resource param)
    global PKCE_CODE_VERIFIER
    PKCE_CODE_VERIFIER, code_challenge = _generate_pkce_pair()
    resource_uri = url3
    auth_url = get_notion_auth_url(resource_uri, code_challenge)
    print(f"📱 Opening browser for Notion authorization...")
    print(f"🔗 If browser doesn't open, visit: {auth_url}")
    
    # Open browser for user authorization
    webbrowser.open(auth_url)
    
    # Step 2: Get authorization code from user
    print("\n📝 After authorizing in Notion, you'll be redirected to a localhost URL.")
    print("📋 Copy the 'code' parameter from the URL and paste it here.")
    print("Example URL: http://localhost:8080/callback?code=abc123...")
    print("Copy the part after 'code=' and before any '&' symbol.")
    
    auth_code = input("\n🔑 Enter the authorization code: ").strip()
    
    if not auth_code:
        print("❌ No authorization code provided. Authentication cancelled.")
        return None
    
    print(f"🔑 Received authorization code: {auth_code[:10]}...")
    
    try:
        # Step 3: Exchange code for token
        print("🔄 Exchanging authorization code for access token...")
        token_data = exchange_code_for_token(auth_code, resource_uri, PKCE_CODE_VERIFIER)
        
        print(f"🔍 Token data type: {type(token_data)}")
        print(f"🔍 Token data keys: {token_data.keys() if isinstance(token_data, dict) else 'Not a dict'}")
        
        # Step 4: Store token securely
        access_token = token_data.get('access_token')
        bot_id = token_data.get('bot_id', 'unknown')
        
        print(f"🔑 Access token extracted: {'Yes' if access_token else 'No'}")
        print(f"🤖 Bot ID extracted: {bot_id}")
        
        if access_token:
            # Store token in environment variable or config file
            os.environ['NOTION_ACCESS_TOKEN'] = access_token
            print(f"✅ Authentication successful!")
            print(f"🤖 Bot ID: {bot_id}")
            print(f"🔑 Access token stored in environment variable NOTION_ACCESS_TOKEN")
            return access_token
        else:
            print("❌ No access token received from Notion")
            print(f"🔍 Full token data: {token_data}")
            return None
            
    except Exception as e:
        print(f"❌ Authentication failed: {e}")
        print(f"🔍 Exception type: {type(e)}")
        import traceback
        print(f"🔍 Full traceback: {traceback.format_exc()}")
        return None

def get_notion_access_token():
    """Get Notion access token, prompting for authentication if needed"""
    # Check if token exists in environment
    token = None
    
    if not token:
        print("🔑 No Notion access token found. Starting OAuth flow...")
        token = authenticate_notion()
    
    return token

def setup_notion_mcp_tool():
    """Setup Notion MCP tool with proper authentication"""
    access_token = get_notion_access_token()
    
    print(f"🔍 ###########################Access token: {access_token}")
    
    if not access_token:
        print("❌ Failed to get Notion access token. Notion MCP tool disabled.")
        return None
    
    return {
        "type": "mcp",
        "server_label": "notion_mcp",
        "server_url": url3,
        "authorization": f"{access_token}",
        "require_approval": "never",
    }

client = OpenAI(api_key=cfg.OPENAI_API_KEY) if getattr(cfg, 'OPENAI_API_KEY', None) else OpenAI()

# Store conversation context
messages = [
    {
        "role": "system",
        "content": (
            "You are an assistant with access to MCP tools. "
            "Always prefer using the available MCP tools when they can help answer the user's query. "
            "Do not make up answers that could be obtained via tools — instead, call the tool and return its output."
        )
    }
]

# Initialize Notion MCP tool
notion_tool = setup_notion_mcp_tool()

while True:
    try:
        user_input = input("You: ").strip()
        if user_input.lower() in ["exit", "quit", "q"]:
            print("Exiting chat...")
            break
        
        # # Handle special commands
        # if user_input.lower() == "auth":
        #     print("🔄 Re-authenticating with Notion...")
        #     notion_tool = setup_notion_mcp_tool()
        #     continue
        # elif user_input.lower() == "tools":
        #     print("🔧 Available MCP tools:")
        #     if notion_tool:
        #         print("- notion_mcp: ✅ Active")
        #     else:
        #         print("- notion_mcp: ❌ Disabled (authentication failed)")
        #     continue

        # Append user input
        messages.append({"role": "user", "content": user_input})

        # Prepare tools list
        tools = []
        if notion_tool:
            tools.append(notion_tool)

        if not tools:
            print("⚠️  No MCP tools available. Please authenticate first.")
            continue

        # Call the model
        resp = client.responses.create(
            model="gpt-5-nano",
            tools=tools,
            input=messages,
        )

        # Print assistant text
        answer = resp.output_text
        print(f"\nAssistant: {answer}\n")

        # Inspect outputs for MCP calls
        if hasattr(resp, "output") and resp.output:
            for item in resp.output:
                if item.type == "mcp_call":
                    print("=== MCP Call ===")
                    print("Tool name:", getattr(item, "name", "unknown"))
                    print("Arguments:", getattr(item, "arguments", "none"))
                    # print("Output:", getattr(item, "output", "none"))
                    print("================\n")

                    # Inject tool output into context as assistant content
                    tool_content = (
                        f"[Tool `{getattr(item, 'name', 'unknown')}` output]: "
                        f"{getattr(item, 'output', '')}"
                    )
                    messages.append({"role": "assistant", "content": tool_content})

        # Append assistant reply to context
        messages.append({"role": "assistant", "content": answer})

    except KeyboardInterrupt:
        print("\nExiting chat...")
        break
    except Exception as e:
        print(f"Error: {e}")
# resp = client.responses.create(
#     model="gpt-4.1-nano",
#     tools=[
#         {
#             "type": "mcp",
#             "server_label": "neo4j_mcp",
#             "server_url": f"{url}/mcp/",
#             "require_approval": "never",
#
#         },
#     ],
#     input="from the neo4j database, from the list of experiences, do we have anything matching drivers?",
# )

# print(resp.output_text)
