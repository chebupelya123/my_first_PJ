import pytest
from langchain.mcp import MCPAdapter


@pytest.mark.asyncio
async def test_mcp_client_gets_tools() -> None:
    adapter = MCPAdapter({
        "mcpServers": {
            "finance": {
                "command": "uv",
                "args": ["run", "python", "-m", "finance_planner.mcp.server"],
                "transport": "stdio",
            }
        }
    })
    tools = await adapter.list_tools()
    print(f"TOOLS: {[t.name for t in tools]}")
    assert len(tools) == 5
