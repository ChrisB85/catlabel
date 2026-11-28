"""Static frontend files whose page is revalidated on every load."""

from __future__ import annotations

import os

from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope


class FrontendFiles(StaticFiles):
    """Serve the built frontend so an update is picked up on the next load.

    Bundles carry a content hash in their names and may be cached, but the page
    that names them must not be: a cached page keeps requesting the previous
    build's bundles, which an updated server no longer serves.
    """

    def file_response(
        self,
        full_path: str | os.PathLike[str],
        stat_result: os.stat_result,
        scope: Scope,
        status_code: int = 200,
    ) -> Response:
        response = super().file_response(full_path, stat_result, scope, status_code)
        if os.fspath(full_path).endswith(".html"):
            response.headers["cache-control"] = "no-cache"
        return response
