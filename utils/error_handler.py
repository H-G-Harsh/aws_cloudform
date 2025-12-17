"""Centralized error handling for the application."""

from flask import jsonify
from botocore.exceptions import ClientError, BotoCoreError


def handle_aws_error(error):
    """Handle AWS-specific errors."""
    if isinstance(error, ClientError):
        error_code = error.response['Error']['Code']
        error_message = error.response['Error']['Message']
        
        if error_code == 'ValidationError':
            return jsonify({
                'error': 'Validation Error',
                'details': error_message
            }), 400
        elif error_code == 'StackNotFoundException':
            return jsonify({
                'error': 'Stack Not Found',
                'details': error_message
            }), 404
        elif error_code == 'AccessDenied':
            return jsonify({
                'error': 'Access Denied',
                'details': error_message
            }), 403
        else:
            return jsonify({
                'error': f'AWS Error: {error_code}',
                'details': error_message
            }), 500
    elif isinstance(error, BotoCoreError):
        return jsonify({
            'error': 'AWS Connection Error',
            'details': str(error)
        }), 500
    else:
        return jsonify({
            'error': 'Internal Server Error',
            'details': str(error)
        }), 500


def handle_validation_error(message, details=None):
    """Handle validation errors."""
    response = {'error': message}
    if details:
        response['details'] = details
    return jsonify(response), 400


def handle_not_found(message):
    """Handle not found errors."""
    return jsonify({'error': message}), 404
