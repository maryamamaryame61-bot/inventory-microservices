import subprocess
import sys
import uvicorn

grpc_process = subprocess.Popen(
    [sys.executable, "grpc_server.py"]
)

try:
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8083
    )
finally:
    grpc_process.terminate()
    grpc_process.wait()