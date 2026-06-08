# platform/agent_registry/registry.py
# Central registry — all agents register here

from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
import uuid
from loguru import logger


class AgentConfig(BaseModel):
    """Configuration for any agent on the platform."""

    # Identity
    agent_id:    str = Field(default_factory=lambda: str(uuid.uuid4()))
    name:        str
    version:     str = "1.0.0"
    description: str
    owner_team:  str

    # Model preferences
    preferred_model:  str = "llama3.2"
    fallback_model:   str = "phi3:mini"
    max_tokens:       int = 1024
    temperature:      float = 0.1

    # Capabilities
    tools_required:   list[str] = []
    rag_collections:  list[str] = []
    requires_human_review: bool = False

    # Governance
    data_classification: Literal["PUBLIC", "INTERNAL", "CONFIDENTIAL"] = "INTERNAL"
    pii_handling:  bool = False
    audit_required: bool = True

    # Lifecycle
    status:      Literal["REGISTERED", "ACTIVE", "DEPRECATED"] = "REGISTERED"
    created_at:  datetime = Field(default_factory=datetime.utcnow)
    updated_at:  datetime = Field(default_factory=datetime.utcnow)


class AgentRegistry:
    """
    Central registry for all AI agents on the platform.
    In production: backed by PostgreSQL.
    Here: in-memory for simplicity.
    """
    _agents: dict[str, AgentConfig] = {}

    def register(self, config: AgentConfig) -> AgentConfig:
        self._agents[config.agent_id] = config
        logger.info(
            f"Agent registered: {config.name} "
            f"(id={config.agent_id}, team={config.owner_team})"
        )
        return config

    def get(self, agent_id: str) -> AgentConfig | None:
        return self._agents.get(agent_id)

    def list_agents(self, team: str | None = None) -> list[AgentConfig]:
        agents = list(self._agents.values())
        if team:
            agents = [a for a in agents if a.owner_team == team]
        return agents

    def activate(self, agent_id: str) -> AgentConfig:
        agent = self._agents[agent_id]
        agent.status = "ACTIVE"
        agent.updated_at = datetime.utcnow()
        logger.info(f"Agent activated: {agent.name}")
        return agent

    def deprecate(self, agent_id: str) -> AgentConfig:
        agent = self._agents[agent_id]
        agent.status = "DEPRECATED"
        agent.updated_at = datetime.utcnow()
        logger.warning(f"Agent deprecated: {agent.name}")
        return agent


# Singleton
registry = AgentRegistry()
