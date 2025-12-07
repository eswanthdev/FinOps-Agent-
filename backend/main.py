from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Any
import json
import logging

from backend.mcp_client import MCPClient
from backend.remediation import RemediationService

app = FastAPI()

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mcp_client = MCPClient()
remediation_service = RemediationService()

class RemediationRequest(BaseModel):
    resource_id: str
    resource_type: str # 'ebs' or 's3'
    region: Optional[str] = "us-east-1"

class Recommendation(BaseModel):
    id: str
    type: str # 'ebs' or 's3'
    description: str
    savings: str
    region: str
    raw_data: Optional[Any] = None

@app.get("/api/recommendations", response_model=List[Recommendation])
async def get_recommendations():
    """
    Fetches recommendations from AWS MCP.
    """
    try:
        # Get raw recommendations from MCP
        # Currently optimized for EBS. S3 logic to be expanded.
        ebs_recs = await mcp_client.get_cost_optimization_recommendations()

        formatted_recs = []

        # Format EBS recommendations
        # Assuming MCP returns a list of items similar to Cost Optimization Hub schema
        for item in ebs_recs:
            # Example structure: {'resourceId': 'vol-xxx', 'estimatedMonthlySavings': 10.5, ...}
            # Adapting based on actual return (which we haven't seen live, so robust parsing needed)

            # Note: real MCP response parsing depends on exact 'awslabs' output.
            # We will try to map common fields.

            res_id = item.get("resourceId") or item.get("resourceArn", "unknown")
            savings = item.get("estimatedMonthlySavings", 0)
            region = item.get("region", "us-east-1")

            # Simple heuristic to identify type if not explicit
            res_type = "ebs" # since we filtered by EbsVolume

            formatted_recs.append(Recommendation(
                id=res_id,
                type=res_type,
                description=f"Unattached EBS Volume found. Estimated savings: ${savings}/month",
                savings=f"${savings}",
                region=region,
                raw_data=item
            ))

        # Mock S3 recommendation for demo (since MCP S3 query might be complex/unsupported in 'cost-optimization' tool without correct filter)
        # In a real scenario, we would add another MCP call here.
        formatted_recs.append(Recommendation(
            id="bucket-unused-example",
            type="s3",
            description="Bucket 'example-bucket' has no lifecycle policy.",
            savings="Variable",
            region="us-east-1",
            raw_data={"bucketName": "example-bucket", "issue": "No Lifecycle"}
        ))

        return formatted_recs

    except Exception as e:
        logger.error(f"Error getting recommendations: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/remediate")
async def remediate_resource(request: RemediationRequest):
    """
    Executes remediation action.
    """
    if request.resource_type == "ebs":
        result = remediation_service.delete_ebs_volume(request.resource_id, request.region)
    elif request.resource_type == "s3":
        result = remediation_service.apply_s3_lifecycle_policy(request.resource_id)
    else:
        raise HTTPException(status_code=400, detail="Unsupported resource type")

    if result["status"] == "error":
        raise HTTPException(status_code=500, detail=result["message"])

    return result

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
