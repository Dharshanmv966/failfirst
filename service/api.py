"""Synchronous transaction boundaries keep each run or reference atomic."""
from collections import Counter
import hashlib
import hmac
import json
import logging
import os
from threading import Lock
import time
from typing import Annotated
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy import and_, case, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from service.db import database, repos, runs, snapshots
from service.models import Commit, Identity, Part, Run
from service.storage import LocalStorage, Storage, unpack

LOG = logging.getLogger("uvicorn.error")


class BodyLimit:
    def __init__(self, app, maximum):
        self.app, self.maximum = app, maximum

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in ("POST", "PUT", "PATCH"):
            return await self.app(scope, receive, send)
        body = bytearray()
        while True:
            chunk = await receive()
            if chunk["type"] == "http.disconnect":
                return
            if len(body) + len(chunk["body"]) > self.maximum:
                return await JSONResponse({"detail": "body too large"}, 413)(scope, receive, send)
            body.extend(chunk["body"])
            if not chunk.get("more_body"):
                break
        pending = True

        async def replay():
            nonlocal pending
            if pending:
                pending = False
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        await self.app(scope, replay, send)


def create(engine=None, storage: Storage | None = None, rate=None, maximum=16 << 20, expanded=64 << 20):
    engine = database() if engine is None else engine
    storage = storage or LocalStorage(os.environ.get("SNAPSHOT_DIR", ".work/blobs"))
    rate = int(os.environ.get("RATE_PER_MINUTE", "600")) if rate is None else rate
    app = FastAPI()
    app.add_middleware(BodyLimit, maximum=maximum)
    counts = Counter()
    lock = Lock()

    @app.middleware("http")
    async def observe(request, call_next):
        start = time.monotonic()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            with lock:
                counts[status] += 1
            route = request.scope.get("route")
            LOG.info(json.dumps(dict(route=getattr(route, "path", "unmatched"), status=status,
                                     elapsed_ms=round((time.monotonic() - start) * 1000, 2))))

    def authorized(owner: Part, repo: Part, authorization: Annotated[str, Header()] = ""):
        name = f"{owner}/{repo}"
        token = authorization.removeprefix("Bearer ") if authorization.startswith("Bearer ") else ""
        digest = hashlib.sha256(token.encode()).hexdigest()
        with engine.begin() as conn:
            stored = conn.scalar(select(repos.c.token_digest).where(repos.c.name == name))
            if not hmac.compare_digest(stored or "0" * 64, digest) or not stored:
                raise HTTPException(401, "invalid token")
            window = int(time.time()) // 60
            changed = conn.execute(update(repos).where(
                repos.c.name == name, repos.c.token_digest == digest,
                or_(repos.c.window != window, repos.c.requests < rate)
            ).values(window=window, requests=case((repos.c.window != window, 1), else_=repos.c.requests + 1)))
            if not changed.rowcount:
                raise HTTPException(429, "rate limit exceeded", headers={"Retry-After": str(60 - int(time.time()) % 60)})
        return name

    prefix = "/repos/{owner}/{repo}"

    @app.get("/health")
    def health():
        with engine.connect() as conn:
            conn.execute(select(repos.c.name).limit(1))
        return {"ready": True}

    @app.get("/metrics")
    def metrics():
        with lock:
            data = "".join(f'failfirst_requests_total{{status="{k}"}} {v}\n' for k, v in sorted(counts.items()))
        return Response("# TYPE failfirst_requests_total counter\n" + data, media_type="text/plain")

    @app.post(prefix + "/runs")
    def ingest(run: Run, name: Annotated[str, Depends(authorized)],
               delivery: Annotated[Identity, Header(alias="Idempotency-Key")]):
        canonical = json.dumps(run.model_dump(), sort_keys=True, separators=(",", ":")).encode()
        digest = hashlib.sha256(canonical).hexdigest()
        receipt = uuid4().hex
        try:
            with engine.begin() as conn:
                conn.execute(runs.insert().values(id=receipt, repo=name, commit_sha=run.commit_sha,
                             ci_run_id=run.ci_run_id, delivery_key=delivery, digest=digest, outcomes=run.outcomes,
                             collected=run.report.collected, original_first=run.report.original_first,
                             prioritized_first=run.report.prioritized_first))
        except IntegrityError:
            # The unique index waits for the winner. Read it in a fresh transaction.
            with engine.connect() as conn:
                rows = conn.execute(select(runs.c.id, runs.c.digest, runs.c.delivery_key).where(
                    runs.c.repo == name, or_(runs.c.delivery_key == delivery,
                    and_(runs.c.commit_sha == run.commit_sha, runs.c.ci_run_id == run.ci_run_id)))).all()
            if len(rows) != 1 or rows[0].digest != digest or rows[0].delivery_key != delivery:
                raise HTTPException(409, "run identity already used") from None
            receipt = rows[0].id
        return {"run_id": receipt}

    def publish(name, commit, blob):
        try:
            digest = unpack(blob, commit, expanded)
        except OverflowError:
            raise HTTPException(413, "expanded snapshot too large") from None
        except ValueError:
            raise HTTPException(422, "invalid snapshot") from None
        try:
            with engine.begin() as conn:
                conn.execute(snapshots.insert().values(repo=name, commit_sha=commit, digest=digest))
                storage.put(digest, blob)
        except IntegrityError:
            with engine.connect() as conn:
                saved = conn.scalar(select(snapshots.c.digest).where(snapshots.c.repo == name, snapshots.c.commit_sha == commit))
            if saved != digest:
                raise HTTPException(409, "commit already has a snapshot") from None
        return {"digest": digest}

    @app.put(prefix + "/snapshots/{commit}")
    async def upload(commit: Commit, request: Request, name: Annotated[str, Depends(authorized)]):
        return await run_in_threadpool(publish, name, commit, await request.body())

    @app.get(prefix + "/snapshots/{commit}")
    def download(commit: Commit, name: Annotated[str, Depends(authorized)]):
        with engine.connect() as conn:
            digest = conn.scalar(select(snapshots.c.digest).where(snapshots.c.repo == name, snapshots.c.commit_sha == commit))
        if digest is None:
            raise HTTPException(404, "snapshot unavailable")
        return Response(storage.get(digest), media_type="application/gzip", headers={"X-Snapshot-SHA256": digest})

    @app.get(prefix + "/stats")
    def stats(name: Annotated[str, Depends(authorized)]):
        query = select(func.count().label("runs"), func.count(runs.c.original_first).label("failing_runs"),
                       func.avg(runs.c.original_first).label("mean_original_first"),
                       func.avg(runs.c.prioritized_first).label("mean_prioritized_first")).where(runs.c.repo == name)
        with engine.connect() as conn:
            return dict(conn.execute(query).mappings().one())

    return app
