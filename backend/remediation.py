import boto3
import logging

logger = logging.getLogger(__name__)

class RemediationService:
    def __init__(self, region: str = "us-east-1"):
        self.region = region
        self.ec2 = boto3.client('ec2', region_name=self.region)
        self.s3 = boto3.client('s3', region_name=self.region)

    def delete_ebs_volume(self, volume_id: str, region: str = None):
        """
        Deletes an EBS volume.
        Includes safety check to ensure it is in 'available' state.
        """
        try:
            target_region = region if region else self.region
            client = boto3.client('ec2', region_name=target_region)

            # 1. Verify state
            response = client.describe_volumes(VolumeIds=[volume_id])
            if not response['Volumes']:
                return {"status": "error", "message": f"Volume {volume_id} not found."}

            volume = response['Volumes'][0]
            state = volume['State']

            if state != 'available':
                return {"status": "error", "message": f"Volume {volume_id} is in state '{state}', not 'available'. Cannot delete."}

            # 2. Delete
            client.delete_volume(VolumeId=volume_id)
            return {"status": "success", "message": f"Volume {volume_id} deleted successfully."}

        except Exception as e:
            logger.error(f"Failed to delete volume {volume_id}: {e}")
            return {"status": "error", "message": str(e)}

    def apply_s3_lifecycle_policy(self, bucket_name: str):
        """
        Applies a default lifecycle policy to move objects to Standard-IA after 30 days
        and expire them after 365 days.
        """
        try:
            # 1. Check if bucket exists
            self.s3.head_bucket(Bucket=bucket_name)

            lifecycle_configuration = {
                'Rules': [
                    {
                        'ID': 'MoveToIAAndExpire',
                        'Status': 'Enabled',
                        'Filter': {'Prefix': ''}, # Apply to all objects
                        'Transitions': [
                            {
                                'Days': 30,
                                'StorageClass': 'STANDARD_IA'
                            }
                        ],
                        'Expiration': {
                            'Days': 365
                        }
                    }
                ]
            }

            self.s3.put_bucket_lifecycle_configuration(
                Bucket=bucket_name,
                LifecycleConfiguration=lifecycle_configuration
            )
            return {"status": "success", "message": f"Lifecycle policy applied to {bucket_name}."}

        except Exception as e:
            logger.error(f"Failed to apply policy to bucket {bucket_name}: {e}")
            return {"status": "error", "message": str(e)}
