"""Subnet transformation service - converts public subnets to private."""

import copy


def identify_internet_gateways(template_dict):
    """
    Identify all InternetGateway resources in template.
    
    Args:
        template_dict: CloudFormation template as dict
        
    Returns:
        set: Set of InternetGateway logical IDs
    """
    igws = set()
    resources = template_dict.get('Resources', {})
    
    for logical_id, resource in resources.items():
        if resource.get('Type') == 'AWS::EC2::InternetGateway':
            igws.add(logical_id)
    
    return igws


def find_igw_routes(template_dict, igw_ids):
    """
    Find all routes that point to InternetGateways with 0.0.0.0/0 destination.
    
    Args:
        template_dict: CloudFormation template as dict
        igw_ids: Set of InternetGateway logical IDs
        
    Returns:
        list: List of tuples (route_table_id, route_resource_id, gateway_ref)
    """
    igw_routes = []
    resources = template_dict.get('Resources', {})
    
    for logical_id, resource in resources.items():
        if resource.get('Type') == 'AWS::EC2::Route':
            properties = resource.get('Properties', {})
            destination = properties.get('DestinationCidrBlock', '')
            gateway_id = properties.get('GatewayId', '')
            
            # Check if this is a default route to IGW
            if destination == '0.0.0.0/0':
                # Check if GatewayId references an IGW
                if isinstance(gateway_id, dict) and 'Ref' in gateway_id:
                    ref_id = gateway_id['Ref']
                    if ref_id in igw_ids:
                        route_table_id = properties.get('RouteTableId')
                        igw_routes.append((route_table_id, logical_id, ref_id))
                elif isinstance(gateway_id, str) and gateway_id in igw_ids:
                    route_table_id = properties.get('RouteTableId')
                    igw_routes.append((route_table_id, logical_id, gateway_id))
    
    return igw_routes


def transform_template(template_dict, nat_gateway_id):
    """
    Transform public subnets to private by replacing IGW routes with NAT routes.
    
    This function:
    1. Identifies InternetGateway resources
    2. Finds routes with 0.0.0.0/0 destination pointing to IGW
    3. Replaces GatewayId with NatGatewayId
    
    Args:
        template_dict: CloudFormation template as dict
        nat_gateway_id: NAT Gateway ID or logical reference
        
    Returns:
        tuple: (transformed_template_dict, list of changes made)
    """
    # Work on a deep copy to avoid modifying original
    transformed = copy.deepcopy(template_dict)
    changes = []
    
    # Step 1: Identify IGWs
    igw_ids = identify_internet_gateways(transformed)
    
    if not igw_ids:
        return transformed, ['No InternetGateways found in template']
    
    # Step 2: Find routes pointing to IGWs
    igw_routes = find_igw_routes(transformed, igw_ids)
    
    if not igw_routes:
        return transformed, ['No routes to InternetGateway found']
    
    # Step 3: Replace IGW routes with NAT routes
    resources = transformed.get('Resources', {})
    
    for route_table_id, route_logical_id, igw_ref in igw_routes:
        if route_logical_id in resources:
            route_resource = resources[route_logical_id]
            properties = route_resource.get('Properties', {})
            
            # Remove GatewayId
            if 'GatewayId' in properties:
                old_gateway = properties.pop('GatewayId')
                
                # Add NatGatewayId
                if isinstance(nat_gateway_id, dict):
                    properties['NatGatewayId'] = nat_gateway_id
                else:
                    properties['NatGatewayId'] = nat_gateway_id
                
                changes.append({
                    'route_id': route_logical_id,
                    'action': 'Replaced GatewayId with NatGatewayId',
                    'old_gateway': str(old_gateway),
                    'new_nat_gateway': str(nat_gateway_id)
                })
    
    return transformed, changes


def validate_transformation_input(template_dict, nat_gateway_id):
    """
    Validate inputs for transformation.
    
    Args:
        template_dict: Template dictionary
        nat_gateway_id: NAT Gateway ID
        
    Raises:
        ValueError: If validation fails
    """
    if not isinstance(template_dict, dict):
        raise ValueError("Template must be a dictionary")
    
    if 'Resources' not in template_dict:
        raise ValueError("Template must contain 'Resources' section")
    
    if not nat_gateway_id:
        raise ValueError("NAT Gateway ID is required")
