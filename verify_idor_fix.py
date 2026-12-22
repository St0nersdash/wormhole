import os
import sys
import requests


def run_verification() -> int:
    target_url = os.getenv(
        "SETTLE_TARGET_URL",
        "https://sandbox-app.settle.co/api/v1/profile/settings",
    )
    auth_token = os.getenv("SETTLE_TEST_TOKEN", "").strip()
    other_user_id = os.getenv("SETTLE_OTHER_USER_ID", "1043").strip()

    if not auth_token:
        print("[ERROR] Missing SETTLE_TEST_TOKEN environment variable.")
        return 2

    headers = {
        "Authorization": f"Bearer {auth_token}",
        "Accept": "application/json",
        "User-Agent": "Settle-IDOR-Regression-Check/1.0",
    }

    try:
        with requests.Session() as session:
            # 1. Baseline check: own profile without query override
            own_resp = session.get(target_url, headers=headers, timeout=10)
            own_resp.raise_for_status()
            own_data = own_resp.json().get("data", {})
            own_user_id = str(own_data.get("user_id", ""))
            own_email = own_data.get("email")

            # 2. IDOR check: supply another user's ID
            idor_resp = session.get(
                target_url,
                headers=headers,
                params={"user_id": other_user_id},
                timeout=10,
            )

        if idor_resp.status_code in (401, 403, 404):
            print(f"[PASS] Blocked unauthorized access (HTTP {idor_resp.status_code}).")
            return 0

        if idor_resp.status_code == 200:
            try:
                idor_data = idor_resp.json().get("data", {})
            except ValueError:
                print("[FAIL] 200 OK returned non-JSON response.")
                return 1

            returned_id = str(idor_data.get("user_id", ""))
            returned_email = idor_data.get("email")

            if returned_id == other_user_id or (
                own_email and returned_email and returned_email != own_email
            ):
                print("[FAIL] IDOR persists: returned another user's profile data.")
                return 1

            if own_user_id and returned_id and returned_id != own_user_id:
                print("[FAIL] Unexpected profile returned.")
                return 1

            print("[PASS] Ignored user_id query parameter and returned caller's profile.")
            return 0

        print(f"[WARN] Unexpected status code: {idor_resp.status_code}")
        return 1

    except requests.RequestException as exc:
        print(f"[ERROR] Request failed: {exc}")
        return 2


if __name__ == "__main__":
    sys.exit(run_verification())
