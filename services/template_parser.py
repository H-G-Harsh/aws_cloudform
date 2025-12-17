"""Template parsing service - handles YAML to dict conversion."""

import yaml
import json


# CloudFormation YAML tag handler
def cloudformation_constructor(loader, tag_suffix, node):
    """
    Handle CloudFormation intrinsic functions like !Ref, !GetAtt, !Sub, etc.
    Converts them to dict format: !Ref X -> {"Ref": "X"}
    """
    if isinstance(node, yaml.ScalarNode):
        value = loader.construct_scalar(node)
        return {tag_suffix: value}
    elif isinstance(node, yaml.SequenceNode):
        value = loader.construct_sequence(node)
        return {tag_suffix: value}
    elif isinstance(node, yaml.MappingNode):
        value = loader.construct_mapping(node)
        return {tag_suffix: value}
    return {tag_suffix: None}


# Register the constructor for all CloudFormation tags (!)
yaml.add_multi_constructor('!', cloudformation_constructor, Loader=yaml.SafeLoader)


def parse_template_body(template_body):
    """
    Parse CloudFormation template from YAML string to Python dict.
    
    Args:
        template_body: String containing YAML or JSON template
        
    Returns:
        dict: Parsed template as Python dictionary
        
    Raises:
        ValueError: If template cannot be parsed
    """
    if not template_body:
        raise ValueError("Template body is empty")
    
    try:
        # Try parsing as YAML first (works for both YAML and JSON)
        template_dict = yaml.safe_load(template_body)
        
        if not isinstance(template_dict, dict):
            raise ValueError("Template must be a valid object/dictionary")
        
        return template_dict
    except yaml.YAMLError as e:
        raise ValueError(f"Failed to parse template: {str(e)}")


def validate_template_structure(template_dict):
    """
    Validate that template has required CloudFormation structure.
    
    Args:
        template_dict: Parsed template dictionary
        
    Returns:
        bool: True if valid
        
    Raises:
        ValueError: If template structure is invalid
    """
    if not isinstance(template_dict, dict):
        raise ValueError("Template must be a dictionary")
    
    if 'Resources' not in template_dict:
        raise ValueError("Template must contain 'Resources' section")
    
    if not isinstance(template_dict['Resources'], dict):
        raise ValueError("'Resources' must be a dictionary")
    
    return True


def template_to_json_string(template_dict):
    """
    Convert template dict to JSON string for AWS API calls.
    
    Args:
        template_dict: Template as Python dictionary
        
    Returns:
        str: JSON string representation
    """
    return json.dumps(template_dict)
