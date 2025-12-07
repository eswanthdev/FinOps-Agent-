import asyncio
import os
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def list_tools(command, args):
    server_params = StdioServerParameters(
        command=command,
        args=args,
        env={**os.environ, "FASTMCP_LOG_LEVEL": "ERROR"}
    )

    print(f"--- Tools for {command} {' '.join(args)} ---")
    try:
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                for tool in tools.tools:
                    print(f"Tool: {tool.name}")
                    print(f"  Description: {tool.description}")
                    print(f"  Schema: {tool.inputSchema}")
                    print()
    except Exception as e:
        print(f"Error: {e}")

async def main():
    # Billing & Cost Management
    await list_tools("python3", ["-m", "awslabs.billing_cost_management_mcp_server.server"])

    # Cost Explorer
    await list_tools("python3", ["-m", "awslabs.cost_explorer_mcp_server.server"])

if __name__ == "__main__":
    asyncio.run(main())
