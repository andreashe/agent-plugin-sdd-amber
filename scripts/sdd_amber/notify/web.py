"""One HTTP call with a time limit. Redirects are not followed: a header with a secret must not reach another host."""
from __future__ import annotations

import urllib.error
import urllib.request
from typing import Dict, Optional

from sdd_amber.notify.config import NotifyError


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        return None


def call(method: str, url: str, headers: Dict[str, str], body: Optional[bytes], timeout: float,
         proxy: bool = True) -> bytes:
    """Return the response body; raises :class:`NotifyError` for every answer that is not 2xx."""
    handlers = [_NoRedirect()] + ([] if proxy else [urllib.request.ProxyHandler({})])  # type: ignore[list-item]
    try:
        request = urllib.request.Request(url, data=body, headers=headers, method=method)
        with urllib.request.build_opener(*handlers).open(request, timeout=timeout) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        exc.close()
        raise NotifyError("HTTP status %d" % exc.code)
    except urllib.error.URLError as exc:
        raise NotifyError("no connection (%s)" % type(exc.reason).__name__)
    except (OSError, ValueError) as exc:
        raise NotifyError("no connection (%s)" % type(exc).__name__)
