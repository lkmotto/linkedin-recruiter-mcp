import mimetypes
import os
from pathlib import Path
from urllib.parse import quote

import httpx
from fastmcp import FastMCP


API_BASE_URL = "https://api.linkedin.com"
LINKEDIN_VERSION = "202505"

mcp = FastMCP("linkedin-recruiter-mcp")


def _get_credentials() -> tuple[str, str]:
    access_token = os.getenv("LINKEDIN_ACCESS_TOKEN")
    person_urn = os.getenv("LINKEDIN_PERSON_URN")
    if not access_token:
        raise RuntimeError("Missing LINKEDIN_ACCESS_TOKEN")
    if not person_urn:
        raise RuntimeError("Missing LINKEDIN_PERSON_URN")
    if not person_urn.startswith("urn:li:person:"):
        raise RuntimeError("LINKEDIN_PERSON_URN must match format urn:li:person:XXXX")
    return access_token, person_urn


def _json_headers(access_token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {access_token}",
        "X-Restli-Protocol-Version": "2.0.0",
        "LinkedIn-Version": LINKEDIN_VERSION,
        "Content-Type": "application/json",
    }


async def _linkedin_request(
    method: str, url: str, access_token: str, **kwargs
) -> httpx.Response:
    headers = kwargs.pop("headers", {})
    merged_headers = {**_json_headers(access_token), **headers}
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.request(method, url, headers=merged_headers, **kwargs)
    if response.status_code >= 400:
        raise RuntimeError(
            f"LinkedIn API error {response.status_code}: {response.text.strip()}"
        )
    return response


def _post_result(response: httpx.Response) -> dict:
    try:
        body = response.json()
    except ValueError:
        body = {}
    return {
        "status_code": response.status_code,
        "post_urn": response.headers.get("x-restli-id") or body.get("id"),
        "response": body,
    }


def _ugc_payload_base(text: str, visibility: str) -> dict:
    _, person_urn = _get_credentials()
    return {
        "author": person_urn,
        "lifecycleState": "PUBLISHED",
        "visibility": {
            "com.linkedin.ugc.MemberNetworkVisibility": visibility,
        },
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {"text": text},
            }
        },
    }


@mcp.tool()
async def get_profile() -> dict:
    access_token, _ = _get_credentials()
    response = await _linkedin_request(
        "GET", f"{API_BASE_URL}/v2/userinfo", access_token
    )
    return response.json()


@mcp.tool()
async def create_post(text: str, visibility: str = "PUBLIC") -> dict:
    access_token, _ = _get_credentials()
    payload = _ugc_payload_base(text=text, visibility=visibility)
    payload["specificContent"]["com.linkedin.ugc.ShareContent"][
        "shareMediaCategory"
    ] = "NONE"
    response = await _linkedin_request(
        "POST", f"{API_BASE_URL}/v2/ugcPosts", access_token, json=payload
    )
    return _post_result(response)


@mcp.tool()
async def create_article_post(
    text: str,
    article_url: str,
    title: str,
    description: str = "",
    visibility: str = "PUBLIC",
) -> dict:
    access_token, _ = _get_credentials()
    media_entry = {
        "status": "READY",
        "originalUrl": article_url,
        "title": {"text": title},
    }
    if description:
        media_entry["description"] = {"text": description}

    payload = _ugc_payload_base(text=text, visibility=visibility)
    share_content = payload["specificContent"]["com.linkedin.ugc.ShareContent"]
    share_content["shareMediaCategory"] = "ARTICLE"
    share_content["media"] = [media_entry]

    response = await _linkedin_request(
        "POST", f"{API_BASE_URL}/v2/ugcPosts", access_token, json=payload
    )
    return _post_result(response)


@mcp.tool()
async def create_image_post(
    text: str,
    asset_urn: str,
    alt_text: str = "",
    visibility: str = "PUBLIC",
) -> dict:
    access_token, _ = _get_credentials()
    media_entry = {
        "status": "READY",
        "media": asset_urn,
    }
    if alt_text:
        media_entry["altText"] = alt_text

    payload = _ugc_payload_base(text=text, visibility=visibility)
    share_content = payload["specificContent"]["com.linkedin.ugc.ShareContent"]
    share_content["shareMediaCategory"] = "IMAGE"
    share_content["media"] = [media_entry]

    response = await _linkedin_request(
        "POST", f"{API_BASE_URL}/v2/ugcPosts", access_token, json=payload
    )
    return _post_result(response)


@mcp.tool()
async def upload_image(image_path: str) -> str:
    access_token, person_urn = _get_credentials()
    register_payload = {
        "registerUploadRequest": {
            "owner": person_urn,
            "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
            "serviceRelationships": [
                {
                    "relationshipType": "OWNER",
                    "identifier": "urn:li:userGeneratedContent",
                }
            ],
            "supportedUploadMechanism": ["SYNCHRONOUS_UPLOAD"],
        }
    }

    register_response = await _linkedin_request(
        "POST",
        f"{API_BASE_URL}/v2/assets?action=registerUpload",
        access_token,
        json=register_payload,
    )
    register_body = register_response.json()
    upload_url = register_body.get("value", {}).get("uploadUrl")
    asset_urn = register_body.get("value", {}).get("asset")
    if not upload_url or not asset_urn:
        raise RuntimeError(f"Unexpected registerUpload response: {register_body}")

    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")
    file_bytes = path.read_bytes()
    content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"

    upload_headers = {
        "Authorization": f"Bearer {access_token}",
        "X-Restli-Protocol-Version": "2.0.0",
        "LinkedIn-Version": LINKEDIN_VERSION,
        "Content-Type": content_type,
    }
    async with httpx.AsyncClient(timeout=120.0) as client:
        upload_response = await client.put(
            upload_url, headers=upload_headers, content=file_bytes
        )
    if upload_response.status_code >= 400:
        raise RuntimeError(
            f"Image upload failed {upload_response.status_code}: {upload_response.text.strip()}"
        )
    return asset_urn


@mcp.tool()
async def delete_post(post_urn: str) -> dict:
    access_token, _ = _get_credentials()
    encoded_urn = quote(post_urn, safe="")
    response = await _linkedin_request(
        "DELETE", f"{API_BASE_URL}/v2/ugcPosts/{encoded_urn}", access_token
    )
    return {
        "status_code": response.status_code,
        "deleted_post_urn": post_urn,
    }


@mcp.tool()
async def list_my_posts(count: int = 10) -> dict:
    access_token, person_urn = _get_credentials()
    response = await _linkedin_request(
        "GET",
        f"{API_BASE_URL}/v2/ugcPosts",
        access_token,
        params={
            "q": "authors",
            "authors": f"List({person_urn})",
            "count": count,
        },
    )
    return response.json()


if __name__ == "__main__":
    transport = os.getenv("MCP_TRANSPORT", "stdio").strip().lower()
    if transport == "streamable-http":
        mcp.run(
            transport="streamable-http",
            host="0.0.0.0",
            port=int(os.getenv("PORT", "8080")),
        )
    else:
        mcp.run()
