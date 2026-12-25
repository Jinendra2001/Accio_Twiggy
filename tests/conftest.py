import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

load_dotenv()
# Keep integration tests offline even on a machine configured for live inference.
os.environ.pop("GENIE_MODEL", None)
test_url = os.getenv("TEST_DATABASE_URL", "")
if test_url:
    name = make_url(test_url).database
    if (
        not name
        or not name.endswith("_test")
        or name == make_url(os.environ["DATABASE_URL"]).database
    ):
        raise RuntimeError("Use a separate database ending in _test")
    os.environ["DATABASE_URL"] = test_url


@pytest.fixture(scope="session")
def db():
    if not test_url:
        pytest.fail("Set TEST_DATABASE_URL to a separate PostgreSQL database ending in _test")
    from backend.catalog import load
    from backend.db import engine
    from backend.seed import seed

    command.upgrade(Config("alembic.ini"), "head")
    seed(load(Path(os.environ.get("TWIGGY_ZIP", "~/Downloads/1797832421911-twiggy_genie_v1.zip"))))
    return engine
