import httpx


async def generate_reply(message: str, base_url: str, api_key: str, model: str) -> str:
    """Generate reply text using a proxy base URL without the /v1 suffix."""
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            base_url.rstrip("/") + "/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "messages": [{"role": "user", "content": message}],
                "model": model,
                "stream": False,
            },
        )
        response.raise_for_status()
        response_data = response.json()

    try:
        content = response_data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError("LiteLLM returned an invalid reply structure.") from exc

    if not isinstance(content, str) or not content.strip():
        raise ValueError("LiteLLM returned no reply text.")

    return content
