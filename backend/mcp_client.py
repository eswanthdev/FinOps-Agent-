import asyncio
import os
import json
import sys
from typing import Dict, Any, List, Optional
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

class MCPClient:
    def __init__(self):
        # We will use the billing cost management server
        self.command = "python3"
        self.args = ["-m", "awslabs.billing_cost_management_mcp_server.server"]
        self.env = {**os.environ, "FASTMCP_LOG_LEVEL": "ERROR"}

    async def get_cost_optimization_recommendations(self) -> List[Dict[str, Any]]:
        """
        Queries the Cost Optimization Hub for recommendations specifically targeting
        EBS Volumes (Unattached/Delete) and S3 Buckets.
        """
        server_params = StdioServerParameters(
            command=self.command,
            args=self.args,
            env=self.env
        )

        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                # We want to use the 'cost-optimization' tool.
                # According to the inspection, the tool is named 'cost-optimization'.
                # It supports 'list_recommendations' operation.

                # Fetch EBS Recommendations (Unused/Delete)
                # ActionType: 'Delete' for unattached volumes usually.
                # ResourceType: 'EbsVolume'

                ebs_filter = {
                    "resourceTypes": ["EbsVolume"],
                    "actionTypes": ["Delete"], # Focus on unattached/unused
                    "regions": ["us-east-1"] # Defaulting to us-east-1 for now as per tool limit mentioned in docs, or user region
                }

                # Note: The tool documentation says "Service only available in us-east-1 region" for Cost Optimization Hub API endpoint?
                # or maybe it aggregates globally but the endpoint is us-east-1.
                # We will try to fetch for EbsVolume.

                ebs_args = {
                    "operation": "list_recommendations",
                    "filters": json.dumps(ebs_filter),
                    "max_results": 20
                }

                recommendations = []

                try:
                    result = await session.call_tool("cost-optimization", ebs_args)
                    # Result content is usually a list of TextContent
                    if result.content and len(result.content) > 0:
                        text = result.content[0].text
                        try:
                            data = json.loads(text)
                            # The structure depends on the tool implementation.
                            # Assuming it returns the raw API response or a simplified list.
                            # We'll normalize it later.
                            if isinstance(data, list):
                                recommendations.extend(data)
                            elif isinstance(data, dict) and "items" in data:
                                recommendations.extend(data["items"])
                            else:
                                # Fallback if direct dict
                                recommendations.append(data)
                        except json.JSONDecodeError:
                            print(f"Failed to parse EBS JSON: {text}")
                except Exception as e:
                    print(f"Error fetching EBS recommendations: {e}")

                # Fetch S3 Recommendations
                # ResourceType: 'S3Bucket' is not explicitly in the list of 'resourceTypes' in the doc I saw earlier?
                # Doc said: ['Ec2Instance', 'LambdaFunction', 'EbsVolume', 'EcsService', 'Ec2AutoScalingGroup', ... 'RdsDbInstanceStorage', 'RdsDbInstance', 'DynamoDbReservedCapacity', 'MemoryDbReservedInstances']
                # S3 might not be in Cost Optimization Hub yet or I missed it.
                # However, 'storage-lens' is available.

                # Let's try to see if 'S3Bucket' works or if we need to use 'storage-lens'.
                # If Cost Optimization Hub doesn't support S3, we might need to rely on 'storage-lens' or 'compute-optimizer' (but compute optimizer is for compute).

                # Let's try generic S3 check via storage-lens for "Buckets with incomplete multipart uploads" as an example of optimization.
                # Or just check if Cost Optimization Hub accepts S3Bucket (it might be newer than the doc string).

                # If not, we will use 'storage-lens' to find optimization opportunities.

                # Let's try querying storage-lens for top buckets by size to "visualize" generic optimization potential.
                # But the user asked for "optimization recommendations".

                # Let's stick to EBS first, and add S3 if possible.
                # I will try to call list_recommendation_summaries to see what resource types are available.

                return recommendations

    async def get_raw_tool_output(self, tool_name: str, args: Dict[str, Any]) -> Any:
        server_params = StdioServerParameters(
            command=self.command,
            args=self.args,
            env=self.env
        )
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(tool_name, args)
                if result.content:
                    return result.content[0].text
                return None

if __name__ == "__main__":
    client = MCPClient()
    # Test run
    # asyncio.run(client.get_cost_optimization_recommendations())
