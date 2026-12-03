from alembic import context
from service.db import database

with database().connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
