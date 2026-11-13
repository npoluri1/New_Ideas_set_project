from fastapi import FastAPI

app = FastAPI(title="AI OS Integration Service")

@app.get("/health")
async def health():
    return {"status": "ok", "service": "integration-service"}

@app.post("/api/v1/integrations/webhook")
async def register_webhook(config: dict):
    return {"status": "registered", "url": config.get("url")}

@app.get("/api/v1/integrations/connectors")
async def list_connectors():
    return {
        "connectors": [
            {"name": "slack", "type": "messaging", "configured": False},
            {"name": "salesforce", "type": "crm", "configured": False},
            {"name": "hubspot", "type": "marketing", "configured": False},
            {"name": "jira", "type": "project_management", "configured": False},
        ]
    }

@app.post("/api/v1/integrations/connectors/{name}/configure")
async def configure_connector(name: str, config: dict):
    return {"connector": name, "status": "configured"}
