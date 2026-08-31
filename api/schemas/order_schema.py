"""JSON Schemas for cart, order, and payment responses."""

CART_ITEM_SCHEMA = {
    "type": "object",
    "required": ["id", "product_id", "quantity", "unit_price", "line_total"],
    "properties": {
        "id": {"type": "string"},
        "product_id": {"type": "string"},
        "quantity": {"type": "integer", "exclusiveMinimum": 0},
        "unit_price": {"type": "number", "minimum": 0},
        "line_total": {"type": "number", "minimum": 0},
    },
    "additionalProperties": False,
}

CART_OUT_SCHEMA = {
    "type": "object",
    "required": ["items", "total"],
    "properties": {
        "items": {"type": "array", "items": CART_ITEM_SCHEMA},
        "total": {"type": "number", "minimum": 0},
    },
    "additionalProperties": False,
}

ORDER_ITEM_SCHEMA = {
    "type": "object",
    "required": ["product_id", "quantity", "unit_price"],
    "properties": {
        "product_id": {"type": "string"},
        "quantity": {"type": "integer", "exclusiveMinimum": 0},
        "unit_price": {"type": "number", "minimum": 0},
    },
}

ORDER_OUT_SCHEMA = {
    "type": "object",
    "required": ["id", "user_id", "status", "total_amount", "created_at", "items"],
    "properties": {
        "id": {"type": "string"},
        "user_id": {"type": "string"},
        "status": {
            "type": "string",
            "enum": ["pending", "paid", "failed", "cancelled", "shipped", "completed"],
        },
        "total_amount": {"type": "number", "minimum": 0},
        "created_at": {"type": "string"},
        "items": {"type": "array", "items": ORDER_ITEM_SCHEMA},
    },
    "additionalProperties": False,
}

PAYMENT_OUT_SCHEMA = {
    "type": "object",
    "required": ["id", "order_id", "amount", "status", "created_at"],
    "properties": {
        "id": {"type": "string"},
        "order_id": {"type": "string"},
        "amount": {"type": "number", "minimum": 0},
        "status": {"type": "string", "enum": ["pending", "success", "failed"]},
        "provider_reference": {"type": ["string", "null"]},
        "created_at": {"type": "string"},
    },
    "additionalProperties": False,
}
