from openai import OpenAI
import json


import config as cfg


with open("tokens.json", "r") as f:
    tokens = json.load(f)


url3 = "https://mcp.notion.com/mcp"


def setup_notion_mcp_tool():
    """Setup Notion MCP tool with proper authentication"""
    access_token = tokens.get("access_token")

    print(f"🔍 ########################### Access token: {access_token}")

    if not access_token:
        print("❌ Failed to get Notion access token. Notion MCP tool disabled.")
        return None

    return {
        "type": "mcp",
        "server_label": "notion_mcp",
        "server_url": url3,
        "authorization": f"{access_token}",
        "require_approval": "never",
        "allowed_tools": [
            "notion-search",
            "notion-fetch",
            "notion-get-comments",
            "notion-get-teams",
            "notion-get-users",
            "notion-get-user",
            "notion-get-self",
            "notion-query-database-view",
            "notion-query-data-sources",
        ],
    }


client = (
    OpenAI(api_key=cfg.OPENAI_API_KEY)
    if getattr(cfg, "OPENAI_API_KEY", None)
    else OpenAI()
)

# Store conversation context
messages = [
    {
        "role": "system",
        "content": (
            "You are an assistant with access to MCP tools. "
            "Always prefer using the available MCP tools when they can help answer the user's query. "
            "Do not make up answers that could be obtained via tools — instead, call the tool and return its output."
        ),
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
