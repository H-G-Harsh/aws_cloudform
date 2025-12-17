"""AWS CloudFormation API interactions using boto3."""

import boto3
import time
from botocore.exceptions import ClientError


def get_cloudformation_client(region_name=None):
    """
    Get boto3 CloudFormation client.
    
    Args:
        region_name: AWS region (optional, uses default if not provided)
        
    Returns:
        boto3 CloudFormation client
    """
    if region_name:
        return boto3.client('cloudformation', region_name=region_name)
    return boto3.client('cloudformation')


def get_stack_template(stack_name, region_name=None):
    """
    Fetch CloudFormation template for a stack.
    
    Args:
        stack_name: Name of the CloudFormation stack
        region_name: AWS region (optional)
        
    Returns:
        str: Template body as string (YAML or JSON)
        
    Raises:
        ClientError: If stack not found or AWS error occurs
    """
    client = get_cloudformation_client(region_name)
    
    try:
        response = client.get_template(
            StackName=stack_name,
            TemplateStage='Original'
        )
        return response['TemplateBody']
    except ClientError as e:
        if e.response['Error']['Code'] == 'ValidationError':
            # Stack doesn't exist
            raise ClientError(
                {'Error': {'Code': 'StackNotFoundException', 'Message': f'Stack {stack_name} not found'}},
                'get_template'
            )
        raise


def create_change_set(stack_name, template_body, changeset_name, description=None, region_name=None):
    """
    Create a CloudFormation ChangeSet.
    
    Args:
        stack_name: Name of the CloudFormation stack
        template_body: Template as JSON string
        changeset_name: Name for the changeset
        description: Optional description
        region_name: AWS region (optional)
        
    Returns:
        str: ChangeSet ID (ARN)
        
    Raises:
        ClientError: If AWS error occurs
    """
    client = get_cloudformation_client(region_name)
    
    params = {
        'StackName': stack_name,
        'TemplateBody': template_body,
        'ChangeSetName': changeset_name,
        'ChangeSetType': 'UPDATE'
    }
    
    if description:
        params['Description'] = description
    
    response = client.create_change_set(**params)
    return response['Id']


def poll_change_set(changeset_id, stack_name, region_name=None, max_wait_seconds=300, poll_interval=2):
    """
    Poll ChangeSet status until CREATE_COMPLETE or FAILED.
    
    Args:
        changeset_id: ChangeSet ID (ARN)
        stack_name: Stack name
        region_name: AWS region (optional)
        max_wait_seconds: Maximum time to wait (default 300s)
        poll_interval: Seconds between polls (default 2s)
        
    Returns:
        dict: ChangeSet details including status and changes
        
    Raises:
        TimeoutError: If polling exceeds max_wait_seconds
        ClientError: If AWS error occurs
    """
    client = get_cloudformation_client(region_name)
    
    start_time = time.time()
    
    while True:
        elapsed = time.time() - start_time
        if elapsed > max_wait_seconds:
            raise TimeoutError(f'ChangeSet polling exceeded {max_wait_seconds} seconds')
        
        response = client.describe_change_set(
            ChangeSetName=changeset_id,
            StackName=stack_name
        )
        
        status = response['Status']
        
        # Terminal states
        if status in ['CREATE_COMPLETE', 'FAILED']:
            return {
                'changeset_id': response['ChangeSetId'],
                'changeset_name': response['ChangeSetName'],
                'stack_name': response['StackName'],
                'status': status,
                'status_reason': response.get('StatusReason', ''),
                'changes': response.get('Changes', []),
                'creation_time': response.get('CreationTime', '').isoformat() if response.get('CreationTime') else None
            }
        
        # Still in progress
        time.sleep(poll_interval)


def describe_change_set(changeset_id, stack_name, region_name=None):
    """
    Get ChangeSet details without polling.
    
    Args:
        changeset_id: ChangeSet ID (ARN) or name
        stack_name: Stack name
        region_name: AWS region (optional)
        
    Returns:
        dict: ChangeSet details
        
    Raises:
        ClientError: If AWS error occurs
    """
    client = get_cloudformation_client(region_name)
    
    response = client.describe_change_set(
        ChangeSetName=changeset_id,
        StackName=stack_name
    )
    
    return {
        'changeset_id': response['ChangeSetId'],
        'changeset_name': response['ChangeSetName'],
        'stack_name': response['StackName'],
        'status': response['Status'],
        'status_reason': response.get('StatusReason', ''),
        'changes': response.get('Changes', []),
        'creation_time': response.get('CreationTime', '').isoformat() if response.get('CreationTime') else None
    }
