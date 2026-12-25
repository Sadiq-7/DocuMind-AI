import getpass

import pg8000.native
from dotenv import set_key
from sqlalchemy.engine import URL

password = getpass.getpass("PostgreSQL password (hidden): ")

# 1. check that the password works
connection = pg8000.native.Connection(
    "postgres", host="localhost", port=5432,
    database="documind", password=password,
)
connection.close()

# 2. write the correct address into .env
url = URL.create(
    "postgresql+pg8000", username="postgres", password=password,
    host="localhost", port=5432, database="documind",
)
set_key(".env", "DATABASE_URL", url.render_as_string(hide_password=False))
print("Database connected and .env updated")