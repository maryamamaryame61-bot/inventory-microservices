
from concurrent import futures
import grpc

import inventory_pb2
import inventory_pb2_grpc

from database import get_connection

class InventoryService(inventory_pb2_grpc.InventoryServiceServicer):

    def CheckAvailability(self, request, context):
        connection = get_connection()

        try:
            for item in request.items:

                if item.quantity <= 0:
                    return inventory_pb2.CheckResponse(
                        available=False
                    )

                stock = connection.execute(
                    """
                    SELECT quantity
                    FROM stock
                    WHERE product_id = %s
                    """,
                    (item.productId,)
                ).fetchone()

                if stock is None or stock["quantity"] < item.quantity:
                    return inventory_pb2.CheckResponse(
                        available=False
                    )

            return inventory_pb2.CheckResponse(
                available=True
            )

        finally:
            connection.close()

def serve():
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10)
    )

    inventory_pb2_grpc.add_InventoryServiceServicer_to_server(
        InventoryService(),
        server
    )

    from pathlib import Path

    certs = Path(__file__).parent / "certs"

    credentials = grpc.ssl_server_credentials(
        [
            (
                (certs / "server.key").read_bytes(),
                (certs / "server.crt").read_bytes()
            )
        ],
        root_certificates=(certs / "ca.crt").read_bytes(),
        require_client_auth=True
    )

    server.add_secure_port("[::]:50051", credentials)

    server.start()

    print("Inventory gRPC Server running on port 50051")

    server.wait_for_termination()

if __name__ == "__main__":
    serve()

