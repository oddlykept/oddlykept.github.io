"""One-step Meta / Instagram Graph API authentication setup for Oddly Kept.

Usage:
  python3 scripts/setup_ig_auth.py --token <SHORT_OR_LONG_TOKEN> [--app-id <ID> --app-secret <SECRET>]

1. If --app-id and --app-secret are provided, exchanges a 1-hour Graph Explorer token
   for a 60-day long-lived token.
2. Resolves your connected Facebook Page & Instagram Business Account ID automatically.
3. Writes INSTAGRAM_ACCESS_TOKEN and INSTAGRAM_ACCOUNT_ID directly into:
   - ~/.gemini/config/mcp_config.json (for the @mcpware/instagram-mcp MCP server)
   - .env.ig (gitignored local file for scripts/publish_instagram.py)
"""

from __future__ import annotations

import argparse
import json
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MCP_CONFIG = Path.home() / ".gemini" / "config" / "mcp_config.json"
ENV_FILE = ROOT / ".env.ig"
API_VER = "v22.0"


def api_get(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--token", required=True, help="Meta User Access Token from Graph API Explorer")
    parser.add_argument("--app-id", default="", help="Optional Meta App ID for 60-day token exchange")
    parser.add_argument("--app-secret", default="", help="Optional Meta App Secret for 60-day token exchange")
    args = parser.parse_args()

    token = args.token.strip()
    if args.app_id and args.app_secret:
        qs = urllib.parse.urlencode({
            "grant_type": "fb_exchange_token",
            "client_id": args.app_id.strip(),
            "client_secret": args.app_secret.strip(),
            "fb_exchange_token": token,
        })
        res = api_get(f"https://graph.facebook.com/{API_VER}/oauth/access_token?{qs}")
        token = res["access_token"]
        print(f"Exchanged for 60-day token (expires_in={res.get('expires_in', 'unknown')}s).")

    pages = api_get(
        f"https://graph.facebook.com/{API_VER}/me/accounts?"
        + urllib.parse.urlencode({"fields": "id,name,instagram_business_account{id,username}", "access_token": token})
    )
    ig_id = None
    ig_user = None
    for page in pages.get("data", []):
        iba = page.get("instagram_business_account")
        if iba and iba.get("id"):
            ig_id = iba["id"]
            ig_user = iba.get("username", "connected")
            print(f"Found Facebook Page '{page.get('name')}' -> Instagram @{ig_user} (ID: {ig_id})")
            break

    if not ig_id:
        raise SystemExit(
            "No instagram_business_account found on /me/accounts. Ensure @oddlykept is Business/Creator, "
            "linked to a Facebook Page, and token has instagram_basic + pages_show_list."
        )

    ENV_FILE.write_text(
        f"INSTAGRAM_ACCESS_TOKEN={token}\nINSTAGRAM_ACCOUNT_ID={ig_id}\nINSTAGRAM_API_VERSION={API_VER}\n",
        encoding="utf-8",
    )
    print(f"Saved local env -> {ENV_FILE}")

    if MCP_CONFIG.exists():
        cfg = json.loads(MCP_CONFIG.read_text(encoding="utf-8"))
        ig_srv = cfg.setdefault("mcpServers", {}).setdefault("instagram", {})
        ig_srv.setdefault("env", {})
        ig_srv["env"]["INSTAGRAM_ACCESS_TOKEN"] = token
        ig_srv["env"]["INSTAGRAM_ACCOUNT_ID"] = ig_id
        ig_srv["env"]["INSTAGRAM_API_VERSION"] = API_VER
        MCP_CONFIG.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
        print(f"Updated MCP config -> {MCP_CONFIG}")


if __name__ == "__main__":
    main()
