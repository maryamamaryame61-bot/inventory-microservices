from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime, timezone
import httpx

app = FastAPI(title="API Gateway")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Service Registry
services = {}

# Activity logs
activity_logs = []


class Service(BaseModel):
    name: str
    address: str


@app.get("/")
def home():
    return {"message": "API Gateway is running"}


# Register a microservice
@app.post("/registry/register")
def register_service(service: Service):

    services[service.name] = service.address.rstrip("/")

    return {
        "message": "Service registered successfully",
        "name": service.name,
        "address": services[service.name]
    }


# List registered microservices
@app.get("/registry/services")
def get_services():
    return services


# Activity logging
@app.middleware("http")
async def log_requests(request: Request, call_next):

    response = await call_next(request)

    activity_logs.append({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "client_ip": request.client.host if request.client else None,
        "browser": request.headers.get("user-agent", ""),
        "method": request.method,
        "path": request.url.path,
        "status_code": response.status_code
    })

    return response


# Desktop-only activity endpoint
@app.get("/activity")
def get_activity(request: Request):

    user_agent = request.headers.get("user-agent", "").lower()

    mobile_keywords = ["mobile", "android", "iphone", "ipad"]

    if any(word in user_agent for word in mobile_keywords):
        raise HTTPException(
            status_code=403,
            detail="Access denied for mobile devices"
        )

    return {
        "total_requests": len(activity_logs),
        "activities": activity_logs
    }


# Dynamic reverse proxy
async def forward_request(
    service_name: str,
    path: str,
    request: Request
):

    if service_name not in services:
        raise HTTPException(
            status_code=503,
            detail="Service unavailable"
        )

    target_url = f"{services[service_name]}/{path}"

    headers = {}

    for header in ["content-type", "authorization", "accept"]:
        if header in request.headers:
            headers[header] = request.headers[header]

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:

            response = await client.request(
                method=request.method,
                url=target_url,
                params=request.query_params,
                content=await request.body(),
                headers=headers
            )

            return Response(
                content=response.content,
                status_code=response.status_code,
                headers={
                    "content-type": response.headers.get(
                        "content-type", "application/json"
                    )
                }
            )

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="Microservice unavailable"
        )


# Dynamic routing
@app.api_route(
    "/{service}/{path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE"]
)
async def gateway(service: str, path: str, request: Request):

    return await forward_request(
        f"{service}-service",
        path,
        request
    )


@app.api_route(
    "/{service}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE"]
)
async def gateway_root(service: str, request: Request):

    return await forward_request(
        f"{service}-service",
        "",
        request
    )