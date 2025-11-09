"""
Amazon Nova Act MCP Server
Exposes Nova Act web search capabilities as an MCP tool
"""

import asyncio
import json
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
from nova_act import NovaAct
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Create MCP server instance
app = Server("nova-act-server")

def search_with_nova_act(user_prompt: str, starting_page: str = None) -> str:
    """
    Use Nova Act to perform web searches and interactions
    
    Args:
        user_prompt: The search query or task for Nova Act
        starting_page: URL to start from. Defaults to Google.
    
    Returns:
        The response text from Nova Act
    """
    try:
        # Default to Google search if no starting page specified
        if not starting_page:
            starting_page = "https://www.google.com"
        
        # Convert user prompt into an action for Nova Act
        action_prompt = f"{user_prompt}. Extract and return only the most concise and precise information."
        
        # Initialize NovaAct
        with NovaAct(
            starting_page=starting_page, 
            headless=True
        ) as nova:
            result = nova.act(action_prompt)
        
        # Extract response from ActResult object
        response_text = None
        if hasattr(result, 'response') and result.response:
            response_text = result.response
        elif hasattr(result, 'parsed_response') and result.parsed_response:
            response_text = result.parsed_response
        
        if not response_text:
            return "No response received from Nova Act"
        
        return response_text
        
    except Exception as e:
        return f"Error: {str(e)}"


@app.list_tools()
async def list_tools() -> list[Tool]:
    """
    List available tools that this MCP server provides
    """
    return [
        Tool(
            name="web_search",
            description="Search the web using Amazon Nova Act. Can answer questions about current events, find information on websites, and interact with web pages to extract data.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query or question to answer"
                    },
                    "starting_page": {
                        "type": "string",
                        "description": "Optional: URL to start the search from (e.g., 'https://www.espn.com'). Defaults to Google if not provided."
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="web_interact",
            description="Interact with a specific webpage using Amazon Nova Act. Can click buttons, fill forms, navigate pages, and extract specific information.",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The URL of the webpage to interact with"
                    },
                    "action": {
                        "type": "string",
                        "description": "The action to perform on the webpage (e.g., 'Click the login button', 'Extract all product prices')"
                    }
                },
                "required": ["url", "action"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """
    Handle tool calls from the MCP client
    """
    if name == "web_search":
        query = arguments.get("query")
        starting_page = arguments.get("starting_page")
        
        if not query:
            return [TextContent(type="text", text="Error: 'query' parameter is required")]
        
        # Run Nova Act search (in a thread to avoid blocking)
        result = await asyncio.to_thread(search_with_nova_act, query, starting_page)
        
        return [TextContent(type="text", text=result)]
    
    elif name == "web_interact":
        url = arguments.get("url")
        action = arguments.get("action")
        
        if not url or not action:
            return [TextContent(type="text", text="Error: 'url' and 'action' parameters are required")]
        
        # Run Nova Act interaction
        result = await asyncio.to_thread(search_with_nova_act, action, url)
        
        return [TextContent(type="text", text=result)]
    
    else:
        return [TextContent(type="text", text=f"Error: Unknown tool '{name}'")]


async def main():
    """
    Main entry point for the MCP server
    """
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())