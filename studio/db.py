import os
from contextlib import contextmanager
import psycopg
from psycopg.rows import dict_row

@contextmanager
def connection(user_id=None, url=None):
    with psycopg.connect(url or os.environ["DATABASE_URL"], row_factory=dict_row, connect_timeout=5) as db:
        if user_id:
            db.execute("select set_config('app.user_id', %s, true)", (str(user_id),))
        yield db
