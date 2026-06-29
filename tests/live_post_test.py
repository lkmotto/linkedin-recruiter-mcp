import asyncio
import json
from pathlib import Path

from linkedin_mcp import create_post, delete_post, get_profile


POST_TEXT = "Testing my new LinkedIn Recruiter MCP integration. This post will be deleted in 60 seconds. 🤖"
STATE_FILE = Path(__file__).with_name(".live_post_state.json")


def _save_state(post_urn: str) -> None:
    STATE_FILE.write_text(json.dumps({"post_urn": post_urn}), encoding="utf-8")


def _load_state() -> str | None:
    if not STATE_FILE.exists():
        return None
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return None
    return data.get("post_urn")


def _clear_state() -> None:
    if STATE_FILE.exists():
        STATE_FILE.unlink()


async def _cleanup_previous_post() -> None:
    old_post_urn = _load_state()
    if not old_post_urn:
        return
    try:
        result = await delete_post(old_post_urn)
        print(
            f"Cleaned up previous pending post: {old_post_urn} (status={result.get('status_code')})"
        )
        _clear_state()
    except Exception as exc:
        print(
            f"Warning: failed to clean up previous pending post {old_post_urn}: {exc}"
        )


async def main() -> None:
    await _cleanup_previous_post()

    profile = await get_profile()
    sub = profile.get("sub", "")
    print(f"Profile check OK. sub={sub[:6]}...")

    post_result = await create_post(text=POST_TEXT)
    post_urn = post_result.get("post_urn")
    if not post_urn:
        raise RuntimeError(f"create_post did not return a post_urn: {post_result}")

    _save_state(post_urn)
    print(f"Created post_urn: {post_urn}")
    print("Sleeping 60 seconds before delete...")

    try:
        await asyncio.sleep(60)
        delete_result = await delete_post(post_urn)
        print(f"Delete status: {delete_result.get('status_code')} for {post_urn}")
    finally:
        _clear_state()

    print("Live post test completed.")


if __name__ == "__main__":
    asyncio.run(main())
