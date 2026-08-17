#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime
import json
import os
from pathlib import Path
from urllib.parse import quote

import requests

BASE_URLS = {
    "sandbox": "https://sandbox.zenodo.org",
    "zenodo": "https://zenodo.org",
}


class ZenodoClient:
    def __init__(self, base_url: str, token: str):
        self.base_url = base_url.rstrip("/")
        self.token = token

    def request(self, method: str, url_or_path: str, **kwargs):
        params = kwargs.pop("params", {})
        params["access_token"] = self.token

        if url_or_path.startswith(("http://", "https://")):
            url = url_or_path
        else:
            url = f"{self.base_url}{url_or_path}"

        response = requests.request(method, url, params=params, **kwargs)

        if not response.ok:
            raise SystemExit(f"{method} {url} failed with {response.status_code}:\n{response.text}")

        if response.text:
            return response.json()

        return None


def get_token(repository: str) -> str:
    if repository == "sandbox":
        token = os.environ.get("ZENODO_SANDBOX_TOKEN") or os.environ.get("ZENODO_TOKEN")
        expected = "ZENODO_SANDBOX_TOKEN or ZENODO_TOKEN"
    else:
        token = os.environ.get("ZENODO_TOKEN")
        expected = "ZENODO_TOKEN"

    if not token:
        raise SystemExit(f"Missing Zenodo token. Please set {expected}.")

    return token


def has_wildcard(path: str) -> bool:
    return any(char in path for char in "*?[")


def expand_path_argument(argument: str) -> list[Path]:
    if has_wildcard(argument):
        path = Path(argument)

        if path.is_absolute():
            raise SystemExit(f"Absolute wildcard patterns are not supported: {argument}")

        matches = sorted(Path(".").glob(argument))
        files = [match for match in matches if match.is_file()]

        if not files:
            raise SystemExit(f"No files matched: {argument}")

        return files

    path = Path(argument)

    if not path.is_file():
        raise SystemExit(f"Not a file: {path}")

    return [path]


def collect_files(arguments: list[str]) -> list[Path]:
    files: list[Path] = []

    for argument in arguments:
        files.extend(expand_path_argument(argument))

    filenames = [path.name for path in files]
    duplicates = sorted({filename for filename in filenames if filenames.count(filename) > 1})

    if duplicates:
        raise SystemExit(
            "Duplicate filenames would collide in the Zenodo bucket:\n"
            + "\n".join(f"  - {name}" for name in duplicates)
        )

    return files


def resolve_latest_record_id(client: ZenodoClient, record_id: str) -> str:
    record = client.request("GET", f"/api/records/{record_id}")

    if not record:
        raise SystemExit(f"Record not found: {record_id}")

    latest_url = record.get("links", {}).get("latest_html")

    if latest_url:
        return latest_url.rstrip("/").split("/")[-2]

    return record_id


def create_draft(client: ZenodoClient, record_id: str | None = None):
    if record_id:
        latest_record_id = resolve_latest_record_id(client, record_id)

        result = client.request(
            "POST",
            f"/api/deposit/depositions/{latest_record_id}/actions/newversion",
        )

        if not result:
            raise SystemExit(f"Failed to create new version draft for record {record_id}")

        latest_draft_url = result["links"]["latest_draft"]
        return client.request("GET", latest_draft_url)

    return client.request("POST", "/api/deposit/depositions", json={})


def clear_existing_files(client: ZenodoClient, draft):
    for file_info in draft.get("files", []):
        client.request("DELETE", file_info["links"]["self"])


def upload_files(client: ZenodoClient, draft, files: list[Path]):
    bucket_url = draft["links"]["bucket"]

    for file_path in files:
        upload_url = f"{bucket_url}/{quote(file_path.name)}"

        print(f"Uploading {file_path} as {file_path.name} ...")

        with file_path.open("rb") as fp:
            client.request("PUT", upload_url, data=fp)


def update_metadata(
    client: ZenodoClient,
    draft,
    metadata_file: Path,
    version: str | None = None,
):
    with metadata_file.open("r", encoding="utf-8") as f:
        metadata = json.load(f)

    metadata.setdefault("metadata", {})

    if version:
        if version.startswith("v"):
            version = version.replace("v", "")

        metadata["metadata"]["version"] = version

    metadata["metadata"].setdefault("publication_date", datetime.datetime.now(datetime.timezone.utc).date().isoformat())

    return client.request(
        "PUT",
        f"/api/deposit/depositions/{draft['id']}",
        json=metadata,
    )


def main():
    parser = argparse.ArgumentParser(description="Create or update a Zenodo deposition draft.")

    parser.add_argument(
        "--repository",
        choices=["sandbox", "zenodo"],
        default="sandbox",
        help="Target repository. Default: sandbox",
    )

    parser.add_argument(
        "--record-id",
        default=os.environ.get("ZENODO_RECORD_ID"),
        help=(
            "Existing Zenodo record ID. If given, a new version draft is created. "
            "Can also be provided via ZENODO_RECORD_ID."
        ),
    )

    parser.add_argument(
        "--metadata",
        required=True,
        type=Path,
        help="Path to Zenodo metadata JSON file, e.g. .zenodo.json",
    )

    parser.add_argument(
        "--version",
        default=os.environ.get("CI_COMMIT_TAG"),
        help=("Version string written to Zenodo metadata. Defaults to CI_COMMIT_TAG if available."),
    )

    parser.add_argument(
        "--clear-existing-files",
        action="store_true",
        help="Delete files already present in the draft before uploading new files.",
    )

    parser.add_argument(
        "files",
        nargs="+",
        help="Files to upload. Shell-expanded patterns like dist/* are fine.",
    )

    args = parser.parse_args()

    if not args.metadata.is_file():
        raise SystemExit(f"Metadata file does not exist: {args.metadata}")

    files = collect_files(args.files)

    token = get_token(args.repository)
    client = ZenodoClient(BASE_URLS[args.repository], token)

    print(f"Repository: {args.repository}")
    print(f"Base URL:    {client.base_url}")

    draft = create_draft(client, args.record_id)

    if not draft:
        raise SystemExit("Failed to create or retrieve draft.")

    print(f"Draft ID: {draft['id']}")

    if args.clear_existing_files:
        clear_existing_files(client, draft)

    upload_files(client, draft, files)

    draft = update_metadata(
        client,
        draft,
        metadata_file=args.metadata,
        version=args.version,
    )

    if not draft:
        raise SystemExit("Failed to update draft metadata.")

    print()
    print("Draft updated successfully.")
    print("Publication was not triggered.")
    print("Please review and publish manually in the Zenodo web interface.")

    html_url = draft.get("links", {}).get("html")
    if html_url:
        print(f"Draft URL: {html_url}")


if __name__ == "__main__":
    main()
