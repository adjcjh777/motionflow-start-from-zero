from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path


WORKSPACE = Path(__file__).resolve().parents[1]
CONFIG_PATH = WORKSPACE / "tmp" / "zotero_candidates.json"
DOWNLOAD_MANIFEST_PATH = WORKSPACE / "tmp" / "pdfs" / "candidate_downloads" / "download_manifest.json"
PREPARED_PATH = WORKSPACE / "tmp" / "zotero_prepared_import.json"
AUDIT_PATH = WORKSPACE / "output" / "motionflow-zotero-import-audit-2026-08-26.json"

ZOTERO_DB = Path(r"F:\ZOTERO\zotero.sqlite")
ZOTERO_STORAGE = Path(r"F:\ZOTERO\storage")
COLLECTION_ID = 1
COLLECTION_KEY = "HIPIKKD4"
COLLECTION_NAME = "Motionflow"
CONNECTOR_TARGET = "C1"
CONNECTOR_HOST = "127.0.0.1"
CONNECTOR_PORT = 23119
CONNECTOR_HEADERS = {
    "Content-Type": "application/json",
    "X-Zotero-Connector-API-Version": "3",
    "Zotero-Allowed-Request": "true",
}


def normalize(value: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (value or "").lower()).strip()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch_arxiv(ids: list[str]) -> dict[str, dict]:
    query = urllib.parse.urlencode({"id_list": ",".join(ids), "max_results": len(ids)})
    request = urllib.request.Request(
        "https://export.arxiv.org/api/query?" + query,
        headers={"User-Agent": "MotionFlowLiterature/1.0 (local Zotero curation)"},
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        payload = response.read()

    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "arxiv": "http://arxiv.org/schemas/atom",
    }
    entries: dict[str, dict] = {}
    root = ET.fromstring(payload)
    for entry in root.findall("atom:entry", ns):
        arxiv_id = (
            entry.findtext("atom:id", default="", namespaces=ns)
            .rsplit("/", 1)[-1]
            .split("v", 1)[0]
        )
        entries[arxiv_id] = {
            "title": " ".join(entry.findtext("atom:title", default="", namespaces=ns).split()),
            "abstract": " ".join(entry.findtext("atom:summary", default="", namespaces=ns).split()),
            "published": entry.findtext("atom:published", default="", namespaces=ns),
            "updated": entry.findtext("atom:updated", default="", namespaces=ns),
            "authors": [
                author.findtext("atom:name", default="", namespaces=ns)
                for author in entry.findall("atom:author", ns)
            ],
            "categories": [node.attrib.get("term", "") for node in entry.findall("atom:category", ns)],
        }
    missing = sorted(set(ids) - set(entries))
    if missing:
        raise RuntimeError(f"arXiv metadata missing for {missing}")
    return entries


def split_author(name: str) -> dict[str, str]:
    parts = name.strip().split()
    if len(parts) < 2:
        return {"creatorType": "author", "name": name.strip()}
    return {
        "creatorType": "author",
        "firstName": " ".join(parts[:-1]),
        "lastName": parts[-1],
    }


def build_prepared() -> list[dict]:
    configs = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    downloads = {
        row["slug"]: row
        for row in json.loads(DOWNLOAD_MANIFEST_PATH.read_text(encoding="utf-8"))
    }
    arxiv = fetch_arxiv([row["arxiv"] for row in configs])
    access_date = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    prepared = []
    for config in configs:
        slug = config["slug"]
        meta = arxiv[config["arxiv"]]
        download = downloads.get(slug)
        if not download or download.get("error"):
            raise RuntimeError(f"Missing verified PDF download for {slug}")
        pdf_path = Path(download["path"])
        if not pdf_path.exists() or pdf_path.read_bytes()[:5] != b"%PDF-":
            raise RuntimeError(f"Invalid PDF for {slug}: {pdf_path}")
        if sha256_file(pdf_path) != download["sha256"]:
            raise RuntimeError(f"PDF hash drift for {slug}")

        title_similarity = SequenceMatcher(
            None, normalize(config["title"]), normalize(meta["title"])
        ).ratio()
        if title_similarity < 0.92:
            raise RuntimeError(
                f"Title mismatch for {slug}: {config['title']!r} vs {meta['title']!r}"
            )

        item = {
            "itemType": config["itemType"],
            "title": config["title"],
            "creators": [split_author(name) for name in meta["authors"]],
            "abstractNote": meta["abstract"],
            "date": config["date"],
            "url": config["url"],
            "accessDate": access_date,
            "libraryCatalog": config["libraryCatalog"],
            "language": "en",
            "extra": f"arXiv:{config['arxiv']} [{config['primaryCategory']}]",
        }
        for field in ("shortTitle", "DOI"):
            if config.get(field):
                item[field] = config[field]

        if config["itemType"] == "conferencePaper":
            for field in (
                "conferenceName",
                "proceedingsTitle",
                "pages",
                "publisher",
                "volume",
            ):
                if config.get(field):
                    item[field] = config[field]
        elif config["itemType"] == "journalArticle":
            for field in ("publicationTitle", "volume", "issue", "pages"):
                if config.get(field):
                    item[field] = config[field]
        elif config["itemType"] == "preprint":
            for field in ("repository", "archiveID"):
                if config.get(field):
                    item[field] = config[field]
        else:
            raise RuntimeError(f"Unsupported item type for {slug}: {config['itemType']}")

        prepared.append(
            {
                "slug": slug,
                "arxiv": config["arxiv"],
                "cluster": config["cluster"],
                "sourceSeeds": config["sourceSeeds"],
                "zoteroItem": item,
                "pdf": {
                    "path": str(pdf_path),
                    "url": download["url"],
                    "bytes": download["bytes"],
                    "pages": download["pages"],
                    "sha256": download["sha256"],
                    "title": "Preprint PDF"
                    if config["itemType"] == "preprint"
                    else "Full Text PDF",
                },
                "arxivMetadata": {
                    "title": meta["title"],
                    "published": meta["published"],
                    "updated": meta["updated"],
                    "authors": meta["authors"],
                    "categories": meta["categories"],
                },
            }
        )

    PREPARED_PATH.write_text(
        json.dumps(prepared, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return prepared


def open_db() -> sqlite3.Connection:
    connection = sqlite3.connect(
        "file:F:/ZOTERO/zotero.sqlite?mode=ro&immutable=1", uri=True
    )
    connection.row_factory = sqlite3.Row
    return connection


def field_map(connection: sqlite3.Connection, item_id: int) -> dict[str, str]:
    rows = connection.execute(
        """
        SELECT f.fieldName, v.value
        FROM itemData d
        JOIN fields f ON f.fieldID=d.fieldID
        JOIN itemDataValues v ON v.valueID=d.valueID
        WHERE d.itemID=?
        """,
        (item_id,),
    )
    return {row["fieldName"]: row["value"] for row in rows}


def top_level_records(connection: sqlite3.Connection) -> list[dict]:
    rows = connection.execute(
        """
        SELECT i.itemID, i.key, it.typeName,
               CASE WHEN di.itemID IS NULL THEN 0 ELSE 1 END AS deleted
        FROM items i
        JOIN itemTypes it ON it.itemTypeID=i.itemTypeID
        LEFT JOIN deletedItems di ON di.itemID=i.itemID
        WHERE it.typeName NOT IN ('attachment','note','annotation')
        """
    )
    output = []
    for row in rows:
        record = dict(row)
        record["fields"] = field_map(connection, row["itemID"])
        output.append(record)
    return output


def candidate_hits(prepared: list[dict]) -> dict[str, list[dict]]:
    with open_db() as connection:
        records = top_level_records(connection)
    hits: dict[str, list[dict]] = {}
    for candidate in prepared:
        item = candidate["zoteroItem"]
        arxiv_id = candidate["arxiv"]
        doi = normalize(item.get("DOI"))
        matches = []
        for record in records:
            if record["deleted"]:
                continue
            fields = record["fields"]
            record_extra = " ".join(
                [fields.get("extra", ""), fields.get("archiveID", "")]
            )
            by_arxiv = arxiv_id in record_extra
            by_doi = bool(doi) and doi == normalize(fields.get("DOI"))
            by_title = normalize(item["title"]) == normalize(fields.get("title"))
            if by_arxiv or by_doi or by_title:
                matches.append(
                    {
                        "itemID": record["itemID"],
                        "key": record["key"],
                        "typeName": record["typeName"],
                        "title": fields.get("title"),
                        "DOI": fields.get("DOI"),
                        "extra": fields.get("extra"),
                        "archiveID": fields.get("archiveID"),
                        "matchedBy": {
                            "arxiv": by_arxiv,
                            "doi": by_doi,
                            "title": by_title,
                        },
                    }
                )
        hits[candidate["slug"]] = matches
    return hits


def connector_json(endpoint: str, payload: dict, timeout: int = 60) -> tuple[int, str]:
    request = urllib.request.Request(
        f"http://{CONNECTOR_HOST}:{CONNECTOR_PORT}/connector/{endpoint}",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=CONNECTOR_HEADERS,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8", "replace")


def connector_attachment(pdf: dict, session_id: str, connector_item_id: str) -> tuple[int, str]:
    data = Path(pdf["path"]).read_bytes()
    metadata = json.dumps(
        {
            "sessionID": session_id,
            "parentItemID": connector_item_id,
            "title": pdf["title"],
            "url": pdf["url"],
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    headers = {
        "Content-Type": "application/pdf",
        "Content-Length": str(len(data)),
        "X-Metadata": metadata,
        "X-Zotero-Connector-API-Version": "3",
        "Zotero-Allowed-Request": "true",
    }
    connection = http.client.HTTPConnection(CONNECTOR_HOST, CONNECTOR_PORT, timeout=180)
    try:
        connection.request("POST", "/connector/saveAttachment", body=data, headers=headers)
        response = connection.getresponse()
        return response.status, response.read().decode("utf-8", "replace")
    finally:
        connection.close()


def validate_target() -> dict:
    status, body = connector_json("getSelectedCollection", {})
    if status != 200:
        raise RuntimeError(f"getSelectedCollection HTTP {status}: {body[:300]}")
    selected = json.loads(body)
    if selected.get("id") != COLLECTION_ID or selected.get("name") != COLLECTION_NAME:
        raise RuntimeError(
            "Zotero save target changed; expected Motionflow/C1, got "
            f"{selected.get('name')!r}/C{selected.get('id')}"
        )
    return selected


def validate_collection_schema() -> dict:
    with open_db() as connection:
        row = connection.execute(
            "SELECT collectionID, collectionName, key FROM collections WHERE collectionID=?",
            (COLLECTION_ID,),
        ).fetchone()
    if not row:
        raise RuntimeError("Motionflow collection is missing")
    result = dict(row)
    if result["collectionName"] != COLLECTION_NAME or result["key"] != COLLECTION_KEY:
        raise RuntimeError(f"Motionflow collection identity drift: {result}")
    return result


def import_all(prepared: list[dict]) -> dict:
    selected = validate_target()
    collection = validate_collection_schema()
    pre_hits = candidate_hits(prepared)
    duplicates = {slug: rows for slug, rows in pre_hits.items() if rows}
    if duplicates:
        raise RuntimeError(
            "Duplicate gate failed before import:\n"
            + json.dumps(duplicates, ensure_ascii=False, indent=2)
        )

    session_id = f"motionflow-foundation-{uuid.uuid4().hex}"
    connector_ids = {
        row["slug"]: f"mf-{row['slug']}-{uuid.uuid4().hex}" for row in prepared
    }
    items = []
    for row in prepared:
        item = dict(row["zoteroItem"])
        item["id"] = connector_ids[row["slug"]]
        item["tags"] = []
        items.append(item)

    status, body = connector_json(
        "saveItems",
        {
            "items": items,
            "uri": "https://arxiv.org/",
            "sessionID": session_id,
        },
        timeout=180,
    )
    if status != 201:
        raise RuntimeError(f"saveItems HTTP {status}: {body[:500]}")

    status, body = connector_json(
        "updateSession",
        {"sessionID": session_id, "target": CONNECTOR_TARGET, "tags": []},
    )
    if status != 200:
        raise RuntimeError(f"updateSession HTTP {status}: {body[:500]}")

    attachment_results = []
    for index, row in enumerate(prepared, 1):
        last_status = 0
        last_body = ""
        for attempt in range(1, 4):
            last_status, last_body = connector_attachment(
                row["pdf"], session_id, connector_ids[row["slug"]]
            )
            if last_status == 201:
                break
            time.sleep(attempt * 2)
        result = {
            "slug": row["slug"],
            "status": last_status,
            "response": last_body,
            "attempts": attempt,
        }
        attachment_results.append(result)
        print(
            json.dumps(
                {
                    "attachment": f"{index}/{len(prepared)}",
                    "slug": row["slug"],
                    "status": last_status,
                    "attempts": attempt,
                },
                ensure_ascii=False,
            ),
            flush=True,
        )
        if last_status != 201:
            raise RuntimeError(
                f"saveAttachment failed for {row['slug']}: HTTP {last_status} {last_body[:500]}"
            )

    return {
        "sessionID": session_id,
        "connectorItemIDs": connector_ids,
        "selectedCollection": selected,
        "collection": collection,
        "attachments": attachment_results,
    }


def verify_one(connection: sqlite3.Connection, candidate: dict) -> dict:
    item = candidate["zoteroItem"]
    arxiv_id = candidate["arxiv"]
    rows = []
    for record in top_level_records(connection):
        if record["deleted"]:
            continue
        fields = record["fields"]
        record_extra = " ".join([fields.get("extra", ""), fields.get("archiveID", "")])
        if (
            arxiv_id in record_extra
            or normalize(item["title"]) == normalize(fields.get("title"))
            or (
                item.get("DOI")
                and normalize(item["DOI"]) == normalize(fields.get("DOI"))
            )
        ):
            rows.append(record)
    if len(rows) != 1:
        return {
            "slug": candidate["slug"],
            "ok": False,
            "error": f"expected one active parent item, found {len(rows)}",
            "matches": rows,
        }

    parent = rows[0]
    membership = connection.execute(
        "SELECT 1 FROM collectionItems WHERE collectionID=? AND itemID=?",
        (COLLECTION_ID, parent["itemID"]),
    ).fetchone()
    creator_count = connection.execute(
        "SELECT COUNT(*) FROM itemCreators WHERE itemID=?", (parent["itemID"],)
    ).fetchone()[0]
    attachments = []
    for row in connection.execute(
        """
        SELECT a.itemID, a.key, ia.contentType, ia.path, ia.linkMode
        FROM itemAttachments ia
        JOIN items a ON a.itemID=ia.itemID
        LEFT JOIN deletedItems di ON di.itemID=a.itemID
        WHERE ia.parentItemID=? AND ia.contentType='application/pdf' AND di.itemID IS NULL
        ORDER BY a.itemID
        """,
        (parent["itemID"],),
    ):
        attachment = dict(row)
        path_value = attachment.get("path") or ""
        resolved = None
        if path_value.startswith("storage:"):
            resolved = ZOTERO_STORAGE / attachment["key"] / path_value[len("storage:") :]
        attachment["resolvedPath"] = str(resolved) if resolved else None
        attachment["exists"] = bool(resolved and resolved.exists())
        if resolved and resolved.exists():
            attachment["bytes"] = resolved.stat().st_size
            attachment["sha256"] = sha256_file(resolved)
            attachment["pdfMagic"] = resolved.read_bytes()[:5].decode("ascii", "replace")
        attachments.append(attachment)

    expected_hash = candidate["pdf"]["sha256"]
    matching_pdfs = [
        row
        for row in attachments
        if row.get("exists")
        and row.get("sha256") == expected_hash
        and row.get("pdfMagic") == "%PDF-"
    ]
    field_checks = {}
    for field_name, expected_value in item.items():
        if field_name in {"itemType", "creators", "accessDate"}:
            continue
        stored_value = parent["fields"].get(field_name)
        if field_name == "date":
            field_checks[field_name] = bool(stored_value) and stored_value.startswith(
                expected_value
            )
        elif field_name in {"title", "DOI"}:
            field_checks[field_name] = normalize(stored_value) == normalize(expected_value)
        else:
            field_checks[field_name] = stored_value == expected_value

    metadata_checks = {
        "itemType": parent["typeName"] == item["itemType"],
        "title": normalize(parent["fields"].get("title")) == normalize(item["title"]),
        "DOI": not item.get("DOI")
        or normalize(parent["fields"].get("DOI")) == normalize(item["DOI"]),
        "arxiv": arxiv_id
        in " ".join(
            [
                parent["fields"].get("extra", ""),
                parent["fields"].get("archiveID", ""),
            ]
        ),
        "authors": creator_count == len(item["creators"]),
        "allExpectedFields": all(field_checks.values()),
    }
    ok = bool(membership) and all(metadata_checks.values()) and len(matching_pdfs) == 1
    return {
        "slug": candidate["slug"],
        "ok": ok,
        "itemID": parent["itemID"],
        "itemKey": parent["key"],
        "itemType": parent["typeName"],
        "title": parent["fields"].get("title"),
        "DOI": parent["fields"].get("DOI"),
        "extra": parent["fields"].get("extra"),
        "archiveID": parent["fields"].get("archiveID"),
        "inMotionflow": bool(membership),
        "creatorCount": creator_count,
        "expectedCreatorCount": len(item["creators"]),
        "metadataChecks": metadata_checks,
        "fieldChecks": field_checks,
        "attachments": attachments,
        "matchingPDFCount": len(matching_pdfs),
        "expectedPDF": candidate["pdf"],
    }


def verify_all(prepared: list[dict], import_receipt: dict | None) -> dict:
    deadline = time.time() + 30
    results = []
    while True:
        with open_db() as connection:
            results = [verify_one(connection, candidate) for candidate in prepared]
        if all(row.get("ok") for row in results) or time.time() >= deadline:
            break
        time.sleep(1)

    with open_db() as connection:
        active_collection_count = connection.execute(
            """
            SELECT COUNT(*)
            FROM collectionItems ci
            JOIN items i ON i.itemID=ci.itemID
            LEFT JOIN deletedItems di ON di.itemID=i.itemID
            WHERE ci.collectionID=? AND di.itemID IS NULL
            """,
            (COLLECTION_ID,),
        ).fetchone()[0]

    audit = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "target": {
            "dataDirectory": str(ZOTERO_DB.parent),
            "collectionID": COLLECTION_ID,
            "collectionKey": COLLECTION_KEY,
            "collectionName": COLLECTION_NAME,
            "connectorTarget": CONNECTOR_TARGET,
        },
        "expectedCandidates": len(prepared),
        "verifiedCandidates": sum(bool(row.get("ok")) for row in results),
        "allVerified": all(row.get("ok") for row in results),
        "activeTopLevelItemsInMotionflow": active_collection_count,
        "importReceipt": import_receipt,
        "items": results,
    }
    AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
    AUDIT_PATH.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    return audit


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--commit",
        action="store_true",
        help="Create the deduplicated items and upload their verified PDFs through Zotero Connector.",
    )
    args = parser.parse_args()

    if not ZOTERO_DB.exists():
        raise RuntimeError(f"Zotero database not found: {ZOTERO_DB}")
    prepared = build_prepared()
    validate_collection_schema()
    hits = candidate_hits(prepared)

    if not args.commit:
        print(
            json.dumps(
                {
                    "mode": "dry-run",
                    "prepared": len(prepared),
                    "preparedManifest": str(PREPARED_PATH),
                    "existingHits": hits,
                    "duplicates": sum(bool(rows) for rows in hits.values()),
                    "totalPDFBytes": sum(row["pdf"]["bytes"] for row in prepared),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    receipt = import_all(prepared)
    audit = verify_all(prepared, receipt)
    print(
        json.dumps(
            {
                "mode": "commit",
                "auditPath": str(AUDIT_PATH),
                "expected": audit["expectedCandidates"],
                "verified": audit["verifiedCandidates"],
                "allVerified": audit["allVerified"],
                "activeTopLevelItemsInMotionflow": audit[
                    "activeTopLevelItemsInMotionflow"
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if audit["allVerified"] else 3


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
