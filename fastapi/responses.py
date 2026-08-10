from typing import Any

from fastapi.exceptions import FastAPIDeprecationWarning
from fastapi.sse import EventSourceResponse as EventSourceResponse  # noqa
from starlette.responses import FileResponse as FileResponse  # noqa
from starlette.responses import HTMLResponse as HTMLResponse  # noqa
from starlette.responses import JSONResponse as JSONResponse  # noqa
from starlette.responses import PlainTextResponse as PlainTextResponse  # noqa
from starlette.responses import RedirectResponse as RedirectResponse  # noqa
from starlette.responses import Response as Response  # noqa
from starlette.responses import StreamingResponse as StreamingResponse  # noqa
from typing_extensions import deprecated
from httpx import AsyncClient

class RemoteFileResponse(StreamingResponse):

    def __init__(self, 
        url: str,
        filename: str = None, 
        **kwargs
    ) -> None:
        from starlette.background import BackgroundTask
        from email.message import Message
        from urllib.parse import unquote
        import requests, re

        client = AsyncClient()

        url = url.rstrip('/')

        # Synchronously resolve the filename and real asset path if not provided
        if filename is None:
            # Follow redirects using requests to handle shorteners/CDN forwarding
            head_response = requests.head(url, allow_redirects=True)
            content_type = head_response.headers.get("Content-Type", "").lower()

            # 1. HANDLE WEB PAGES: Extract binary link if we hit an HTML page instead of a file
            if "text/html" in content_type:
                get_response = requests.get(url, allow_redirects=True)
                html_text = get_response.text
                
                # Update the target URL to the final actual destination
                head_response = get_response
                url = get_response.url

                # Scan HTML for an embedded source mirror download file matching common formats
                mirror_match = re.search(r'href=["\'](https://[^"\']+\.(?:msi|exe|zip|dmg|tar\.xz|pkg|gz|rar))["\']', html_text, re.IGNORECASE)
                if mirror_match:
                    url = mirror_match.group(1)
                    # Send a fresh HEAD request to capture the true CDN file attributes
                    head_response = requests.head(url, allow_redirects=True)

            # 2. RESOLVE FILENAME: Read Content-Disposition parameters from the resolved server
            msg = Message()
            msg['Content-Disposition'] = head_response.headers.get("Content-Disposition", "")
            detected_filename = msg.get_param("filename")

            if detected_filename is not None:
                filename = unquote(str(detected_filename))
            else:
                # 3. FALLBACK: Parse the clean string path of the final destination address
                final_url = head_response.url if hasattr(head_response, 'url') else url
                clean_path = final_url.split("?")[0]
                filename = clean_path.split("/")[-1] or "download"

        headers = kwargs.pop("headers", {})
        headers["Content-Disposition"] = f'attachment; filename="{filename}"'

        super().__init__(
            content = self._stream(client, url),
            headers = headers,
            background = BackgroundTask(client.aclose), 
            **kwargs
        )

    async def _stream(self, client:AsyncClient, url:str):

        async with client.stream("GET", url, follow_redirects=True) as response:

            response.raise_for_status()

            async for chunk in response.aiter_bytes():
                yield chunk

try:
    import ujson
except ImportError:  # pragma: nocover
    ujson = None  # type: ignore


try:
    import orjson
except ImportError:  # pragma: nocover
    orjson = None  # type: ignore


@deprecated(
    "UJSONResponse is deprecated, FastAPI now serializes data directly to JSON "
    "bytes via Pydantic when a return type or response model is set, which is "
    "faster and doesn't need a custom response class. Read more in the FastAPI "
    "docs: https://fastapi.tiangolo.com/advanced/custom-response/#orjson-or-response-model "
    "and https://fastapi.tiangolo.com/tutorial/response-model/",
    category=FastAPIDeprecationWarning,
    stacklevel=2,
)
class UJSONResponse(JSONResponse):
    """JSON response using the ujson library to serialize data to JSON.

    **Deprecated**: `UJSONResponse` is deprecated. FastAPI now serializes data
    directly to JSON bytes via Pydantic when a return type or response model is
    set, which is faster and doesn't need a custom response class.

    Read more in the
    [FastAPI docs for Custom Response](https://fastapi.tiangolo.com/advanced/custom-response/#orjson-or-response-model)
    and the
    [FastAPI docs for Response Model](https://fastapi.tiangolo.com/tutorial/response-model/).

    **Note**: `ujson` is not included with FastAPI and must be installed
    separately, e.g. `pip install ujson`.
    """

    def render(self, content: Any) -> bytes:
        assert ujson is not None, "ujson must be installed to use UJSONResponse"
        return ujson.dumps(content, ensure_ascii=False).encode("utf-8")


@deprecated(
    "ORJSONResponse is deprecated, FastAPI now serializes data directly to JSON "
    "bytes via Pydantic when a return type or response model is set, which is "
    "faster and doesn't need a custom response class. Read more in the FastAPI "
    "docs: https://fastapi.tiangolo.com/advanced/custom-response/#orjson-or-response-model "
    "and https://fastapi.tiangolo.com/tutorial/response-model/",
    category=FastAPIDeprecationWarning,
    stacklevel=2,
)
class ORJSONResponse(JSONResponse):
    """JSON response using the orjson library to serialize data to JSON.

    **Deprecated**: `ORJSONResponse` is deprecated. FastAPI now serializes data
    directly to JSON bytes via Pydantic when a return type or response model is
    set, which is faster and doesn't need a custom response class.

    Read more in the
    [FastAPI docs for Custom Response](https://fastapi.tiangolo.com/advanced/custom-response/#orjson-or-response-model)
    and the
    [FastAPI docs for Response Model](https://fastapi.tiangolo.com/tutorial/response-model/).

    **Note**: `orjson` is not included with FastAPI and must be installed
    separately, e.g. `pip install orjson`.
    """

    def render(self, content: Any) -> bytes:
        assert orjson is not None, "orjson must be installed to use ORJSONResponse"
        return orjson.dumps(
            content, option=orjson.OPT_NON_STR_KEYS | orjson.OPT_SERIALIZE_NUMPY
        )
