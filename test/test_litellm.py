"""Test the LiteLLM adapter without external API calls."""

import json
import unittest
from unittest.mock import patch

import httpx

from backend.integrations.litellm import generate_reply


class GenerateReplyTests(unittest.IsolatedAsyncioTestCase):
    """Verify request construction and upstream response handling."""

    async def call_adapter(self, handler, base_url="http://proxy.test"):
        """Run the adapter against an in-memory HTTP transport."""
        client = httpx.AsyncClient(transport=httpx.MockTransport(handler), timeout=60.0)
        with patch(
            "backend.integrations.litellm.httpx.AsyncClient", return_value=client
        ) as factory:
            try:
                return await generate_reply(
                    "Hello", base_url, "test-only-key", "glm-5.1"
                )
            finally:
                factory.assert_called_once_with(timeout=60.0)

    async def test_request_and_reply(self):
        """Send the configured model, credentials and non-streaming messages."""

        def handler(request):
            self.assertEqual(str(request.url), "http://proxy.test/v1/chat/completions")
            self.assertEqual(request.method, "POST")
            self.assertEqual(request.headers["Authorization"], "Bearer test-only-key")
            self.assertEqual(
                json.loads(request.content),
                {
                    "model": "glm-5.1",
                    "messages": [{"role": "user", "content": "Hello"}],
                    "stream": False,
                },
            )
            return httpx.Response(
                200, json={"choices": [{"message": {"content": "Hi"}}]}
            )

        for base_url in ("http://proxy.test", "http://proxy.test/"):
            with self.subTest(base_url=base_url):
                self.assertEqual(await self.call_adapter(handler, base_url), "Hi")

    async def test_http_errors(self):
        """Reject HTTP errors before attempting to parse a success payload."""
        for status in (401, 429, 500):
            with self.subTest(status=status):
                with self.assertRaises(httpx.HTTPStatusError):
                    await self.call_adapter(
                        lambda request: httpx.Response(status, text="Upstream error")
                    )

    async def test_invalid_reply(self):
        """Reject malformed payloads instead of returning empty reply text."""
        payloads = [
            [],
            {},
            {"choices": None},
            {"choices": []},
            {"choices": [None]},
            {"choices": [{}]},
            {"choices": [{"message": None}]},
            {"choices": [{"message": {}}]},
            {"choices": [{"message": {"content": None}}]},
            {"choices": [{"message": {"content": ""}}]},
            {"choices": [{"message": {"content": "  "}}]},
            {"choices": [{"message": {"content": 123}}]},
        ]
        for payload in payloads:
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    await self.call_adapter(
                        lambda request: httpx.Response(200, json=payload)
                    )

    async def test_invalid_json(self):
        """Reject a successful HTTP response that is not JSON."""
        with self.assertRaises(ValueError):
            await self.call_adapter(
                lambda request: httpx.Response(200, text="not JSON")
            )

    async def test_timeout(self):
        """Allow timeout exceptions to reach the caller."""

        def handler(request):
            raise httpx.ReadTimeout("Upstream timed out.", request=request)

        with self.assertRaises(httpx.ReadTimeout):
            await self.call_adapter(handler)
