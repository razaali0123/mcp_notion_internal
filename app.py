import streamlit as st
from openai import OpenAI
import json
from pathlib import Path
import config as cfg

# Page configuration
st.set_page_config(page_title="Notion MCP Chat", page_icon="💬", layout="wide")

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "system",
            "content": (
                "You are an assistant with access to MCP tools. "
                "Always prefer using the available MCP tools when they can help answer the user's query. "
                "Do not make up answers that could be obtained via tools — instead, call the tool and return its output. "
                "Whenever a user asks to create or update something, respond firmly with: 'editing not allowed'."
            ),
        }
    ]

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "notion_tool" not in st.session_state:
    st.session_state.notion_tool = None

if "client" not in st.session_state:
    st.session_state.client = None

if "error_message" not in st.session_state:
    st.session_state.error_message = None


def load_tokens():
    """Load tokens from tokens.json file"""
    try:
        tokens_file = Path("tokens.json")
        if not tokens_file.exists():
            return (
                None,
                "❌ tokens.json file not found. Please create it with your Notion access token.",
            )

        with open(tokens_file, "r") as f:
            tokens = json.load(f)

        if not tokens.get("access_token"):
            return None, "❌ No access_token found in tokens.json"

        return tokens, None
    except json.JSONDecodeError:
        return None, "❌ Invalid JSON format in tokens.json"
    except Exception as e:
        return None, f"❌ Error loading tokens: {str(e)}"


def setup_notion_mcp_tool(tokens):
    """Setup Notion MCP tool with proper authentication"""
    try:
        access_token = tokens.get("access_token")

        if not access_token:
            return None, "❌ Failed to get Notion access token from tokens.json"

        tool = {
            "type": "mcp",
            "server_label": "notion_mcp",
            "server_url": "https://mcp.notion.com/mcp",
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
                "notion-query-data-sources",
            ],
        }

        return tool, None
    except Exception as e:
        return None, f"❌ Error setting up Notion MCP tool: {str(e)}"


def initialize_openai_client():
    """Initialize OpenAI client"""
    try:
        if hasattr(cfg, "OPENAI_API_KEY") and cfg.OPENAI_API_KEY:
            client = OpenAI(api_key=cfg.OPENAI_API_KEY)
        else:
            client = OpenAI()
        return client, None
    except Exception as e:
        return None, f"❌ Error initializing OpenAI client: {str(e)}"


def initialize_app():
    """Initialize the application components"""
    if st.session_state.client is None:
        # Initialize OpenAI client
        client, error = initialize_openai_client()
        if error:
            st.session_state.error_message = error
            return False
        st.session_state.client = client

    if st.session_state.notion_tool is None:
        # Load tokens
        tokens, error = load_tokens()
        if error:
            st.session_state.error_message = error
            return False

        # Setup Notion MCP tool
        notion_tool, error = setup_notion_mcp_tool(tokens)
        if error:
            st.session_state.error_message = error
            return False

        st.session_state.notion_tool = notion_tool

    return True


def send_message(user_input):
    """Send a message and get response"""
    try:
        # Append user input to messages
        st.session_state.messages.append({"role": "user", "content": user_input})

        # Prepare tools list
        tools = []
        if st.session_state.notion_tool:
            tools.append(st.session_state.notion_tool)

        if not tools:
            return "⚠️ No MCP tools available. Please check your authentication.", None

        # Call the model
        with st.spinner("Thinking..."):
            resp = st.session_state.client.responses.create(
                model="gpt-5-nano",
                tools=tools,
                input=st.session_state.messages,
                reasoning= {"effort":"minimal"}
            )

        # Get assistant text
        answer = resp.output_text

        # Process MCP calls
        mcp_calls = []
        if hasattr(resp, "output") and resp.output:
            for item in resp.output:
                if hasattr(item, "type") and item.type == "mcp_call":
                    mcp_info = {
                        "name": getattr(item, "name", "unknown"),
                        "arguments": getattr(item, "arguments", "none"),
                        "output": getattr(item, "output", "none"),
                    }
                    mcp_calls.append(mcp_info)

                    # Inject tool output into context
                    tool_content = (
                        f"[Tool `{mcp_info['name']}` output]: " f"{mcp_info['output']}"
                    )
                    st.session_state.messages.append(
                        {"role": "assistant", "content": tool_content}
                    )

        # Append assistant reply to context
        st.session_state.messages.append({"role": "assistant", "content": answer})

        return answer, mcp_calls

    except Exception as e:
        error_msg = f"❌ Error sending message: {str(e)}"
        return error_msg, None


def main():
    st.title("💬 Notion MCP Chat Assistant")
    st.markdown("Chat with your Notion workspace using MCP tools")

    # Initialize the app
    if not initialize_app():
        st.error(st.session_state.error_message)
        st.info("Please ensure:")
        st.markdown(
            """
        1. `tokens.json` exists with your Notion access token
        2. `config.py` has your OpenAI API key (or set OPENAI_API_KEY environment variable)
        3. All required packages are installed: `pip install streamlit openai`
        """
        )
        st.stop()

    # Sidebar for additional info
    with st.sidebar:
        st.header("📋 Chat Info")
        st.success("✅ Connected to Notion MCP")

        if st.button("🔄 Clear Chat History"):
            st.session_state.messages = [
                st.session_state.messages[0]
            ]  # Keep system message
            st.session_state.chat_history = []
            st.rerun()

        st.markdown("---")
        st.markdown("### 💡 Tips")
        st.markdown(
            """
        - Ask about your Notion pages
        - Request to search or update content
        - The assistant uses MCP tools automatically
        """
        )

        # Show message count
        user_messages = len(
            [m for m in st.session_state.messages if m["role"] == "user"]
        )
        st.metric("Messages Sent", user_messages)

    # Display chat history
    chat_container = st.container()
    with chat_container:
        for chat in st.session_state.chat_history:
            with st.chat_message("user"):
                st.write(chat["user"])

            with st.chat_message("assistant"):
                st.write(chat["assistant"])

                # Show MCP call details if available
                if chat.get("mcp_calls"):
                    with st.expander("🔧 MCP Tool Calls"):
                        for mcp in chat["mcp_calls"]:
                            st.json(
                                {"Tool": mcp["name"], "Arguments": mcp["arguments"]}
                            )

    # Chat input
    user_input = st.chat_input("Type your message here...")

    if user_input:
        # Display user message immediately
        with st.chat_message("user"):
            st.write(user_input)

        # Get response
        answer, mcp_calls = send_message(user_input)

        # Display assistant response
        with st.chat_message("assistant"):
            st.write(answer)

            # Show MCP call details if available
            if mcp_calls:
                with st.expander("🔧 MCP Tool Calls"):
                    for mcp in mcp_calls:
                        st.json({"Tool": mcp["name"], "Arguments": mcp["arguments"]})

        # Add to chat history
        st.session_state.chat_history.append(
            {"user": user_input, "assistant": answer, "mcp_calls": mcp_calls}
        )

        st.rerun()


if __name__ == "__main__":
    main()
