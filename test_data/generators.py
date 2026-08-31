"""
Reusable random test-data generation.

Never hardcode sensitive credentials in tests -- generate them here instead,
so every test run uses fresh, unique data and nothing sensitive is committed
to source control.
"""
import random
import string
from dataclasses import dataclass
from typing import Optional

from faker import Faker

fake = Faker()


@dataclass
class RandomUser:
    email: str
    password: str
    full_name: str


@dataclass
class RandomProduct:
    name: str
    description: str
    price: float
    inventory_count: int


def random_password(length: int = 12) -> str:
    """Generates a password guaranteed to contain a digit (app requires it)."""
    chars = string.ascii_letters + string.digits
    pwd = "".join(random.choices(chars, k=length - 1))
    return pwd + random.choice(string.digits)


def random_user(prefix: str = "user") -> RandomUser:
    unique = fake.uuid4()[:10]
    return RandomUser(
        email=f"{prefix}_{unique}@example.com",
        password=random_password(),
        full_name=fake.name(),
    )


def random_product(min_price: float = 5.0, max_price: float = 500.0) -> RandomProduct:
    return RandomProduct(
        name=f"{fake.word().capitalize()} {fake.word().capitalize()}",
        description=fake.sentence(nb_words=10),
        price=round(random.uniform(min_price, max_price), 2),
        inventory_count=random.randint(10, 100),
    )


# ---------- Boundary / invalid payload helpers ----------

def boundary_prices() -> list[float]:
    return [0.01, 0.0, -1.0, 999999.99]


def boundary_quantities() -> list[int]:
    return [1, 0, -1, 1000, 1001]


def invalid_emails() -> list[str]:
    return ["not-an-email", "missing-domain@", "@missing-local.com", "spaces in@email.com", ""]


def weak_passwords() -> list[str]:
    return ["short1", "nodigitshere", "1234567", ""]


def invalid_product_payloads() -> list[dict]:
    return [
        {"name": "", "price": 10.0, "inventory_count": 5},          # empty name
        {"name": "Valid Name", "price": -5.0, "inventory_count": 5},  # negative price
        {"name": "Valid Name", "price": 10.0, "inventory_count": -1},  # negative inventory
        {"name": "Valid Name"},                                      # missing required fields
    ]


def random_card_number(succeeds: bool = True) -> str:
    """Mock payment gateway: even last digit succeeds, odd fails."""
    prefix = "".join(random.choices(string.digits, k=15))
    last_digit = random.choice("02468") if succeeds else random.choice("13579")
    return prefix + last_digit
