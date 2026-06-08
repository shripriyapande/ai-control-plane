# sdk/client.py
# Teams install this SDK to use the platform
# pip install ai-control-plane-sdk (your package)

import httpx
from pydantic import BaseModel


class PlatformClient:
    """
    SDK for teams to interact with the AI Control Plane.
    Hides all platform complexity behind simple methods.
    """

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        team:     str = "default",
        api_key:  str | None = None
    ):
        self.base_url = base_url
        self.team     = team
        self.headers  = {"X-Team-ID": team}
        if api_key:
            self.headers["Authorization"] = f"Bearer {api_key}"

    def register_agent(self, config: dict) -> dict:
        """Register a new agent on the platform."""
        r = httpx.post(
            f"{self.base_url}/agents/register",
            json=config,
            headers=self.headers
        )
        r.raise_for_status()
        return r.json()

    def run_agent(
        self,
        agent_id:   str,
        question:   str,
        user_id:    str = "sdk_user"
    ) -> dict:
        """Run an agent and return the result."""
        r = httpx.post(
            f"{self.base_url}/agents/{agent_id}/run",
            json={"user_input": question, "user_id": user_id},
            headers=self.headers,
            timeout=60,
        )
        r.raise_for_status()
        return r.json()

    def get_metrics(self) -> dict:
        """Return platform metrics."""
        r = httpx.get(
            f"{self.base_url}/platform/metrics",
            headers=self.headers
        )
        r.raise_for_status()
        return r.json()

    def evaluate_agent(self, agent_id: str) -> dict:
        """Return evaluation summary for an agent."""
        r = httpx.get(
            f"{self.base_url}/agents/{agent_id}/evaluation",
            headers=self.headers
        )
        r.raise_for_status()
        return r.json()
