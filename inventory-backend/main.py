from fastapi import Depends
from security import verify_token, require_write, require_read
from kafka_producer import publish_event
from datetime import datetime, timezone
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from database import get_connection

app = FastAPI(
    title="Inventory Service",
    description="Backend de gestion du stock",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {"message": "Inventory Service is running!"}


@app.get("/api/inventory/{product_id}", dependencies=[Depends(require_read)])
def get_stock(product_id: int):
    connection = get_connection()

    try:
        stock = connection.execute(
            "SELECT quantity FROM stock WHERE product_id = %s",
            (product_id,)
        ).fetchone()

        if stock is None:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        return {"stock": stock["quantity"]}

    finally:
        connection.close()


class InventoryItem(BaseModel):
    productId: int
    quantity: int


class CheckRequest(BaseModel):
    items: list[InventoryItem]


@app.post("/api/inventory/check", dependencies=[Depends(require_read)])
def check_availability(request: CheckRequest):
    connection = get_connection()

    try:
        for item in request.items:

            if item.quantity <= 0:
                return {"available": False}

            stock = connection.execute(
                "SELECT quantity FROM stock WHERE product_id = %s",
                (item.productId,)
            ).fetchone()

            if stock is None or stock["quantity"] < item.quantity:
                return {"available": False}

        return {"available": True}

    finally:
        connection.close()


@app.post("/api/inventory/reserve", dependencies=[Depends(require_write)])
def reserve_stock(request: CheckRequest):
    connection = get_connection()

    try:
        # Regrouper les quantités par produit
        quantities = {}

        for item in request.items:
            if item.quantity <= 0:
                raise HTTPException(
                    status_code=400,
                    detail="Quantity must be positive."
                )

            quantities[item.productId] = (
                quantities.get(item.productId, 0) + item.quantity
            )

        # Vérifier tout le stock avant de modifier
        for product_id, quantity in quantities.items():

            stock = connection.execute(
                "SELECT quantity FROM stock WHERE product_id = %s",
                (product_id,)
            ).fetchone()

            if stock is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"Unknown product: {product_id}"
                )

            if stock["quantity"] < quantity:
                raise HTTPException(
                    status_code=400,
                    detail="Insufficient stock."
                )

        # Déduire les quantités dans une transaction
        with connection.transaction():
            for product_id, quantity in quantities.items():
                connection.execute(
                    """
                    UPDATE stock
                    SET quantity = quantity - %s, updated_at = %s
                    WHERE product_id = %s
                    """,
                    (
                        quantity,
                        datetime.now(timezone.utc).isoformat(),
                        product_id
                    )
                )

                # Envoyer les événements Kafka après la transaction
        for product_id, quantity in quantities.items():
            publish_event(
                "StockReserved",
                product_id,
                quantity
            )

        return {"success": True}

    finally:
        connection.close()


@app.post("/api/inventory/release", dependencies=[Depends(require_write)])
def release_stock(request: CheckRequest):
    connection = get_connection()

    try:
        quantities = {}

        for item in request.items:
            if item.quantity <= 0:
                raise HTTPException(
                    status_code=400,
                    detail="Quantity must be positive."
                )

            quantities[item.productId] = (
                quantities.get(item.productId, 0) + item.quantity
            )

        # Vérifier que tous les produits existent
        for product_id in quantities:
            stock = connection.execute(
                "SELECT quantity FROM stock WHERE product_id = %s",
                (product_id,)
            ).fetchone()

            if stock is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"Unknown product: {product_id}"
                )

        # Restituer les quantités
        with connection.transaction():
            for product_id, quantity in quantities.items():
                connection.execute(
                    """
                    UPDATE stock
                    SET quantity = quantity + %s, updated_at = %s
                    WHERE product_id = %s
                    """,
                    (
                        quantity,
                        datetime.now(timezone.utc).isoformat(),
                        product_id
                    )
                )

                # Envoyer les événements Kafka après la transaction
        for product_id, quantity in quantities.items():
            publish_event(
                "StockReleased",
                product_id,
                quantity
            )

        return {"success": True}

    finally:
        connection.close()



@app.get("/api/dashboard/inventory", dependencies=[Depends(require_read)])
def inventory_dashboard():
    connection = get_connection()

    try:
        products = connection.execute("""
            SELECT product_id, quantity, updated_at
            FROM inventory_dashboard
            ORDER BY product_id
        """).fetchall()

        return {
            "total_products": len(products),
            "total_stock": sum(p["quantity"] for p in products),
            "products": products
        }

    finally:
        connection.close()


