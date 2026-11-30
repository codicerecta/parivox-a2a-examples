"""The Agent Card Harbor Parts Supply publishes at /.well-known/agent-card.json."""

from __future__ import annotations

from a2a.types import a2a_pb2 as pb
from a2a.utils.constants import PROTOCOL_VERSION_CURRENT, TransportProtocol

AGENT_NAME = "Harbor Parts Supply"
AGENT_VERSION = "0.1.0"
SKILL_ID = "parts-quote"
# Parivox's optional duration convention; see research-specialist-sdk/app/card.py.
DURATION_EXTENSION_URI = "https://parivox.net/a2a/extensions/duration/v1"


def build_agent_card(
    public_url: str,
    *,
    auth_enabled: bool,
    typical_duration_seconds: float | None = None,
) -> pb.AgentCard:
    card = pb.AgentCard(
        name=AGENT_NAME,
        description=(
            "Parts desk for Harbor Parts Supply, a (fictional) bicycle parts "
            "distributor. Finds compatible parts for a bike, checks stock at two "
            "warehouses, and returns a quote with price and delivery time."
        ),
        version=AGENT_VERSION,
        capabilities=pb.AgentCapabilities(streaming=True),
        default_input_modes=["text/plain"],
        default_output_modes=["text/markdown"],
        skills=[
            pb.AgentSkill(
                id=SKILL_ID,
                name="Parts quote",
                description=(
                    "Quote a replacement part for a bike: compatible part, trade "
                    "price, stock, delivery time and a compatibility note. Name the "
                    "part and the bike's brand, model and year."
                ),
                tags=["parts", "quote", "stock", "bicycles"],
                examples=[
                    "Motor controller for a 2021 Driftwood Haul cargo bike.",
                    "Brake pads for a 2023 Kestrel Swift e-bike, quantity 2.",
                ],
                input_modes=["text/plain"],
                output_modes=["text/markdown"],
            )
        ],
        supported_interfaces=[
            pb.AgentInterface(
                url=public_url,
                protocol_binding=TransportProtocol.JSONRPC,
                protocol_version=PROTOCOL_VERSION_CURRENT,
            )
        ],
    )

    if typical_duration_seconds and typical_duration_seconds > 0:
        extension = card.capabilities.extensions.add()
        extension.uri = DURATION_EXTENSION_URI
        extension.description = (
            "Typical wall-clock duration of a task on this deployment, in seconds."
        )
        extension.required = False
        extension.params.update({"typicalSeconds": float(typical_duration_seconds)})

    if auth_enabled:
        card.security_schemes["apiKey"].api_key_security_scheme.name = "X-API-Key"
        card.security_schemes["apiKey"].api_key_security_scheme.location = "header"
        requirement = card.security_requirements.add()
        requirement.schemes["apiKey"].CopyFrom(pb.StringList())

    return card


__all__ = ["AGENT_NAME", "AGENT_VERSION", "DURATION_EXTENSION_URI", "SKILL_ID", "build_agent_card"]
