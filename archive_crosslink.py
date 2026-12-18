"""Archive crosslink support for The Guide.

Production consumes the version-controlled canonical snapshot. Pinecone is a
shared retrieval service, not a synchronization mechanism: visitor requests,
Render restarts, and scheduled runtime work must never enumerate or mirror the
full index. Full-corpus inventory remains offline tooling only for a deliberate,
approved corpus migration or targeted maintenance operation.
"""
from __future__ import annotations

import html
import json
import os
import re
import threading
import time
from collections import Counter
from typing import Any
from urllib.parse import quote
from urllib.request import Request as UrlRequest, urlopen

_PAGE_SIZE = 100
_MAX_VECTORS = 50000
_REFRESH_SECONDS = 31 * 24 * 60 * 60  # monthly safety interval
_MAX_ASSETS_PER_QUERY = 4
_STOPWORDS = {
    "about", "after", "again", "also", "among", "and", "are", "around",
    "because", "been", "before", "being", "between", "both", "but", "can",
    "could", "does", "from", "have", "into", "just", "more", "most", "not",
    "only", "other", "over", "same", "should", "some", "such", "than", "that",
    "their", "them", "then", "there", "these", "they", "this", "those", "through",
    "under", "very", "what", "when", "where", "which", "while", "with", "would",
    "your", "you", "the", "for", "was", "were", "will", "how", "why", "who",
    "does", "did", "its", "our", "out", "his", "her", "she", "him", "has",
}

_LOCK = threading.RLock()
_REFRESH_LOCK = threading.Lock()
_SNAPSHOT: dict[str, Any] | None = None
_LAST_REFRESH = 0.0
_LAST_ATTEMPT = 0.0
_RETRY_SECONDS = 60
_PINECONE_REQUEST_TIMEOUT = 15
_CROSSLINK_FETCH_TIMEOUT = 5
_PRIMARY_RENDER_SERVICE_ID = "srv-da98sm2jnfac73d2ki5g"
_INVENTORY_WALL_BUDGET_SECONDS = 600
_WP_REGISTRY_PAGE_SIZE = 100
_WP_REGISTRY_MAX_PAGES = 50
_WP_REGISTRY_TIMEOUT_SECONDS = 3.0
_WP_CONTENT_TIMEOUT_SECONDS = 2.0
_WP_SEARCH_TIMEOUT_SECONDS = 2.0
_MAX_WP_SEARCH_RESULTS = 20
_MAX_WP_SOURCE_ASSETS_PER_QUERY = 4
_WP_SOURCE_MAX_BYTES = 524288
_WP_REGISTRY_CACHE_TTL_SECONDS = 21600
_REFRESH_THREAD: threading.Thread | None = None
_SNAPSHOT_FILE_ENV = "ARCHIVE_CROSSLINK_SNAPSHOT_PATH"
_SNAPSHOT_GITHUB_RAW_URL = (
    "https://raw.githubusercontent.com/GeraldDaquila/living-archive-backend/"
    "main/archive_crosslink_snapshot.json"
)
_SNAPSHOT_MAX_BYTES = 8 * 1024 * 1024
_SNAPSHOT_SHA256_URL = "https://raw.githubusercontent.com/GeraldDaquila/living-archive-backend/main/archive_crosslink_snapshot.sha256"

_WP_CANONICAL_CACHE: dict[str, dict[str, str]] = {}
_WP_CANONICAL_CACHE_AT = 0.0


def _log(message: str) -> None:
    print(message, flush=True)


def _field(value: Any, key: str, default: Any = None) -> Any:
    if isinstance(value, dict):
        return value.get(key, default)
    getter = getattr(value, "get", None)
    if callable(getter):
        try:
            return getter(key, default)
        except Exception:
            pass
    return getattr(value, key, default)


def _text(value: Any, limit: int = 2400) -> str:
    if isinstance(value, (list, tuple, set)):
        value = " ".join(str(item) for item in value)
    if not isinstance(value, (str, int, float)):
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()[:limit]


def _tokens(value: Any) -> set[str]:
    words = re.findall(r"[a-z0-9][a-z0-9'-]{1,}", _text(value, 8000).casefold())
    return {word.strip("'-") for word in words if len(word) > 2 and word not in _STOPWORDS}


def _normalize_url(value: Any) -> str:
    url = _text(value, 1000).strip()
    if not re.match(r"^https://[^\s]+$", url, re.I):
        return ""
    return url.rstrip("/").casefold()


def _canonical_title_key(value: Any) -> str:
    normalized = html.unescape(re.sub(r"<[^>]*>", " ", _text(value, 300))).casefold()
    return re.sub(r"\W+", " ", normalized).strip()


def _load_wp_canonical_map() -> dict[str, dict[str, str]]:
    """Load a bounded public WordPress ID -> canonical URL/title registry.

    Only published posts and pages are included. WordPress numeric IDs are the
    canonical identity: title is retained for diagnostics, but a unique published
    ID is sufficient to recover its authoritative canonical URL.
    """
    global _WP_CANONICAL_CACHE, _WP_CANONICAL_CACHE_AT
    if str(os.getenv("RENDER", "")).casefold() != "true":
        return {}
    now = time.monotonic()
    if _WP_CANONICAL_CACHE and now - _WP_CANONICAL_CACHE_AT < _WP_REGISTRY_CACHE_TTL_SECONDS:
        return dict(_WP_CANONICAL_CACHE)

    registry: dict[str, dict[str, str]] = {}
    ambiguous_ids: set[str] = set()
    counts = {"posts": 0, "pages": 0}
    try:
        for post_type in ("posts", "pages"):
            page = 1
            while page <= _WP_REGISTRY_MAX_PAGES:
                endpoint = (
                    "https://geralddaquila.com/wp-json/wp/v2/"
                    f"{post_type}?per_page={_WP_REGISTRY_PAGE_SIZE}&page={page}&_fields=id,link,title"
                )
                request = UrlRequest(
                    endpoint,
                    headers={"Accept": "application/json", "User-Agent": "LivingArchiveGuide/1.0"},
                    method="GET",
                )
                with urlopen(request, timeout=_WP_REGISTRY_TIMEOUT_SECONDS) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                if not isinstance(payload, list):
                    raise RuntimeError(f"WordPress {post_type} registry response was not a list")
                counts[post_type] += len(payload)
                for item in payload:
                    if not isinstance(item, dict):
                        continue
                    wp_id = str(item.get("id") or "").strip()
                    title_obj = item.get("title")
                    title = title_obj.get("rendered") if isinstance(title_obj, dict) else title_obj
                    title_key = _canonical_title_key(title)
                    url = _normalize_url(item.get("link"))
                    if not wp_id.isdigit() or not title_key or not url:
                        continue
                    if not re.match(r"^https://geralddaquila\.com/\S+$", url, re.I):
                        continue
                    entry = {"url": url, "title_key": title_key}
                    existing = registry.get(wp_id)
                    if existing and existing != entry:
                        ambiguous_ids.add(wp_id)
                    else:
                        registry[wp_id] = entry
                if len(payload) < _WP_REGISTRY_PAGE_SIZE:
                    break
                page += 1
            if page > _WP_REGISTRY_MAX_PAGES:
                raise RuntimeError(f"WordPress {post_type} registry exceeded page limit")
    except Exception as exc:
        _log(f"USE archive meta-crosslink WordPress registry: status=unavailable, error={type(exc).__name__}")
        return {}

    for wp_id in ambiguous_ids:
        registry.pop(wp_id, None)
    _WP_CANONICAL_CACHE = dict(registry)
    _WP_CANONICAL_CACHE_AT = now
    _log(
        "USE archive meta-crosslink WordPress registry: status=complete, "
        f"posts={counts['posts']}, pages={counts['pages']}, "
        f"unique_ids={len(registry)}, ambiguous_ids={len(ambiguous_ids)}"
    )
    return dict(registry)


def _pinecone_call(method: Any, *, timeout: float = _PINECONE_REQUEST_TIMEOUT, **kwargs: Any) -> Any:
    """Apply bounded retries for transient Pinecone throttling."""
    import time
    delay = 2.0
    for attempt in range(6):
        try:
            try:
                return method(timeout=timeout, **kwargs)
            except TypeError as exc:
                if "timeout" not in str(exc):
                    raise
                return method(**kwargs)
        except Exception as exc:
            name = type(exc).__name__
            if name != "RateLimitError" or attempt == 5:
                raise
            _log(f"USE archive meta-crosslink inventory: status=retrying, attempt={attempt + 1}, delay_seconds={delay:g}, error={name}")
            time.sleep(delay)
            delay = min(delay * 2, 30.0)


def _namespace_specs(index: Any) -> tuple[list[tuple[str, int | None]], int | None, int]:
    stats = _pinecone_call(index.describe_index_stats)
    dimension = _field(stats, "dimension")
    if dimension is None or int(dimension) != 384:
        raise RuntimeError("Canonical Pinecone index must remain 384-dimensional")
    namespaces = _field(stats, "namespaces", {}) or {}
    total = _field(stats, "total_vector_count")
    specs: list[tuple[str, int | None]] = []
    if isinstance(namespaces, dict) and namespaces:
        for name, summary in namespaces.items():
            namespace = "" if str(name) == "__default__" else str(name)
            count = _field(summary, "vector_count")
            specs.append((namespace, int(count) if count is not None else None))
    else:
        specs.append(("", int(total) if total is not None else None))
    return specs, int(total) if total is not None else None, int(dimension)


def _list_page(index: Any, namespace: str, token: str | None):
    method = getattr(index, "list_paginated", None)
    if callable(method):
        return _pinecone_call(method, limit=_PAGE_SIZE, pagination_token=token, namespace=namespace)
    # Compatibility fallback for SDK versions exposing only the paginator.
    if token is None and callable(getattr(index, "list", None)):
        pages = _pinecone_call(index.list, limit=_PAGE_SIZE, namespace=namespace)
        return next(iter(pages), None)
    raise RuntimeError("Pinecone index does not expose paginated vector listing")


def _vector_ids(page: Any) -> list[str]:
    vectors = _field(page, "vectors", []) or []
    ids = []
    for item in vectors:
        value = _field(item, "id")
        if value:
            ids.append(str(value))
    return ids


def _next_token(page: Any) -> str | None:
    pagination = _field(page, "pagination")
    value = _field(pagination, "next")
    return str(value) if value else None


def _metadata_for(vector: Any) -> dict[str, Any]:
    metadata = _field(vector, "metadata", {})
    return dict(metadata) if isinstance(metadata, dict) else {}


def _eligible(metadata: dict[str, Any], core: Any) -> bool:
    access_check = getattr(core, "_use_corpus_access_eligible", None)
    archived_check = getattr(core, "_is_archived_canonical_resource", None)
    if callable(access_check) and not access_check(metadata):
        return False
    if callable(archived_check) and archived_check(metadata):
        return False
    return bool(metadata)


def build_inventory(index: Any, core: Any, *, max_vectors: int = _MAX_VECTORS) -> dict[str, Any]:
    """Exhaustively list and fetch vector metadata across all namespaces."""
    if index is None:
        raise RuntimeError("Canonical Pinecone index is unavailable")
    started = time.monotonic()
    stage = "describe_index_stats"
    _log("USE archive meta-crosslink inventory: status=starting, stage=describe_index_stats")
    try:
        specs, expected_total, dimension = _namespace_specs(index)
    except Exception as exc:
        _log(f"USE archive meta-crosslink inventory: status=failed, stage={stage}, error={type(exc).__name__}")
        raise
    _log(
        "USE archive meta-crosslink inventory: status=running, stage=namespace_plan, "
        f"namespaces={len(specs)}, expected_vectors={expected_total}, dimension={dimension}"
    )
    wp_canonical_map = _load_wp_canonical_map()
    if expected_total is not None and expected_total > max_vectors:
        raise RuntimeError(f"Corpus exceeds bounded inventory limit ({expected_total}>{max_vectors})")

    assets: dict[str, dict[str, Any]] = {}
    # Preserve exact WordPress identity separately from title-based grouping.
    wp_id_urls: dict[str, set[str]] = {}
    asset_wp_ids: dict[str, set[str]] = {}
    listed_count = 0
    fetched_count = 0
    missing_metadata = 0
    metadata_key_counts: Counter[str] = Counter()
    url_field_presence: Counter[str] = Counter()
    wp_id_vector_count = 0
    wp_id_url_recovered = 0
    wp_id_title_mismatch = 0
    wp_id_unmatched = 0
    url_field_candidates = (
        "url", "canonical_url", "permalink", "source_url", "sourceUrl",
        "wp_url", "post_url", "origin_url", "href", "link", "guid",
    )
    ineligible_count = 0
    archived_count = 0
    truncated = False
    listed_ids_by_namespace: dict[str, set[str]] = {}
    fetched_ids_by_namespace: dict[str, set[str]] = {}

    def ingest_vector(vector_id: str, vector: Any, namespace: str) -> None:
        nonlocal missing_metadata, ineligible_count, wp_id_vector_count
        nonlocal wp_id_url_recovered, wp_id_title_mismatch, wp_id_unmatched
        root_id = str(getattr(core, "ROOT_NODE_ID", "") or "")
        if root_id and str(vector_id) == root_id:
            return
        metadata = _metadata_for(vector)
        if not metadata:
            missing_metadata += 1
            return
        for metadata_key in metadata:
            metadata_key_counts[str(metadata_key)] += 1
        for candidate_field in url_field_candidates:
            if _normalize_url(metadata.get(candidate_field)):
                url_field_presence[candidate_field] += 1
        if not _eligible(metadata, core):
            ineligible_count += 1
            return
        title = _text(metadata.get("title") or metadata.get("name"), 300)
        url = _normalize_url(metadata.get("url") or metadata.get("canonical_url"))
        wp_id = str(metadata.get("wp_id") or "").strip()
        if wp_id.isdigit():
            wp_id_vector_count += 1
        if not url and wp_id.isdigit():
            wp_record = wp_canonical_map.get(wp_id)
            if wp_record:
                # WordPress is the canonical authority for permalink identity.
                # Historical Pinecone chunk titles can drift, but a unique numeric
                # wp_id still identifies the published object unambiguously.
                if _canonical_title_key(title) != wp_record["title_key"]:
                    wp_id_title_mismatch += 1
                url = _normalize_url(wp_record["url"])
                wp_id_url_recovered += 1
            else:
                wp_id_unmatched += 1
        if not title:
            missing_metadata += 1
            return
        key = "url:" + url if url else "title:" + re.sub(r"\W+", " ", title.casefold()).strip()
        if not key or key == "title:":
            key = f"id:{namespace}:{vector_id}"
        if wp_id.isdigit() and url:
            wp_id_urls.setdefault(wp_id, set()).add(url)
        if wp_id.isdigit():
            asset_wp_ids.setdefault(key, set()).add(wp_id)
        asset = assets.setdefault(key, {
            "asset_key": key,
            "title": title,
            "url": url,
            "namespace": namespace,
            "tier": _text(metadata.get("tier") or metadata.get("archive_tier"), 40),
            "resource_type": _text(metadata.get("resource_type") or metadata.get("type") or metadata.get("category"), 120),
            "access_class": _text(metadata.get("access_class") or metadata.get("access"), 40),
            "summary": "",
            "sample": "",
            "vector_refs": [],
            "vector_count": 0,
        })
        asset["vector_count"] += 1
        if len(asset["vector_refs"]) < 4:
            asset["vector_refs"].append({"id": str(vector_id), "namespace": namespace})
        summary = " ".join(filter(None, (
            _text(metadata.get("summary"), 500),
            _text(metadata.get("description"), 500),
            _text(metadata.get("excerpt"), 500),
            _text(metadata.get("keywords"), 300),
            _text(metadata.get("tags"), 300),
        )))
        if summary and len(asset["summary"]) < 1200:
            asset["summary"] = (asset["summary"] + " " + summary)[:1200]
        sample = _text(metadata.get("text") or metadata.get("content") or metadata.get("body"), 1000)
        if sample and len(asset["sample"]) < 2400:
            asset["sample"] = (asset["sample"] + " " + sample)[:2400]

    for namespace, namespace_count in specs:
        token = None
        seen_tokens: set[str] = set()
        namespace_listed = 0
        page_number = 0
        while True:
            if time.monotonic() - started > _INVENTORY_WALL_BUDGET_SECONDS:
                raise RuntimeError("inventory wall-clock budget exceeded")
            page_number += 1
            stage = f"list_namespace_page_{page_number}"
            try:
                page = _list_page(index, namespace, token)
            except Exception as exc:
                _log(
                    "USE archive meta-crosslink inventory: status=failed, "
                    f"stage={stage}, error={type(exc).__name__}, "
                    f"listed_vectors={listed_count}, fetched_vectors={fetched_count}"
                )
                raise
            if page is None:
                break
            ids = _vector_ids(page)
            if not ids:
                token = _next_token(page)
                if not token:
                    break
                continue
            if listed_count + len(ids) > max_vectors:
                ids = ids[:max(0, max_vectors - listed_count)]
                truncated = True
            listed_count += len(ids)
            listed_namespace_ids = listed_ids_by_namespace.setdefault(namespace, set())
            new_ids = [str(vector_id) for vector_id in ids if str(vector_id) not in listed_namespace_ids]
            listed_namespace_ids.update(new_ids)
            namespace_listed += len(new_ids)

            _log(
                "USE archive meta-crosslink inventory: status=running, "
                f"stage={stage}, namespace={namespace or '__default__'}, "
                f"page_vectors={len(ids)}, listed_vectors={listed_count}/{expected_total}"
            )
            for offset in range(0, len(ids), _PAGE_SIZE):
                if time.monotonic() - started > _INVENTORY_WALL_BUDGET_SECONDS:
                    raise RuntimeError("inventory wall-clock budget exceeded")
                batch = ids[offset:offset + _PAGE_SIZE]
                stage = f"fetch_namespace_page_{page_number}_batch_{offset // _PAGE_SIZE + 1}"
                try:
                    response = _pinecone_call(index.fetch, ids=batch, namespace=namespace)
                except Exception as exc:
                    _log(
                        "USE archive meta-crosslink inventory: status=failed, "
                        f"stage={stage}, error={type(exc).__name__}, "
                        f"listed_vectors={listed_count}, fetched_vectors={fetched_count}"
                    )
                    raise
                vectors = _field(response, "vectors", {}) or {}
                if not isinstance(vectors, dict):
                    vectors = {}
                namespace_fetched_ids = fetched_ids_by_namespace.setdefault(namespace, set())
                for vector_id, vector in vectors.items():
                    normalized_vector_id = str(vector_id)
                    if normalized_vector_id in namespace_fetched_ids:
                        continue
                    namespace_fetched_ids.add(normalized_vector_id)
                    fetched_count += 1
                    ingest_vector(normalized_vector_id, vector, namespace)

            token = _next_token(page)
            if token and token in seen_tokens:
                raise RuntimeError("Pinecone pagination token repeated")
            if token:
                seen_tokens.add(token)
            if truncated or not token:
                break
        if namespace_count is not None and namespace_listed != namespace_count:
            # Do not claim complete coverage if Pinecone's count and listing disagree.
            truncated = True

    # Retry IDs that were listed but omitted from a fetch response.
    for namespace, namespace_ids in listed_ids_by_namespace.items():
        missing_ids = sorted(namespace_ids - fetched_ids_by_namespace.get(namespace, set()))
        for attempt in range(1, 3):
            if not missing_ids:
                break
            _log(
                "USE archive meta-crosslink inventory: status=retrying, "
                f"namespace={namespace or '__default__'}, missing_fetch_ids={len(missing_ids)}, attempt={attempt}"
            )
            for offset in range(0, len(missing_ids), _PAGE_SIZE):
                if time.monotonic() - started > _INVENTORY_WALL_BUDGET_SECONDS:
                    raise RuntimeError("inventory wall-clock budget exceeded during missing-vector retry")
                batch = missing_ids[offset:offset + _PAGE_SIZE]
                try:
                    response = _pinecone_call(index.fetch, ids=batch, namespace=namespace)
                except Exception as exc:
                    _log(
                        "USE archive meta-crosslink inventory: status=retry_failed, "
                        f"namespace={namespace or '__default__'}, attempt={attempt}, error={type(exc).__name__}"
                    )
                    continue
                vectors = _field(response, "vectors", {}) or {}
                if not isinstance(vectors, dict):
                    continue
                namespace_fetched_ids = fetched_ids_by_namespace.setdefault(namespace, set())
                for vector_id, vector in vectors.items():
                    normalized_vector_id = str(vector_id)
                    if normalized_vector_id in namespace_fetched_ids:
                        continue
                    namespace_fetched_ids.add(normalized_vector_id)
                    fetched_count += 1
                    ingest_vector(normalized_vector_id, vector, namespace)
            missing_ids = sorted(namespace_ids - fetched_ids_by_namespace.get(namespace, set()))

    unique_listed_count = sum(len(ids) for ids in listed_ids_by_namespace.values())
    duplicate_listed_count = max(0, listed_count - unique_listed_count)

    # Repair chunk-level URL omissions first through exact WordPress identity.
    # Historical chunks can lose URL metadata while retaining their shared wp_id.
    # Only a one-to-one canonical destination is accepted; conflicts fail closed.
    for asset_key, asset in list(assets.items()):
        if asset.get("url"):
            continue
        wp_ids = asset_wp_ids.get(asset_key, set())
        if len(wp_ids) != 1:
            continue
        urls = wp_id_urls.get(next(iter(wp_ids)), set())
        if len(urls) != 1:
            continue
        recovered_url = next(iter(urls))
        target_key = "url:" + recovered_url
        target = assets.get(target_key)
        if target is None:
            asset["url"] = recovered_url
            assets[target_key] = asset
            del assets[asset_key]
            asset_wp_ids[target_key] = asset_wp_ids.pop(asset_key, set())
            continue
        target["vector_count"] += asset["vector_count"]
        for ref in asset["vector_refs"]:
            if len(target["vector_refs"]) >= 4:
                break
            if ref not in target["vector_refs"]:
                target["vector_refs"].append(ref)
        if asset.get("summary"):
            target["summary"] = (target["summary"] + " " + asset["summary"])[:1200]
        if asset.get("sample"):
            target["sample"] = (target["sample"] + " " + asset["sample"])[:2400]
        asset_wp_ids.setdefault(target_key, set()).update(wp_ids)
        del assets[asset_key]
        asset_wp_ids.pop(asset_key, None)

    # Repair chunk-level URL omissions only when an exact title maps to one
    # and only one canonical URL. Ambiguous duplicate titles remain unlinked.
    title_urls: dict[str, set[str]] = {}
    for asset_key, asset in assets.items():
        if asset.get("url"):
            title_key = re.sub(r"\W+", " ", asset["title"].casefold()).strip()
            title_urls.setdefault(title_key, set()).add(asset_key)
    for asset_key, asset in list(assets.items()):
        if asset.get("url"):
            continue
        title_key = re.sub(r"\W+", " ", asset["title"].casefold()).strip()
        matches = title_urls.get(title_key, set())
        if len(matches) != 1:
            continue
        target = assets[next(iter(matches))]
        target["vector_count"] += asset["vector_count"]
        for ref in asset["vector_refs"]:
            if len(target["vector_refs"]) >= 4:
                break
            if ref not in target["vector_refs"]:
                target["vector_refs"].append(ref)
        if asset.get("summary"):
            target["summary"] = (target["summary"] + " " + asset["summary"])[:1200]
        if asset.get("sample"):
            target["sample"] = (target["sample"] + " " + asset["sample"])[:2400]
        del assets[asset_key]

    titles: dict[str, set[str]] = {}
    for asset in assets.values():
        title_key = re.sub(r"\W+", " ", asset["title"].casefold()).strip()
        titles.setdefault(title_key, set()).add(asset["url"] or asset["asset_key"])
    duplicate_titles = sum(1 for urls in titles.values() if len(urls) > 1)
    complete = (
        not truncated
        and expected_total is not None
        and unique_listed_count == expected_total
        and fetched_count == unique_listed_count
        and missing_metadata == 0
    )
    missing_url_assets = sum(1 for asset in assets.values() if not asset.get("url"))
    crosslink_ready = complete and missing_url_assets == 0
    elapsed = round(time.monotonic() - started, 3)
    return {
        "contract": "archive-crosslink-inventory-v1",
        "status": "complete" if complete else "incomplete",
        "complete": complete,
        "crosslink_ready": crosslink_ready,
        "missing_url_asset_count": missing_url_assets,
        "expected_vector_count": expected_total,
        "dimension": dimension,
        "listed_vector_count": listed_count,
        "unique_listed_vector_count": unique_listed_count,
        "duplicate_listed_vector_count": duplicate_listed_count,
        "fetched_vector_count": fetched_count,
        "asset_count": len(assets),
        "missing_metadata_count": missing_metadata,
        "metadata_key_counts": dict(metadata_key_counts),
        "url_field_presence": dict(url_field_presence),
        "wp_registry_id_count": len(wp_canonical_map),
        "wp_id_vector_count": wp_id_vector_count,
        "wp_id_url_recovered_vector_count": wp_id_url_recovered,
        "wp_id_title_mismatch_vector_count": wp_id_title_mismatch,
        "wp_id_unmatched_vector_count": wp_id_unmatched,
        "unfetched_vector_count": max(0, unique_listed_count - fetched_count),
        "ineligible_vector_count": ineligible_count,
        "duplicate_title_count": duplicate_titles,
        "namespace_count": len(specs),
        "assets": list(assets.values()),
        "elapsed_seconds": elapsed,
        "refreshed_at": time.time(),
    }


def export_snapshot(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Return the minimal, public-safe territorial map for durable consumption."""
    if not isinstance(snapshot, dict) or not snapshot.get("crosslink_ready"):
        raise ValueError("only a validated crosslink-ready inventory may be exported")
    required = (
        "expected_vector_count", "listed_vector_count", "unique_listed_vector_count",
        "fetched_vector_count", "missing_metadata_count", "missing_url_asset_count",
        "namespace_count", "refreshed_at", "assets",
    )
    if any(key not in snapshot for key in required):
        raise ValueError("inventory contract is incomplete")
    if (
        snapshot.get("expected_vector_count") != snapshot.get("listed_vector_count")
        or snapshot.get("unique_listed_vector_count") != snapshot.get("expected_vector_count")
        or snapshot.get("fetched_vector_count") != snapshot.get("unique_listed_vector_count")
        or snapshot.get("missing_metadata_count") != 0
        or snapshot.get("missing_url_asset_count") != 0
    ):
        raise ValueError("inventory completeness gate failed")

    assets: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    for asset in snapshot.get("assets", []):
        if not isinstance(asset, dict):
            raise ValueError("invalid asset")
        url = _normalize_url(asset.get("url"))
        title = _text(asset.get("title"), 300)
        refs = asset.get("vector_refs")
        if not url.startswith("https://geralddaquila.com/") or not title:
            raise ValueError("asset canonical identity is incomplete")
        if url in seen_urls:
            raise ValueError("duplicate canonical destination")
        if not isinstance(refs, list) or not refs:
            raise ValueError("asset has no vector provenance")
        seen_urls.add(url)
        assets.append({
            "title": title,
            "url": url,
            "tier": _text(asset.get("tier"), 40),
            "resource_type": _text(asset.get("resource_type"), 120),
            "access_class": _text(asset.get("access_class"), 40),
            # Bounded orientation only; never export corpus text samples.
            "summary": _text(asset.get("summary"), 600),
            "vector_refs": refs[:4],
        })

    return {
        "contract": "archive-crosslink-inventory-v1",
        "crosslink_ready": True,
        "complete": True,
        "expected_vector_count": snapshot["expected_vector_count"],
        "listed_vector_count": snapshot["listed_vector_count"],
        "unique_listed_vector_count": snapshot["unique_listed_vector_count"],
        "fetched_vector_count": snapshot["fetched_vector_count"],
        "missing_metadata_count": 0,
        "missing_url_asset_count": 0,
        "namespace_count": snapshot["namespace_count"],
        "asset_count": len(assets),
        "refreshed_at": snapshot["refreshed_at"],
        "assets": assets,
    }


def _snapshot_path() -> str:
    configured = str(os.getenv(_SNAPSHOT_FILE_ENV, "")).strip()
    if configured:
        return configured
    # The canonical territorial snapshot is version-controlled with this module.
    # Render consumers must use the deployed artifact directly; private GitHub
    # raw URLs can return HTTP errors at runtime and leave the recovery layer empty.
    bundled = os.path.join(os.path.dirname(__file__), "archive_crosslink_snapshot.json")
    return bundled if os.path.isfile(bundled) else ""


def _load_persisted_snapshot() -> bool:
    """Load a recent, validated snapshot from a configured local mirror or GitHub artifact."""
    global _SNAPSHOT, _LAST_REFRESH
    path = _snapshot_path()
    try:
        # A configured path is a test/development mirror only. Free Render has no
        # durable filesystem, so production falls through to the versioned artifact.
        local_snapshot = bool(path and os.path.isfile(path))
        if local_snapshot:
            with open(path, "r", encoding="utf-8") as handle:
                raw = handle.read(_SNAPSHOT_MAX_BYTES + 1)
        else:
            request = UrlRequest(
                _SNAPSHOT_GITHUB_RAW_URL,
                headers={"Accept": "application/json", "User-Agent": "LivingArchiveGuide/1.0"},
                method="GET",
            )
            with urlopen(request, timeout=3.0) as response:
                raw_bytes = response.read(_SNAPSHOT_MAX_BYTES + 1)
            raw = raw_bytes.decode("utf-8")
        if len(raw.encode("utf-8")) > _SNAPSHOT_MAX_BYTES:
            raise ValueError("snapshot exceeds size bound")
        snapshot = json.loads(raw)
        if not isinstance(snapshot, dict) or not snapshot.get("crosslink_ready"):
            return False
        if snapshot.get("contract") not in ("archive-crosslink-inventory-v1", "archive-crosslink-inventory-v2"):
            return False
        if not local_snapshot:
            checksum_request = UrlRequest(
                _SNAPSHOT_SHA256_URL,
                headers={"Accept": "text/plain", "User-Agent": "LivingArchiveGuide/1.0"},
                method="GET",
            )
            with urlopen(checksum_request, timeout=3.0) as response:
                expected_sha = response.read(128).decode("utf-8").strip().lower().split()[0]
            actual_sha = __import__("hashlib").sha256(raw.encode("utf-8")).hexdigest()
            if len(expected_sha) != 64 or actual_sha != expected_sha:
                return False
        required = ("assets", "refreshed_at")
        if any(key not in snapshot for key in required) or not isinstance(snapshot["assets"], list) or not snapshot["assets"]:
            return False
        if snapshot.get("contract") == "archive-crosslink-inventory-v1":
            legacy = ("expected_vector_count", "listed_vector_count", "unique_listed_vector_count", "fetched_vector_count", "missing_metadata_count", "missing_url_asset_count", "namespace_count")
            if any(key not in snapshot for key in legacy):
                return False
            if snapshot["expected_vector_count"] != snapshot["listed_vector_count"] or snapshot["unique_listed_vector_count"] != snapshot["expected_vector_count"] or snapshot["fetched_vector_count"] != snapshot["unique_listed_vector_count"]:
                return False
            if snapshot["missing_metadata_count"] != 0 or snapshot["missing_url_asset_count"] != 0:
                return False
        elif snapshot.get("source") != "wordpress-canonical-registry":
            return False
        refreshed_at = float(snapshot.get("refreshed_at") or 0)
        age = max(0.0, time.time() - refreshed_at)
        if age >= _REFRESH_SECONDS:
            _log(f"USE archive meta-crosslink inventory: persisted_snapshot_stale=true, age_seconds={round(age, 1)}")
        _SNAPSHOT = snapshot
        _LAST_REFRESH = time.monotonic() if age < _REFRESH_SECONDS else 0.0
        _log(f"USE archive meta-crosslink inventory: persisted_snapshot_loaded=true, age_seconds={round(age, 1)}")
        return True
    except Exception as exc:
        _log(f"USE archive meta-crosslink inventory: persisted_snapshot_load_failed={type(exc).__name__}")
        return False


def _persist_snapshot(snapshot: dict[str, Any]) -> None:
    path = _snapshot_path()
    if not path or not snapshot.get("crosslink_ready"):
        return
    try:
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        temp = f"{path}.tmp"
        with open(temp, "w", encoding="utf-8") as handle:
            json.dump(snapshot, handle, ensure_ascii=False, separators=(",", ":"))
        os.replace(temp, path)
        _log("USE archive meta-crosslink inventory: persisted_snapshot_saved=true")
    except Exception as exc:
        _log(f"USE archive meta-crosslink inventory: persisted_snapshot_saved=false, error={type(exc).__name__}")


def should_start_refresh(service_id: str | None) -> bool:
    """Only the canonical primary Render service owns the full-corpus snapshot.

    A missing service ID is treated as local development, where refresh remains enabled.
    """
    normalized = str(service_id or "").strip()
    return not normalized or normalized == _PRIMARY_RENDER_SERVICE_ID


def start_refresh(index: Any, core: Any, *, force: bool = False) -> bool:
    """Hard boundary: runtime crosslink refresh never enumerates Pinecone.

    Primary and mirror servers share the canonical index and therefore have no
    monthly synchronization duty. The durable crosslink snapshot is consumed
    read-only. Deliberate corpus maintenance must use an offline, explicitly
    reviewed ingestion/inventory workflow; this runtime entry point cannot
    override the boundary, including when force is requested.
    """
    _log(
        "USE archive meta-crosslink inventory: runtime_pinecone_sync_disabled=true; "
        "policy=canonical_shared_index_no_monthly_sync"
    )
    return False

def _refresh_worker(index: Any, core: Any) -> None:
    global _SNAPSHOT, _LAST_REFRESH, _REFRESH_THREAD
    worker_started = time.monotonic()
    _log("USE archive meta-crosslink inventory: worker_started=true")
    try:
        snapshot = build_inventory(index, core)
        with _LOCK:
            if snapshot.get("crosslink_ready"):
                _SNAPSHOT = snapshot
                _LAST_REFRESH = time.monotonic()
                _persist_snapshot(snapshot)
            elif _SNAPSHOT is not None and _SNAPSHOT.get("crosslink_ready"):
                _log("USE archive meta-crosslink inventory: refresh_failed_preserving_last_valid_snapshot=true")
        _log(
            "USE archive meta-crosslink inventory: "
            f"status={snapshot['status']}, namespaces={snapshot['namespace_count']}, "
            f"vectors={snapshot['listed_vector_count']}/{snapshot['expected_vector_count']}, "
            f"fetched_vectors={snapshot['fetched_vector_count']}/{snapshot['listed_vector_count']}, "
            f"unique_listed_vectors={snapshot['unique_listed_vector_count']}, "
            f"duplicate_listed_vectors={snapshot['duplicate_listed_vector_count']}, "
            f"unfetched_vectors={snapshot['unfetched_vector_count']}, "
            f"assets={snapshot['asset_count']}, missing_metadata={snapshot['missing_metadata_count']}, "
            f"missing_urls={snapshot['missing_url_asset_count']}, "
            f"url_field_presence={snapshot['url_field_presence']}, metadata_keys={sorted(snapshot['metadata_key_counts'])}, "
            f"wp_registry_ids={snapshot['wp_registry_id_count']}, wp_id_vectors={snapshot['wp_id_vector_count']}, "
            f"wp_id_url_recovered={snapshot['wp_id_url_recovered_vector_count']}, "
            f"wp_id_title_mismatch={snapshot['wp_id_title_mismatch_vector_count']}, "
            f"wp_id_unmatched={snapshot['wp_id_unmatched_vector_count']}, "
            f"crosslink_ready={snapshot['crosslink_ready']}, duplicates={snapshot['duplicate_title_count']}, "
            f"elapsed_seconds={snapshot['elapsed_seconds']}"
        )
    except Exception as exc:
        _log(f"USE archive meta-crosslink inventory unavailable: error={type(exc).__name__}, elapsed_seconds={round(time.monotonic() - worker_started, 3)}")
    finally:
        with _LOCK:
            _REFRESH_THREAD = None
        _REFRESH_LOCK.release()


def inventory_snapshot() -> dict[str, Any] | None:
    with _LOCK:
        if _SNAPSHOT is None:
            return None
        return {key: value for key, value in _SNAPSHOT.items() if key != "assets"}


def _asset_score(
    query_tokens: set[str],
    seed_tokens: set[str],
    asset: dict[str, Any],
    *,
    allow_single_overlap: bool = False,
) -> float:
    title_tokens = _tokens(asset.get("title"))
    summary_tokens = _tokens(asset.get("summary"))
    sample_tokens = _tokens(asset.get("sample"))
    searchable = summary_tokens | sample_tokens | _tokens(asset.get("resource_type"))
    searchable_tokens = title_tokens | summary_tokens | sample_tokens
    query_overlap = query_tokens & searchable_tokens
    # Short phrase-like queries retain the two-point guard against generic
    # single-word drift (for example, "Law of One" -> "Law"). Full questions
    # are different: grammar can leave only one or two content tokens after
    # stop-word removal, so one strong canonical-title match is useful.
    if not allow_single_overlap and 2 <= len(query_tokens) <= 5 and len(query_overlap) < 2:
        return 0.0
    if len(query_tokens) > 5 and not query_overlap:
        return 0.0
    score = 0.0
    score += 4.0 * len(query_tokens & title_tokens)
    score += 1.7 * len(query_tokens & summary_tokens)
    score += 0.7 * len(query_tokens & sample_tokens)
    score += 1.2 * len(query_tokens & _tokens(asset.get("resource_type")))
    score += 0.65 * len(seed_tokens & title_tokens)
    score += 0.25 * len(seed_tokens & searchable)
    if len(query_tokens) >= 2 and query_tokens.issubset(title_tokens | summary_tokens | sample_tokens):
        score += 2.0
    return score


def _expanded_query_tokens(query: str) -> set[str]:
    """Add only explicit canonical vocabulary bridges, never inferred claims."""
    tokens = _tokens(query)
    normalized = re.sub(r"\s+", " ", str(query or "").casefold()).strip()
    if re.search(r"\bresponsible\s+care\b", normalized):
        tokens.add("stewardship")
    return tokens


def select_crosslinks(
    query: str,
    seed_documents: list[dict[str, Any]],
    snapshot: dict[str, Any] | None,
    *,
    limit: int = _MAX_ASSETS_PER_QUERY,
) -> list[dict[str, Any]]:
    """Rank public canonical assets across the complete inventory."""
    if not isinstance(snapshot, dict) or not snapshot.get("crosslink_ready"):
        return []
    query_tokens = _expanded_query_tokens(query)
    if not query_tokens:
        return []
    raw_query_token_count = len(re.findall(r"[a-z0-9]+", str(query or "").casefold()))
    natural_language_question = raw_query_token_count >= 7
    concept_match = re.match(
        r"^\s*(?:what does|what do)\s+(?:the\s+|this\s+)?(?:living\s+)?archive\s+mean\s+by\s+(.+?)\s*[?!.]*\s*$",
        query or "",
        re.I,
    )
    if concept_match:
        concept_tokens = _expanded_query_tokens(concept_match.group(1))
        if concept_tokens:
            query_tokens = concept_tokens
    existing_urls = {
        _normalize_url(doc.get("url") or doc.get("canonical_url"))
        for doc in seed_documents or []
    }
    seed_tokens: set[str] = set()
    for doc in seed_documents or []:
        seed_tokens.update(_tokens(doc.get("title")))
    ranked = []
    for asset in snapshot.get("assets", []):
        if not isinstance(asset, dict) or not asset.get("url") or _normalize_url(asset.get("url")) in existing_urls:
            continue
        access_class = str(asset.get("access_class") or "public").strip().casefold()
        tier = str(asset.get("tier") or "").strip().upper()
        if access_class not in {"public", "open", "open_access"} or tier == "T4":
            continue
        score = _asset_score(query_tokens, seed_tokens, asset, allow_single_overlap=natural_language_question)
        if score >= 3.0:
            ranked.append((score, asset))
    ranked.sort(key=lambda item: (-item[0], str(item[1].get("title") or "")))
    normalized_concept = " ".join(sorted(query_tokens))
    if normalized_concept:
        exact_matches = [
            asset for asset in snapshot.get("assets", [])
            if isinstance(asset, dict)
            and asset.get("url")
            and _normalize_url(asset.get("url")) not in existing_urls
            and str(asset.get("access_class") or "public").strip().casefold() in {"public", "open", "open_access"}
            and str(asset.get("tier") or "").strip().upper() != "T4"
            and normalized_concept in " ".join(sorted(_tokens(str(asset.get("title") or ""))))
        ]
        if exact_matches:
            exact_matches.sort(key=lambda item: str(item.get("title") or ""))
            exact = exact_matches[0]
            ranked = [
                item for item in ranked
                if _normalize_url(item[1].get("url")) != _normalize_url(exact.get("url"))
            ]
            ranked.insert(0, (max(10.0, ranked[0][0] + 0.01 if ranked else 10.0), exact))
    # Crosslinks are a narrow connective layer, not a second retrieval corpus.
    return [asset for _, asset in ranked[:max(0, min(int(limit), 3))]]


def search_wordpress_canonical_assets(
    query: str,
    snapshot: dict[str, Any] | None,
    *,
    limit: int = _MAX_WP_SOURCE_ASSETS_PER_QUERY,
) -> list[dict[str, Any]]:
    """Use WordPress full-text search when Pinecone is bypassed.

    Candidate results are intersected with the versioned public snapshot by
    WordPress ID and exact canonical URL. A short content-bearing phrase is
    searched before the full question so the central concept is not buried by
    framing words; the full question fills any remaining candidate slots.
    """
    if not isinstance(snapshot, dict) or not snapshot.get("crosslink_ready"):
        return []
    search_query = _text(query, 300)
    if not search_query:
        return []
    raw_words = re.findall(r"[a-z0-9]+", search_query.casefold())
    content_words = [word for word in raw_words if len(word) > 2 and word not in _STOPWORDS]
    variants = []
    if len(content_words) >= 2:
        core_phrase = " ".join(content_words[-2:])
        if core_phrase.casefold() != search_query.casefold():
            variants.append(core_phrase)
    variants.append(search_query)
    assets_by_id = {
        str(asset.get("wp_id")): asset
        for asset in snapshot.get("assets", [])
        if isinstance(asset, dict) and str(asset.get("wp_id") or "").isdigit()
    }
    selected: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for variant in variants:
        request_url = (
            "https://geralddaquila.com/wp-json/wp/v2/search?"
            f"search={quote(variant, safe='')}&per_page={_MAX_WP_SEARCH_RESULTS}"
            "&_fields=id,url,subtype,title"
        )
        request = UrlRequest(request_url, headers={"Accept": "application/json", "User-Agent": "LivingArchiveGuide/1.0"}, method="GET")
        try:
            with urlopen(request, timeout=_WP_SEARCH_TIMEOUT_SECONDS) as response:
                raw_bytes = response.read(_WP_SOURCE_MAX_BYTES + 1)
            if len(raw_bytes) > _WP_SOURCE_MAX_BYTES:
                raise ValueError("WordPress search response exceeds size bound")
            payload = json.loads(raw_bytes.decode("utf-8"))
            if not isinstance(payload, list):
                continue
            payload = payload[:_MAX_WP_SEARCH_RESULTS]
        except Exception as exc:
            _log(f"USE archive meta-crosslink WordPress search: status=unavailable, error={type(exc).__name__}")
            continue
        for result in payload:
            if not isinstance(result, dict):
                continue
            wp_id = str(result.get("id") or "").strip()
            asset = assets_by_id.get(wp_id)
            if not asset or wp_id in seen_ids:
                continue
            access_class = str(asset.get("access_class") or "public").strip().casefold()
            tier = str(asset.get("tier") or "").strip().upper()
            resource_type = str(asset.get("resource_type") or "").strip().casefold()
            result_subtype = str(result.get("subtype") or "").strip().casefold()
            if access_class not in {"public", "open", "open_access"} or tier == "T4" or resource_type not in {"page", "post"}:
                continue
            if result_subtype and result_subtype != resource_type:
                continue
            result_url = _normalize_url(result.get("url"))
            if not result_url or result_url != _normalize_url(asset.get("url")):
                continue
            selected.append(asset)
            seen_ids.add(wp_id)
            if len(selected) >= max(0, min(int(limit), _MAX_WP_SOURCE_ASSETS_PER_QUERY)):
                break
        if len(selected) >= max(0, min(int(limit), _MAX_WP_SOURCE_ASSETS_PER_QUERY)):
            break
    return selected


def _wordpress_rendered_text(value: Any) -> str:
    if isinstance(value, dict):
        value = value.get("rendered", "")
    raw = str(value or "")
    raw = re.sub(r"<!--.*?-->", " ", raw, flags=re.S)
    raw = re.sub(r"<(script|style)\b[^>]*>.*?</\1\s*>", " ", raw, flags=re.I | re.S)
    raw = html.unescape(raw)
    raw = re.sub(r"<[^>]+>", " ", raw)
    return re.sub(r"\s+", " ", raw).strip()[:12000]


def fetch_wordpress_source_documents(
    assets: list[dict[str, Any]],
    core: Any,
    *,
    limit: int = _MAX_WP_SOURCE_ASSETS_PER_QUERY,
) -> list[dict[str, Any]]:
    """Fetch bounded public source bodies through the site's Canonical Evidence Bridge."""
    documents: list[dict[str, Any]] = []
    bounded_assets = (assets or [])[:max(0, min(int(limit), _MAX_WP_SOURCE_ASSETS_PER_QUERY))]
    for asset in bounded_assets:
        if not isinstance(asset, dict):
            continue
        access_class = str(asset.get("access_class") or "public").strip().casefold()
        tier = str(asset.get("tier") or "").strip().upper()
        resource_type = str(asset.get("resource_type") or "").strip().casefold()
        wp_id = str(asset.get("wp_id") or "").strip()
        expected_url = _normalize_url(asset.get("url"))
        if (
            access_class not in {"public", "open", "open_access"}
            or tier == "T4"
            or resource_type not in {"page", "post"}
            or not wp_id.isdigit()
            or not expected_url.startswith("https://geralddaquila.com/")
        ):
            continue

        # This dedicated read-only endpoint verifies publication/password
        # access in WordPress and returns normalized stored content without
        # executing the_content filters, theme rendering, or shortcodes.
        request_url = (
            "https://geralddaquila.com/wp-json/living-archive/v1/"
            f"canonical-evidence/{quote(wp_id, safe='')}"
        )
        request = UrlRequest(
            request_url,
            headers={"Accept": "application/json", "User-Agent": "LivingArchiveGuide/1.0"},
            method="GET",
        )
        try:
            with urlopen(request, timeout=_WP_CONTENT_TIMEOUT_SECONDS) as response:
                raw_bytes = response.read(_WP_SOURCE_MAX_BYTES + 1)
            if len(raw_bytes) > _WP_SOURCE_MAX_BYTES:
                raise ValueError("Canonical Evidence Bridge response exceeds size bound")
            payload = json.loads(raw_bytes.decode("utf-8"))
            if not isinstance(payload, dict):
                continue
            if str(payload.get("id") or "") != wp_id:
                continue
            if str(payload.get("source") or "") != "published_wordpress_content":
                continue
            fetched_url = _normalize_url(payload.get("url"))
            if not fetched_url or fetched_url != expected_url:
                continue
            title = _text(payload.get("title"), 300)
            raw_body = str(payload.get("text") or "")
            body = _text(raw_body, 12000)
            if not title or len(body) < 120:
                continue
            modified = _text(payload.get("modified_gmt"), 64)
            retrieved_at = time.time()
            source_truncated = bool(payload.get("truncated")) or len(raw_body) > 12000
            metadata = {
                "title": title,
                "url": fetched_url,
                "text": body,
                "content": body,
                "excerpt": _text(asset.get("summary"), 1200),
                "tier": tier or "T1",
                "access_class": access_class,
                "lifecycle": asset.get("lifecycle", ""),
                "resource_type": resource_type,
                "source": "public_living_archive_canonical_evidence_bridge",
                "source_body_verified": True,
                "source_endpoint": "living-archive/v1/canonical-evidence",
                "source_modified_at": modified or None,
                "source_retrieved_at": retrieved_at,
                "source_truncated": source_truncated,
            }
            if not _eligible(metadata, core):
                continue
            usable = getattr(core, "_has_usable_destination", None)
            navigable = getattr(core, "_is_navigable_canonical_resource", None)
            if callable(usable) and not usable(metadata):
                continue
            if callable(navigable) and not navigable(metadata):
                continue
            metadata["evidence_provenance"] = {
                "source": metadata["source"],
                "canonical_url": fetched_url,
                "title": title,
                "wordpress_post_id": wp_id,
                "source_modified_at": modified or None,
                "retrieved_at_unix": retrieved_at,
                "truncated": metadata["source_truncated"],
            }
            documents.append({
                **metadata,
                "wp_id": wp_id,
                "summary": metadata["excerpt"],
                "crosslink_mode": "canonical_evidence_bridge",
            })
        except Exception as exc:
            http_status = getattr(exc, "code", None)
            if http_status is not None:
                _log(
                    "USE archive meta-crosslink Canonical Evidence Bridge: "
                    f"id={wp_id}, status=http_error, http_status={http_status}"
                )
            else:
                _log(
                    "USE archive meta-crosslink Canonical Evidence Bridge: "
                    f"id={wp_id}, status=unavailable, error={type(exc).__name__}"
                )
            continue
    return documents



def fetch_crosslink_documents(index: Any, core: Any, assets: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Fetch only selected vector records and reapply canonical public gates."""
    if index is None or not assets:
        return []
    documents: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    for asset in assets:
        refs = asset.get("vector_refs") or []
        for ref in refs:
            if not isinstance(ref, dict) or not ref.get("id"):
                continue
            try:
                response = _pinecone_call(index.fetch, timeout=_CROSSLINK_FETCH_TIMEOUT, ids=[str(ref["id"])], namespace=str(ref.get("namespace") or ""))
                vectors = _field(response, "vectors", {}) or {}
                vector = vectors.get(str(ref["id"])) if isinstance(vectors, dict) else None
                metadata = _metadata_for(vector) if vector is not None else {}
                if not metadata or not _eligible(metadata, core):
                    continue
                title = _text(metadata.get("title") or metadata.get("name"), 300)
                # Inventory reconciliation may have recovered the canonical URL
                # from WordPress even when this historical vector lacks URL metadata.
                url = _text(metadata.get("url") or metadata.get("canonical_url") or asset.get("url"), 1000)
                normalized_url = _normalize_url(url)
                if normalized_url and not _normalize_url(metadata.get("url") or metadata.get("canonical_url")):
                    metadata = dict(metadata)
                    metadata["url"] = url
                content_fn = getattr(core, "_resource_content", None)
                body = _text(content_fn(metadata) if callable(content_fn) else (
                    metadata.get("text") or metadata.get("content") or metadata.get("excerpt")
                ), 5000)
                if not title or not normalized_url or not body or normalized_url in seen_urls:
                    continue
                usable = getattr(core, "_has_usable_destination", None)
                if callable(usable) and not usable(metadata):
                    continue
                navigable = getattr(core, "_is_navigable_canonical_resource", None)
                if callable(navigable) and not navigable(metadata):
                    continue
                documents.append({"title": title, "url": url, "text": body})
                seen_urls.add(normalized_url)
                break
            except Exception:
                continue
    return documents


def expand_context_result(
    query: str,
    seed_documents: list[dict[str, Any]],
    index: Any,
    core: Any,
) -> dict[str, Any]:
    """Return crosslink documents with an explicit retrieval/freshness outcome."""
    with _LOCK:
        snapshot = _SNAPSHOT
    if snapshot is None:
        _log("USE archive meta-crosslink: snapshot_unavailable=true; pinecone_fallback=disabled; publisher_required=true")
        return {"status": "snapshot_unavailable", "documents": [], "snapshot_age_seconds": None}
    if not snapshot.get("crosslink_ready"):
        return {"status": "snapshot_not_ready", "documents": [], "snapshot_age_seconds": None}
    if snapshot.get("contract") != "archive-crosslink-inventory-v2":
        _log("USE archive meta-crosslink: legacy_snapshot_rejected=true; pinecone_fallback=disabled; publisher_required=true")
        return {"status": "legacy_snapshot_rejected", "documents": [], "snapshot_age_seconds": None}

    refreshed_at = snapshot.get("refreshed_at")
    try:
        snapshot_age_seconds = max(0.0, time.time() - float(refreshed_at))
    except (TypeError, ValueError):
        snapshot_age_seconds = None
    snapshot_stale = (
        snapshot_age_seconds is None
        or snapshot_age_seconds > _REFRESH_SECONDS
    )

    assets = search_wordpress_canonical_assets(query, snapshot)
    if assets:
        _log(f"USE archive meta-crosslink WordPress search: verified_snapshot_candidates={len(assets)}")
    else:
        assets = select_crosslinks(query, seed_documents, snapshot)
    # Privacy-safe selector evidence: count only, never emit the visitor query,
    # titles, URLs, source text, or selected asset identifiers.
    _log(
        "USE archive meta-crosslink selection: "
        f"snapshot_contract={snapshot.get('contract')}, "
        f"assets_available={len(snapshot.get('assets') or [])}, "
        f"seed_documents={len(seed_documents or [])}, "
        f"query_token_count={len(re.findall(r'[a-z0-9]+', str(query or '').casefold()))}, "
        f"selected={len(assets)}, mode=territorial_navigation"
    )
    if not assets:
        _log("USE archive meta-crosslink: no_canonical_candidates=true")
        return {
            "status": "stale_snapshot_no_candidate" if snapshot_stale else "no_snapshot_candidate",
            "documents": [],
            "snapshot_age_seconds": snapshot_age_seconds,
        }

    source_documents = fetch_wordpress_source_documents(assets, core)
    if source_documents:
        _log(f"USE archive meta-crosslink WordPress source recovery: selected={len(assets)}, verified_source_bodies={len(source_documents)}")
        return {
            "status": "stale_snapshot_with_verified_source" if snapshot_stale else "verified_source_bodies_available",
            "documents": source_documents,
            "snapshot_age_seconds": snapshot_age_seconds,
        }

    _log("USE archive meta-crosslink: source_body_unavailable=true; returning_metadata_only_navigation=true")
    metadata_documents = [
        {
            "title": _text(asset.get("title"), 300),
            "url": _normalize_url(asset.get("url")),
            "summary": _text(asset.get("summary"), 600),
            "content": "",
            "resource_type": _text(asset.get("resource_type"), 120),
            "tier": _text(asset.get("tier"), 40),
            "access_class": _text(asset.get("access_class"), 40),
            "wp_id": _text(asset.get("wp_id"), 32),
            "source_body_verified": False,
            "crosslink_mode": "territorial_navigation",
        }
        for asset in assets
        if _text(asset.get("title"), 300) and _normalize_url(asset.get("url"))
    ]
    return {
        "status": "source_body_unavailable",
        "documents": metadata_documents,
        "snapshot_age_seconds": snapshot_age_seconds,
    }

class _CrosslinkDocuments(list):
    """Backward-compatible document list carrying structured retrieval telemetry."""
    def __init__(self, result: dict[str, Any]):
        super().__init__(result.get("documents") or [])
        self.status = str(result.get("status") or "unknown")
        self.snapshot_age_seconds = result.get("snapshot_age_seconds")


def expand_context(
    query: str,
    seed_documents: list[dict[str, Any]],
    index: Any,
    core: Any,
) -> list[dict[str, Any]]:
    """Backward-compatible list wrapper retaining retrieval/freshness telemetry."""
    result = expand_context_result(query, seed_documents, index, core)
    return _CrosslinkDocuments(result)


__all__ = [
    "build_inventory",
    "expand_context",
    "expand_context_result",
    "fetch_crosslink_documents",
    "fetch_wordpress_source_documents",
    "search_wordpress_canonical_assets",
    "inventory_snapshot",
    "select_crosslinks",
    "should_start_refresh",
    "start_refresh",
]
