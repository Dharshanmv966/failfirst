"""Create or rotate one token. Read token from stdin, never command arguments."""
import argparse
import hashlib
import sys
from pydantic import TypeAdapter
from sqlalchemy import select
from service.db import database, repos
from service.models import Part


def provision(engine, name, token):
    owner, repo = name.split("/")
    for part in (owner, repo):
        TypeAdapter(Part).validate_python(part)
    if len(token) < 32 or not token.isascii() or not token.isalnum():
        raise ValueError("use a random hex token of at least 32 characters")
    digest = hashlib.sha256(token.encode()).hexdigest()
    with engine.begin() as conn:
        if conn.scalar(select(repos.c.name).where(repos.c.name == name)):
            conn.execute(repos.update().where(repos.c.name == name).values(token_digest=digest))
        else:
            conn.execute(repos.insert().values(name=name, token_digest=digest))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("repository")
    provision(database(), parser.parse_args().repository, sys.stdin.readline().strip())
