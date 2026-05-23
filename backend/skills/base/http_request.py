import logging
import httpx

logger = logging.getLogger("skill")


def run(args: dict) -> dict:
    """Make an HTTP GET or POST request."""
    method = args.get("method", "GET").upper()
    url = args.get("url", "")
    headers = args.get("headers", {})
    body = args.get("body", None)
    timeout = args.get("timeout", 15)

    if not url:
        return {"success": False, "result": None, "error": "url is required"}

    try:
        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            if method == "GET":
                resp = client.get(url, headers=headers)
            elif method == "POST":
                resp = client.post(url, json=body, headers=headers)
            else:
                return {"success": False, "result": None, "error": f"Unsupported method: {method}"}

        logger.info(f"http_request: {method} {url} → {resp.status_code}")
        try:
            result = {"status_code": resp.status_code, "body": resp.json()}
        except Exception:
            result = {"status_code": resp.status_code, "body": resp.text[:5000]}

        return {"success": resp.status_code < 400, "result": result, "error": None}
    except Exception as e:
        logger.error(f"http_request failed: {e}")
        return {"success": False, "result": None, "error": str(e)}
