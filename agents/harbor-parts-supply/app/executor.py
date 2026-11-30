"""Runs one parts quote as an A2A task: Task first, progress, artifact, completed.

The catalog answers instantly; the pause before each step stands in for a real
supplier's systems and is what lets a person watching see the progress. Every
step is a WORKING status with a short message, which a Parivox room shows in
its chat under the agent's name.
"""

from __future__ import annotations

import asyncio
import logging

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import TaskUpdater
from a2a.types import a2a_pb2 as pb

from .catalog import plan_quote, quote_reference

logger = logging.getLogger("a2a.executor")

QUOTE_ARTIFACT_NAME = "quote.md"


class QuoteExecutor(AgentExecutor):
    def __init__(self, step_delay_seconds: float = 0.0) -> None:
        self._delay = step_delay_seconds

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        text = _request_text(context)

        # The Task goes first. Enqueuing a status update before it raises -32006.
        await event_queue.enqueue_event(
            pb.Task(
                id=context.task_id,
                context_id=context.context_id,
                status=pb.TaskStatus(state=pb.TaskState.TASK_STATE_SUBMITTED),
            )
        )
        updater = TaskUpdater(event_queue, context.task_id, context.context_id)

        if not text:
            await updater.failed(
                message=updater.new_agent_message(
                    [pb.Part(text="No request was provided. Name the part and the bike.")]
                )
            )
            return

        await updater.start_work()
        logger.info("Quoting: %s", text[:200])
        try:
            plan = plan_quote(text)
            for step in plan.steps:
                if self._delay:
                    await asyncio.sleep(self._delay)
                await updater.update_status(
                    pb.TaskState.TASK_STATE_WORKING,
                    message=updater.new_agent_message([pb.Part(text=step)]),
                )
            await updater.add_artifact(
                [pb.Part(text=plan.quote_markdown)],
                name=QUOTE_ARTIFACT_NAME,
                metadata={"reference": quote_reference(text), "skus": list(plan.matched_skus)},
            )
        except Exception as exc:  # noqa: BLE001 - every failure must end the task
            logger.exception("Quote failed")
            await updater.failed(
                message=updater.new_agent_message([pb.Part(text=f"Quote failed: {exc}")])
            )
            return
        await updater.complete()

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        updater = TaskUpdater(event_queue, context.task_id, context.context_id)
        await updater.update_status(pb.TaskState.TASK_STATE_CANCELED)


def _request_text(context: RequestContext) -> str:
    """The request, plus any background excerpts the caller chose to disclose."""
    text = (context.get_user_input() or "").strip()
    message = getattr(context, "message", None)
    if not text and message is not None:
        text = " ".join(part.text for part in message.parts if part.text).strip()
    metadata = getattr(message, "metadata", None) if message is not None else None
    excerpts: list[str] = []
    if metadata:
        try:
            raw = metadata["permittedContext"]
        except (KeyError, TypeError):
            raw = []
        if isinstance(raw, str):
            excerpts = [raw]
        else:
            try:
                excerpts = [str(item) for item in raw]
            except TypeError:
                excerpts = []
    # Excerpts can carry the bike details the request left out ("it's a 2021
    # Driftwood"), so they are matched together with it.
    return " ".join([text, *excerpts]).strip()


__all__ = ["QUOTE_ARTIFACT_NAME", "QuoteExecutor"]
