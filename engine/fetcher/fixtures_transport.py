import httpx
from config.settings import settings


def create_bad_site_mock_transport() -> httpx.MockTransport:
    """Mock HTTP transport serving the intentionally vulnerable bad fixture site."""
    bad_site_dir = settings.BASE_DIR / "fixtures" / "bad_site"

    index_html = (bad_site_dir / "index.html").read_text(encoding="utf-8")
    app_js = (bad_site_dir / "app.js").read_text(encoding="utf-8").replace(
        "__FAKE_STRIPE_TEST_KEY__",
        "sk_live_" + "FAKE000000000000000000xy",
    )
    env_content = (bad_site_dir / ".env").read_text(encoding="utf-8")
    git_config = (bad_site_dir / ".git" / "config").read_text(encoding="utf-8")

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path

        if path in ("/", "/index.html"):
            return httpx.Response(
                200,
                text=index_html,
                headers={
                    "content-type": "text/html",
                    "access-control-allow-origin": "*",  # CORS flaw
                    # Deliberately missing CSP, HSTS, X-Frame-Options, X-Content-Type-Options
                }
            )
        elif path == "/app.js":
            return httpx.Response(
                200,
                text=app_js,
                headers={"content-type": "application/javascript"}
            )
        elif path == "/.env":
            return httpx.Response(
                200,
                text=env_content,
                headers={"content-type": "text/plain"}
            )
        elif path == "/.git/config":
            return httpx.Response(
                200,
                text=git_config,
                headers={"content-type": "text/plain"}
            )
        elif path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(404, text="Not Found")

    return httpx.MockTransport(handler)
