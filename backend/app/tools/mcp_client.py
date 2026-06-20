"""
MCP Client - Intégration avec le serveur MCP médical
"""
import httpx
import json
import os
from typing import Optional


class MCPClient:
    def __init__(self, base_url: str = None):
        if base_url is None:
            base_url = os.getenv("MCP_SERVER_URL", "http://localhost:8001")
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=30.0)

    async def call_tool(self, tool_name: str, arguments: dict) -> dict:
        """Appelle un outil exposé par le serveur MCP."""
        try:
            response = await self.client.post(
                f"{self.base_url}/tools/{tool_name}",
                json={"arguments": arguments}
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"error": str(e), "tool": tool_name}

    async def get_medical_reference(self, symptom: str) -> Optional[str]:
        """Récupère une référence médicale depuis le serveur MCP."""
        result = await self.call_tool("get_medical_reference", {"symptom": symptom})
        return result.get("reference")

    async def check_red_flags(self, symptoms: list[str]) -> dict:
        """Vérifie les red flags médicaux via MCP."""
        result = await self.call_tool("check_red_flags", {"symptoms": symptoms})
        return result

    async def close(self):
        await self.client.aclose()


# Instance globale
mcp_client = MCPClient()
