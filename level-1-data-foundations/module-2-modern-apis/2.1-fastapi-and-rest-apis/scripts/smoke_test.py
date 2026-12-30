"""Call every route of a RUNNING server and check each status code.

    python -m scripts.smoke_test
    python -m scripts.smoke_test --url http://127.0.0.1:8001

It makes one ticket and deletes it at the end. The keys come from .env.
"""

import argparse
import sys

import httpx

from app.config import settings

AGENT = {"X-API-Key": settings.agent_api_key.get_secret_value()}
ADMIN = {"X-API-Key": settings.admin_api_key.get_secret_value()}
TICKET = {
    "title": "Cannot log in",
    "description": "The login page shows a blank screen.",
    "customer_email": "customer@example.com",
    "priority": "high",
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Check every route of a running ticket API.")
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    url = parser.parse_args().url

    failures = 0

    def check(what: str, expected: int, method: str, path: str, **request) -> httpx.Response:
        nonlocal failures
        response = client.request(method, path, **request)
        passed = response.status_code == expected
        failures += not passed
        print(f"{'PASS' if passed else 'FAIL'}  {method:<7}{path:<24}{response.status_code}  {what}")
        return response

    with httpx.Client(base_url=url, timeout=10) as client:
        try:
            check("Server and database are up", 200, "GET", "/health")
        except httpx.TransportError as error:
            print(f"Cannot reach {url}. Is the server running? ({error})", file=sys.stderr)
            return 2

        check("No key", 401, "GET", "/tickets")
        check("Bad email", 422, "POST", "/tickets", headers=AGENT,
              json={**TICKET, "customer_email": "not-an-email"})
        created = check("Create", 201, "POST", "/tickets", headers=AGENT, json=TICKET)
        if created.status_code != 201:
            print("Stopped: no ticket to test with.", file=sys.stderr)
            return 1
        path = f"/tickets/{created.json()['id']}"

        check("List", 200, "GET", "/tickets?priority=high", headers=AGENT)
        check("Read one", 200, "GET", path, headers=AGENT)
        check("Close it", 200, "PATCH", path, headers=AGENT, json={"status": "closed"})
        check("Change a closed ticket", 409, "PATCH", path, headers=AGENT, json={"priority": "low"})
        check("Agent tries to delete", 403, "DELETE", path, headers=AGENT)
        check("Admin deletes", 204, "DELETE", path, headers=ADMIN)
        check("It is gone", 404, "GET", path, headers=AGENT)

    print("\nAll checks passed" if not failures else f"\n{failures} checks failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
