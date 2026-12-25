import os

from dotenv import load_dotenv
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB

load_dotenv()


def url(value: str) -> str:
    return value.replace("postgres://", "postgresql+psycopg://", 1).replace(
        "postgresql://", "postgresql+psycopg://", 1
    )


engine = create_engine(
    url(os.environ["DATABASE_URL"]),
    pool_pre_ping=True,
    pool_size=4,
    max_overflow=6,
    connect_args={"prepare_threshold": None},
)
metadata = MetaData()


def col(name, kind, *args, **kw):
    return Column(name, kind, *args, nullable=False, **kw)


restaurants = Table(
    "restaurants",
    metadata,
    col("id", String, primary_key=True),
    col("name", String),
    col("city", String, index=True),
    col("cuisine", String),
    col("description", String),
    col("lat", Float),
    col("lng", Float),
    col("rating", Float),
    col("open_hours", String),
    col("is_open", Boolean),
    col("price_band", Integer),
)
dishes = Table(
    "dishes",
    metadata,
    col("id", String, primary_key=True),
    col("restaurant_id", String, ForeignKey("restaurants.id"), index=True),
    col("name", String),
    col("veg_type", String),
    col("jain_friendly", Boolean),
    col("spice_level", Integer),
    col("allergens", ARRAY(String)),
    col("price", Integer),
    col("prep_minutes", Integer),
    col("rating", Float),
    CheckConstraint(
        "price>0 AND prep_minutes>0 AND spice_level BETWEEN 0 AND 5", name="valid_dish"
    ),
)

users = Table(
    "users",
    metadata,
    col("id", String, primary_key=True),
    Column("username", String, unique=True),
    Column("password_hash", String),
    col("profile", JSONB),
    col("version", Integer, server_default="0"),
)

carts = Table(
    "carts",
    metadata,
    col("user_id", String, ForeignKey("users.id"), primary_key=True),
    col("items", JSONB),
)

previews = Table(
    "previews",
    metadata,
    col("id", String, primary_key=True),
    col("user_id", String, ForeignKey("users.id"), index=True),
    col("snapshot", JSONB),
    col("version", Integer),
    col("expires", DateTime(timezone=True)),
    col("second", Boolean),
)
orders = Table(
    "orders",
    metadata,
    col("id", String, primary_key=True),
    col("user_id", String, ForeignKey("users.id")),
    col("snapshot", JSONB),
    col("version", Integer),
    col("placed_at", DateTime(timezone=True)),
    Column("cancelled_at", DateTime(timezone=True)),
    UniqueConstraint("user_id", "version", name="one_order_per_cart_version"),
)

conversations = Table(
    "conversations",
    metadata,
    col("user_id", String, ForeignKey("users.id"), primary_key=True),
    col("state", JSONB),
)
