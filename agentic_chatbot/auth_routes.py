import json
import os
from datetime import datetime, timedelta, timezone

from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import HTMLResponse, Response
from starlette.routing import Route

import sessions


def _cookie_path() -> str:
    try:
        from streamlit import config

        base = (config.get_option("server.baseUrlPath") or "").strip("/")
    except Exception:
        base = ""
    return f"/{base}" if base else "/"


def _is_secure_request(request: Request) -> bool:
    override = os.getenv("AUTH_COOKIE_SECURE")
    if override is not None:
        return override.strip().lower() in {"1", "true", "yes", "on"}

    forwarded_proto = request.headers.get("x-forwarded-proto", "")
    if forwarded_proto.split(",")[0].strip().lower() == "https":
        return True
    if request.url.scheme == "https":
        return True
    return os.getenv("RENDER", "").strip().lower() == "true"


def _set_session_cookie(response: Response, request: Request, token: str) -> None:
    max_age = sessions.get_session_ttl_seconds()
    response.set_cookie(
        key=sessions.SESSION_COOKIE_NAME,
        value=token,
        max_age=max_age,
        expires=datetime.now(timezone.utc) + timedelta(seconds=max_age),
        path=_cookie_path(),
        secure=_is_secure_request(request),
        httponly=True,
        samesite="lax",
    )


def _clear_session_cookie(response: Response, request: Request) -> None:
    response.delete_cookie(
        key=sessions.SESSION_COOKIE_NAME,
        path=_cookie_path(),
        secure=_is_secure_request(request),
        httponly=True,
        samesite="lax",
    )


def _parent_redirect_html(message: str, redirect_url: str) -> HTMLResponse:
    safe_message = (
        message.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    url_json = json.dumps(redirect_url)
    html = f"""<!doctype html>
<html>
<body>
<p>{safe_message}</p>
<p><a href="{redirect_url}">Continue</a></p>
<script>
(function () {{
  var target = {url_json};
  try {{
    var script = window.parent.document.createElement("script");
    script.textContent = "window.location.replace(" + JSON.stringify(target) + ");";
    window.parent.document.body.appendChild(script);
  }} catch (err) {{
    window.location.replace(target);
  }}
}})();
</script>
</body>
</html>"""
    return HTMLResponse(html)


async def session_exchange(request: Request) -> Response:
    form = await request.form()
    code = str(form.get("code") or "")

    token = await run_in_threadpool(sessions.exchange_login_code, code)

    if not token:
        return _parent_redirect_html(
            "This sign-in link is invalid or has expired. Returning to login.",
            _cookie_path(),
        )

    response = _parent_redirect_html(
        "Signing you in...",
        _cookie_path(),
    )
    _set_session_cookie(response, request, token)
    return response


async def logout(request: Request) -> Response:
    token = request.cookies.get(sessions.SESSION_COOKIE_NAME)
    if token:
        await run_in_threadpool(sessions.revoke_session_token, token)

    response = _parent_redirect_html(
        "Signing you out...",
        _cookie_path(),
    )
    _clear_session_cookie(response, request)
    return response


def create_auth_routes() -> list[Route]:
    return [
        Route("/auth/session", session_exchange, methods=["POST"]),
        Route("/auth/logout", logout, methods=["GET", "POST"]),
    ]
