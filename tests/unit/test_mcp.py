import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


@pytest.mark.asyncio
async def test_mcp_sum_by_category() -> None:
    params = StdioServerParameters(
        command="uv",
        args=["run", "python", "-m", "finance_planner.mcp.server"],
    )
    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        result = await session.call_tool("sum_by_category", {
            "start": "2025-01-01",
            "end": "2025-01-31",
        })
        assert "items" in result
