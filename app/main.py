import os
import psycopg
import redis
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response

DATABASE_URL = os.environ["DATABASE_URL"]
REDIS_URL = os.environ["REDIS_URL"]

app = FastAPI()
r = redis.from_url(REDIS_URL)

REQUESTS = Counter(
    "http_requests_total",
    "Total HTTP requests by route",
    ["route", "status"],
)


def db():
    return psycopg.connect(DATABASE_URL)


class OrderIn(BaseModel):
    user_id: int
    total_cents: int
    discount_code: Optional[str] = None


@app.get("/health")
def health():
    REQUESTS.labels(route="/health", status="200").inc()
    return {"status": "ok"}


@app.get("/orders")
def orders():
    REQUESTS.labels(route="/orders", status="200").inc()
    with db() as conn, conn.cursor() as cur:
        cur.execute("SELECT id, user_id, total_cents FROM orders LIMIT 25")
        rows = cur.fetchall()
    return [{"id": i, "user_id": u, "total_cents": t} for i, u, t in rows]


@app.post("/orders")
def create_order(order: OrderIn):
    # SCENARIO null-field: discount_code.upper() blows up when None.
    # The handler "applies" the discount before validating, which is the bug.
    code = order.discount_code.upper()
    discount = 10 if code.startswith("SAVE") else 0
    total = order.total_cents - discount

    try:
        with db() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO orders (user_id, total_cents) VALUES (%s, %s) RETURNING id",
                (order.user_id, total),
            )
            new_id = cur.fetchone()[0]
            conn.commit()
        REQUESTS.labels(route="/orders", status="200").inc()
        return {"id": new_id, "user_id": order.user_id, "total_cents": total}
    except Exception as e:
        REQUESTS.labels(route="/orders", status="500").inc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/checkout")
def checkout(order: OrderIn):
    # SCENARIO cache-evict: cart is fetched from Redis before charging.
    # Under memory pressure Redis evicts the cart key and we fail with 500,
    # which superficially looks like a DB or upstream flake.
    cart_key = f"cart:{order.user_id}"
    cart = r.get(cart_key)
    if cart is None:
        REQUESTS.labels(route="/checkout", status="500").inc()
        raise HTTPException(status_code=500, detail="cart not found")

    try:
        with db() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO orders (user_id, total_cents) VALUES (%s, %s) RETURNING id",
                (order.user_id, order.total_cents),
            )
            new_id = cur.fetchone()[0]
            conn.commit()
        REQUESTS.labels(route="/checkout", status="200").inc()
        return {"id": new_id, "user_id": order.user_id, "total_cents": order.total_cents}
    except Exception as e:
        REQUESTS.labels(route="/checkout", status="500").inc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
