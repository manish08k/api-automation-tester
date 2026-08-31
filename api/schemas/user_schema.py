"""JSON Schemas used for contract/schema testing of user & auth responses."""

USER_OUT_SCHEMA = {
    "type": "object",
    "required": ["id", "email", "full_name", "role", "is_active", "created_at"],
    "properties": {
        "id": {"type": "string"},
        "email": {"type": "string", "format": "email"},
        "full_name": {"type": "string", "minLength": 1},
        "role": {"type": "string", "enum": ["customer", "admin"]},
        "is_active": {"type": "boolean"},
        "created_at": {"type": "string"},
    },
    "additionalProperties": False,
}

TOKEN_SCHEMA = {
    "type": "object",
    "required": ["access_token", "token_type", "expires_in"],
    "properties": {
        "access_token": {"type": "string", "minLength": 10},
        "token_type": {"type": "string", "enum": ["bearer"]},
        "expires_in": {"type": "integer", "minimum": 1},
    },
    "additionalProperties": False,
}

ERROR_SCHEMA = {
    "type": "object",
    "required": ["detail"],
    "properties": {
        "detail": {}
    },
}
