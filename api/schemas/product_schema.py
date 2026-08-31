"""JSON Schemas for product responses."""

PRODUCT_OUT_SCHEMA = {
    "type": "object",
    "required": [
        "id", "name", "price", "inventory_count", "is_active", "created_at",
    ],
    "properties": {
        "id": {"type": "string"},
        "name": {"type": "string", "minLength": 1},
        "description": {"type": ["string", "null"]},
        "price": {"type": "number", "exclusiveMinimum": 0},
        "inventory_count": {"type": "integer", "minimum": 0},
        "category_id": {"type": ["string", "null"]},
        "is_active": {"type": "boolean"},
        "created_at": {"type": "string"},
    },
    "additionalProperties": False,
}

PRODUCT_LIST_SCHEMA = {
    "type": "object",
    "required": ["total", "page", "page_size", "items"],
    "properties": {
        "total": {"type": "integer", "minimum": 0},
        "page": {"type": "integer", "minimum": 1},
        "page_size": {"type": "integer", "minimum": 1},
        "items": {"type": "array", "items": PRODUCT_OUT_SCHEMA},
    },
    "additionalProperties": False,
}
