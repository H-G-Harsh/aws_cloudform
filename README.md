# AWS CloudFormation Subnet Transformer API

## Architecture Decisions

### 1. Template Handling
- All CloudFormation templates are parsed from YAML to Python dict using `yaml.safe_load()`
- NO raw string templates or YAML-in-JSON wrapping
- All responses return proper JSON objects via `jsonify()`

### 2. Public vs Private Subnet Logic
- Subnet classification is determined ONLY by route table analysis:
  - **PUBLIC**: Has route with `DestinationCidrBlock: 0.0.0.0/0` AND `GatewayId` pointing to InternetGateway
  - **PRIVATE**: No InternetGateway route (uses NAT Gateway or no internet route)
- Does NOT rely on subnet names, tags, or `MapPublicIpOnLaunch` property
- Transformation removes IGW routes and replaces with NAT Gateway routes

### 3. ChangeSet Creation
- Uses real boto3 CloudFormation APIs
- Polls `describe_change_set()` until status is `CREATE_COMPLETE` or `FAILED`
- NO mocking or fake responses
- Handles AWS errors (stack not found, permissions, etc.)

### 4. Modular Structure
```
.
├── app.py                              # Flask routes only
├── aws/
│   └── cloudformation.py               # boto3 CloudFormation API calls
├── services/
│   ├── template_parser.py              # YAML → dict → JSON conversion
│   └── subnet_transformer.py           # Subnet transformation logic
├── utils/
│   └── error_handler.py                # Centralized error handling
├── requirements.txt
└── README.md
```

## API Endpoints

### 1. GET /stacks/<stack_name>/template
Fetches CloudFormation template from AWS and returns as JSON.

**Response:**
```json
{
  "stack_name": "my-stack",
  "template": { ... }
}
```

### 2. PUT /templates/convert-public-to-private
Converts public subnets to private by replacing IGW routes with NAT routes.

**Request:**
```json
{
  "template": { ... },
  "nat_gateway_id": "nat-xxxxx"
}
```

**Response:**
```json
{
  "original_template": { ... },
  "transformed_template": { ... },
  "changes_made": [...]
}
```

### 3. POST /stacks/<stack_name>/changeset
Creates a CloudFormation ChangeSet and polls until complete.

**Request:**
```json
{
  "template": { ... },
  "changeset_name": "my-changeset",
  "description": "Convert public to private"
}
```

**Response:**
```json
{
  "changeset_id": "arn:aws:cloudformation:...",
  "status": "CREATE_COMPLETE",
  "changes": [...]
}
```

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

Set AWS credentials via environment variables or AWS CLI configuration:
```bash
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
export AWS_DEFAULT_REGION=us-east-1
```

## Running

```bash
python app.py
```

Server runs on `http://localhost:5000`

## Error Handling

All endpoints return consistent error responses:
```json
{
  "error": "Error message",
  "details": "Detailed information"
}
```

HTTP status codes:
- 200: Success
- 400: Bad request (invalid input)
- 404: Resource not found
- 500: Server error
