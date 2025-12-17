"""
Test script to demonstrate API usage.
Run the Flask app first: python app.py
Then run this script: python test_api.py
"""

import requests
import json
import yaml


# Add CloudFormation YAML constructors
def cf_constructor(loader, tag_suffix, node):
    """Handle CloudFormation intrinsic functions."""
    if isinstance(node, yaml.ScalarNode):
        return {tag_suffix: loader.construct_scalar(node)}
    elif isinstance(node, yaml.SequenceNode):
        return {tag_suffix: loader.construct_sequence(node)}
    elif isinstance(node, yaml.MappingNode):
        return {tag_suffix: loader.construct_mapping(node)}
    return {tag_suffix: None}


# Register CloudFormation tags
yaml.add_multi_constructor('!', cf_constructor, Loader=yaml.SafeLoader)

BASE_URL = "http://localhost:5000"


def test_health():
    """Test health check endpoint."""
    print("\n=== Testing Health Check ===")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")


def test_convert_template():
    """Test template conversion endpoint."""
    print("\n=== Testing Template Conversion ===")
    
    # Load example template
    with open('example_template.yaml', 'r') as f:
        template_yaml = f.read()
    
    # Parse to dict
    template_dict = yaml.safe_load(template_yaml)
    
    # Prepare request
    payload = {
        "template": template_dict,
        "nat_gateway_id": {"Ref": "NatGateway"}
    }
    
    response = requests.put(
        f"{BASE_URL}/templates/convert-public-to-private",
        json=payload
    )
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"\nChanges made: {json.dumps(result['changes_made'], indent=2)}")
        
        # Check the transformation
        original_route = result['original_template']['Resources']['PublicRoute']['Properties']
        transformed_route = result['transformed_template']['Resources']['PublicRoute']['Properties']
        
        print(f"\nOriginal route gateway: {original_route.get('GatewayId')}")
        print(f"Transformed route NAT: {transformed_route.get('NatGatewayId')}")
        print(f"GatewayId removed: {'GatewayId' not in transformed_route}")
    else:
        print(f"Error: {response.json()}")


def test_get_stack_template():
    """Test fetching stack template (requires actual AWS stack)."""
    print("\n=== Testing Get Stack Template ===")
    print("Note: This requires an actual CloudFormation stack in AWS")
    
    stack_name = input("Enter stack name (or press Enter to skip): ").strip()
    
    if not stack_name:
        print("Skipped")
        return
    
    response = requests.get(f"{BASE_URL}/stacks/{stack_name}/template")
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"Stack: {result['stack_name']}")
        print(f"Template has {len(result['template'].get('Resources', {}))} resources")
    else:
        print(f"Error: {response.json()}")


def test_create_changeset():
    """Test creating changeset (requires actual AWS stack)."""
    print("\n=== Testing Create ChangeSet ===")
    print("Note: This requires an actual CloudFormation stack in AWS")
    
    stack_name = input("Enter stack name (or press Enter to skip): ").strip()
    
    if not stack_name:
        print("Skipped")
        return
    
    # Load and convert example template
    with open('example_template.yaml', 'r') as f:
        template_yaml = f.read()
    
    template_dict = yaml.safe_load(template_yaml)
    
    # Transform it first
    transform_payload = {
        "template": template_dict,
        "nat_gateway_id": {"Ref": "NatGateway"}
    }
    
    transform_response = requests.put(
        f"{BASE_URL}/templates/convert-public-to-private",
        json=transform_payload
    )
    
    if transform_response.status_code != 200:
        print(f"Transform failed: {transform_response.json()}")
        return
    
    transformed_template = transform_response.json()['transformed_template']
    
    # Create changeset
    changeset_payload = {
        "template": transformed_template,
        "changeset_name": "convert-to-private-test",
        "description": "Test conversion from public to private subnets"
    }
    
    print("Creating changeset and polling for completion...")
    response = requests.post(
        f"{BASE_URL}/stacks/{stack_name}/changeset",
        json=changeset_payload
    )
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"\nChangeSet ID: {result['changeset_id']}")
        print(f"Status: {result['status']}")
        print(f"Number of changes: {len(result.get('changes', []))}")
        
        if result.get('status_reason'):
            print(f"Status reason: {result['status_reason']}")
    else:
        print(f"Error: {response.json()}")


if __name__ == "__main__":
    print("CloudFormation Subnet Transformer API Test")
    print("=" * 50)
    
    test_health()
    test_convert_template()
    test_get_stack_template()
    test_create_changeset()
    
    print("\n" + "=" * 50)
    print("Tests completed")
