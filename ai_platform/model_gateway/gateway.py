# platform/model_gateway/gateway.py
# Routes requests to the right LLM based on task type,
# cost, latency requirements, and model availability

from pydantic import BaseModel
from typing import Literal
from langchain_ollama import OllamaLLM
from loguru import logger
import time


class RoutingConfig(BaseModel):
    """Defines how to route a request."""
    task_type:        Literal["SIMPLE", "REASONING", "CODING", "SENSITIVE"]
    max_latency_ms:   int   = 5000
    max_cost_tokens:  int   = 2000
    require_local:    bool  = False   # True = must stay on-prem


class ModelSpec(BaseModel):
    name:          str
    provider:      str
    cost_tier:     Literal["FREE", "LOW", "MEDIUM", "HIGH"]
    avg_latency_ms: int
    strengths:     list[str]
    is_local:      bool


# Model catalogue — extend with cloud models when available
MODEL_CATALOGUE = {
    "llama3.2": ModelSpec(
        name="llama3.2",
        provider="ollama",
        cost_tier="FREE",
        avg_latency_ms=3000,
        strengths=["general", "reasoning", "instruction"],
        is_local=True,
    ),
    "phi3:mini": ModelSpec(
        name="phi3:mini",
        provider="ollama",
        cost_tier="FREE",
        avg_latency_ms=1200,
        strengths=["simple", "fast", "coding"],
        is_local=True,
    ),
    "mistral:7b": ModelSpec(
        name="mistral:7b",
        provider="ollama",
        cost_tier="FREE",
        avg_latency_ms=4000,
        strengths=["reasoning", "coding", "analysis"],
        is_local=True,
    ),
}


class ModelGateway:
    """
    Routes each request to the optimal model.
    Handles fallback if primary model is unavailable.
    Tracks usage for cost and performance monitoring.
    """

    def __init__(self, ollama_url: str = "http://localhost:11434"):
        self.ollama_url = ollama_url
        self._usage_log: list[dict] = []

    def select_model(self, config: RoutingConfig) -> str:
        """Select best model for the given routing config."""

        # Rule 1: Sensitive data must use local model
        if config.require_local or config.task_type == "SENSITIVE":
            local_models = {
                k: v for k, v in MODEL_CATALOGUE.items() if v.is_local
            }
            # Pick fastest local model
            return min(
                local_models,
                key=lambda k: local_models[k].avg_latency_ms
            )

        # Rule 2: Simple tasks use cheapest fast model
        if config.task_type == "SIMPLE" and config.max_latency_ms < 2000:
            return "phi3:mini"

        # Rule 3: Complex reasoning uses best available
        if config.task_type in ["REASONING", "CODING"]:
            return "mistral:7b"

        # Default
        return "llama3.2"

    def invoke(
        self,
        prompt:  str,
        config:  RoutingConfig,
        agent_id: str = "unknown",
    ) -> dict:
        """
        Invoke the selected model with automatic fallback.
        Returns response with full routing metadata.
        """
        model_name = self.select_model(config)
        start_time = time.perf_counter()
        attempt    = 0
        last_error = None

        # Try primary then fallback
        models_to_try = [model_name, "phi3:mini"]

        for model in models_to_try:
            attempt += 1
            try:
                llm      = OllamaLLM(model=model, base_url=self.ollama_url)
                response = llm.invoke(prompt)
                latency  = round((time.perf_counter() - start_time) * 1000)

                result = {
                    "response":      response,
                    "model_used":    model,
                    "model_selected": model_name,
                    "latency_ms":    latency,
                    "attempt":       attempt,
                    "fallback_used": model != model_name,
                    "agent_id":      agent_id,
                }

                # Log usage for observability
                self._usage_log.append(result)
                logger.info(
                    f"Model invoked: {model} | "
                    f"latency={latency}ms | agent={agent_id}"
                )
                return result

            except Exception as e:
                last_error = e
                logger.warning(
                    f"Model {model} failed: {e}. "
                    f"{'Trying fallback...' if attempt == 1 else 'All models failed.'}"
                )

        raise RuntimeError(
            f"All models failed for agent {agent_id}. "
            f"Last error: {last_error}"
        )

    def get_usage_stats(self) -> dict:
        """Return usage statistics for monitoring dashboard."""
        if not self._usage_log:
            return {"total_requests": 0}

        total      = len(self._usage_log)
        fallbacks  = sum(1 for r in self._usage_log if r["fallback_used"])
        avg_latency = sum(
            r["latency_ms"] for r in self._usage_log
        ) / total

        by_model = {}
        for r in self._usage_log:
            m = r["model_used"]
            by_model[m] = by_model.get(m, 0) + 1

        return {
            "total_requests":  total,
            "fallback_rate":   round(fallbacks / total, 3),
            "avg_latency_ms":  round(avg_latency),
            "requests_by_model": by_model,
        }


# Singleton
gateway = ModelGateway()
