"""Flask REST API for CloudFormation subnet transformation."""

from flask import Flask, request, jsonify
from botocore.exceptions import ClientError, BotoCoreError

from aws.cloudformation import (
    get_stack_template,
    create_change_set,
    poll_change_set
)
from services.template_parser import (
    parse_template_body,
    validate_template_structure,
    template_to_json_string
)
from services.subnet_transformer import (
    transform_template,
    validate_transformation_input
)
from utils.error_handler import (
    handle_aws_error,
    handle_validation_error,
    handle_not_found
)

app = Flask(__name__)


@app.route('/stacks/<stack_name>/template', methods=['GET'])
def get_template(stack_name):
    """
    Fetch CloudFormation template from AWS and return as JSON.
    
    GET /stacks/<stack_name>/template
    
    Query params:
        - region: AWS region (optional)
    """
    try:
        region = request.args.get('region')
        
        # Fetch template from AWS
        template_body = get_stack_template(stack_name, region)
        
        # Parse YAML to dict
        template_dict = parse_template_body(template_body)
        
        # Validate structure
        validate_template_structure(template_dict)
        
        # Return as JSON
        return jsonify({
            'stack_name': stack_name,
            'template': template_dict
        }), 200
        
    except (ClientError, BotoCoreError) as e:
        return handle_aws_error(e)
    except ValueError as e:
        return handle_validation_error('Template Validation Error', str(e))
    except Exception as e:
        return handle_aws_error(e)


@app.route('/templates/convert-public-to-private', methods=['PUT'])
def convert_public_to_private():
    """
    Convert public subnets to private by replacing IGW routes with NAT routes.
    
    PUT /templates/convert-public-to-private
    
    Request body:
    {
        "template": { ... },
        "nat_gateway_id": "nat-xxxxx" or {"Ref": "NatGateway"}
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return handle_validation_error('Request body is required')
        
        template_dict = data.get('template')
        nat_gateway_id = data.get('nat_gateway_id')
        
        if not template_dict:
            return handle_validation_error('template field is required')
        
        if not nat_gateway_id:
            return handle_validation_error('nat_gateway_id field is required')
        
        # Validate inputs
        validate_transformation_input(template_dict, nat_gateway_id)
        
        # Transform template
        transformed_template, changes = transform_template(template_dict, nat_gateway_id)
        
        # Return both original and transformed
        return jsonify({
            'original_template': template_dict,
            'transformed_template': transformed_template,
            'changes_made': changes
        }), 200
        
    except ValueError as e:
        return handle_validation_error('Validation Error', str(e))
    except Exception as e:
        return handle_aws_error(e)


@app.route('/stacks/<stack_name>/changeset', methods=['POST'])
def create_stack_changeset(stack_name):
    """
    Create a CloudFormation ChangeSet and poll until complete.
    
    POST /stacks/<stack_name>/changeset
    
    Request body:
    {
        "template": { ... },
        "changeset_name": "my-changeset",
        "description": "Optional description"
    }
    
    Query params:
        - region: AWS region (optional)
    """
    try:
        data = request.get_json()
        
        if not data:
            return handle_validation_error('Request body is required')
        
        template_dict = data.get('template')
        changeset_name = data.get('changeset_name')
        description = data.get('description')
        region = request.args.get('region')
        
        if not template_dict:
            return handle_validation_error('template field is required')
        
        if not changeset_name:
            return handle_validation_error('changeset_name field is required')
        
        # Validate template structure
        validate_template_structure(template_dict)
        
        # Convert dict to JSON string for AWS API
        template_json = template_to_json_string(template_dict)
        
        # Create ChangeSet
        changeset_id = create_change_set(
            stack_name=stack_name,
            template_body=template_json,
            changeset_name=changeset_name,
            description=description,
            region_name=region
        )
        
        # Poll until CREATE_COMPLETE or FAILED
        changeset_details = poll_change_set(
            changeset_id=changeset_id,
            stack_name=stack_name,
            region_name=region
        )
        
        return jsonify(changeset_details), 200
        
    except TimeoutError as e:
        return handle_validation_error('ChangeSet Timeout', str(e))
    except (ClientError, BotoCoreError) as e:
        return handle_aws_error(e)
    except ValueError as e:
        return handle_validation_error('Validation Error', str(e))
    except Exception as e:
        return handle_aws_error(e)


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({'status': 'healthy'}), 200


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
