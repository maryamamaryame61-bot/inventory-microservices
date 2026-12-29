from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Service Registry")

services = {}


class Service(BaseModel):
    name: str
    url: str


@app.get("/")
def home():
    return {"message": "Service Registry is running"}


@app.post("/registry/register")
def register_service(service: Service):
    services[service.name] = service.url

    return {
        "message": "Service registered successfully",
        "name": service.name,
        "url": service.url
    }


@app.get("/registry/services")
def get_services():
    return services


@app.get("/registry/services/{service_name}")
def get_service(service_name: str):
    if service_name not in services:
        return {"error": "Service not found"}

    return {
        "name": service_name,
        "url": services[service_name]
    }