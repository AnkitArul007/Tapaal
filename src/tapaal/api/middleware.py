"""HTTP request correlation and access logging."""

import logging
import re
from uuid import uuid4

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from tapaal.core.logging import request_id

logger = logging.getLogger(__name__)


class RequestIDMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        values = Headers(scope=scope).getlist("x-request-id")
        if len(values) == 1 and re.fullmatch(r"[A-Za-z0-9._:-]{1,64}", values[0]):
            current = values[0]
        else:
            current = str(uuid4())

        async def send_with_id(message: Message) -> None:
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message)["X-Request-ID"] = current
                # Use the route template, never the raw URL, headers or body.
                route = getattr(scope.get("route"), "path", "<unmatched>")
                logger.info("%s %s %d", scope["method"], route, message["status"])
            await send(message)

        token = request_id.set(current)
        try:
            await self.app(scope, receive, send_with_id)
        finally:
            request_id.reset(token)
