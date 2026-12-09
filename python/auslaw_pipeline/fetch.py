#!/usr/bin/env python3
import hashlib
import json
from pathlib import Path
import sqlite3
import time
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

from auslaw_pipeline.models import (
    ActRecord,
    ActStatus,
    CompilationDoc,
    CompilationRecord,
)

BASE_API_URL = "https://api.prod.legislation.gov.au/v1"
USER_AGENT = "lean-aus-law/0.1 (Australian Commonwealth Legislation Formal Verification Research)"

ORDINAL_STATUS_MAP: dict[str, ActStatus] = {
    "InForce": ActStatus.IN_FORCE,
    "Repealed": ActStatus.REPEALED,
    "Ceased": ActStatus.CEASED,
    "NeverEffective": ActStatus.NEVER_EFFECTIVE,
}


def _pick(mapping: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in mapping:
            return mapping[key]
    lower_map = {k.lower(): v for k, v in mapping.items()}
    for key in keys:
        lk = key.lower()
        if lk in lower_map:
            return lower_map[lk]
    return None


def compute_act_record_as_of(title_obj: dict[str, Any], as_of_date: str) -> ActRecord | None:
    series_id = _pick(title_obj, "id", "Id")
    name = (_pick(title_obj, "name", "Name") or "").strip()
    if not series_id or not name:
        return None

    making_raw = _pick(title_obj, "makingDate", "MakingDate")
    making_date = making_raw[:10] if isinstance(making_raw, str) and len(making_raw) >= 10 else None
    if making_date and making_date > as_of_date:
        return None

    status_hist = _pick(title_obj, "statusHistory", "StatusHistory") or []
    applicable_status: list[tuple[str, int, dict[str, Any]]] = []
    for idx, entry in enumerate(status_hist):
        start_raw = _pick(entry, "start", "Start") or ""
        start_d = start_raw[:10] if len(start_raw) >= 10 else "0000-01-01"
        if start_d <= as_of_date:
            applicable_status.append((start_d, idx, entry))

    repeal_date: str | None = None
    repeal_evidence = ""
    if applicable_status:
        applicable_status.sort(key=lambda item: (item[0], item[1]))
        chosen_start, _, chosen_entry = applicable_status[-1]
        raw_status = str(_pick(chosen_entry, "status", "Status") or "InForce")
        status_enum = ORDINAL_STATUS_MAP.get(raw_status, ActStatus.IN_FORCE)
        if status_enum != ActStatus.IN_FORCE:
            repeal_date = chosen_start if chosen_start != "0000-01-01" else None
            reasons = _pick(chosen_entry, "reasons", "Reasons") or []
            ev_parts: list[str] = []
            for reason in reasons:
                md = _pick(reason, "markdown", "Markdown")
                affect = _pick(reason, "affect", "Affect")
                if md:
                    ev_parts.append(f"{affect}: {md}" if affect else str(md))
                elif affect:
                    ev_parts.append(str(affect))
            repeal_evidence = "; ".join(ev_parts) or f"{raw_status} on {chosen_start}"
    else:
        raw_status = str(_pick(title_obj, "status", "Status") or "InForce")
        status_enum = ORDINAL_STATUS_MAP.get(raw_status, ActStatus.IN_FORCE)

    name_hist = _pick(title_obj, "nameHistory", "NameHistory") or []
    active_name = name
    historical_names: list[str] = []
    applicable_names: list[tuple[str, int, str]] = []
    for idx, nentry in enumerate(name_hist):
        nval = (_pick(nentry, "name", "Name") or "").strip()
        if not nval:
            continue
        nstart_raw = _pick(nentry, "start", "Start") or ""
        nstart = nstart_raw[:10] if len(nstart_raw) >= 10 else "0000-01-01"
        if nstart <= as_of_date:
            applicable_names.append((nstart, idx, nval))
    if applicable_names:
        applicable_names.sort(key=lambda item: (item[0], item[1]))
        active_name = applicable_names[-1][2]
        for _, _, cand in applicable_names[:-1]:
            if cand != active_name and cand not in historical_names:
                historical_names.append(cand)
    if name != active_name and name not in historical_names:
        historical_names.append(name)

    return ActRecord(
        series_id=str(series_id),
        name=active_name,
        collection=str(_pick(title_obj, "collection", "Collection") or "Act"),
        series_type=_pick(title_obj, "seriesType", "SeriesType"),
        is_principal=bool(_pick(title_obj, "isPrincipal", "IsPrincipal")),
        status_as_of=status_enum,
        making_date=making_date,
        repeal_date=repeal_date,
        repeal_evidence=repeal_evidence,
        historical_names=tuple(historical_names),
        has_unincorporated_amendments=bool(
            _pick(
                title_obj,
                "hasCommencedUnincorporatedAmendments",
                "HasCommencedUnincorporatedAmendments",
            )
        ),
    )


def select_primary_documents(
    docs_raw: list[dict[str, Any]],
    as_of_date: str,
) -> list[dict[str, Any]]:
    by_volume: dict[tuple[int, int], list[dict[str, Any]]] = {}
    for doc in docs_raw:
        dtype = _pick(doc, "Type", "type")
        if dtype not in (0, "0", "Primary"):
            continue
        utn = int(_pick(doc, "UniqueTypeNumber", "uniqueTypeNumber") or 0)
        vol = int(_pick(doc, "VolumeNumber", "volumeNumber") or 0)
        by_volume.setdefault((utn, vol), []).append(doc)

    def _pick_latest(pool: list[dict[str, Any]]) -> dict[str, Any]:
        in_window = [
            d
            for d in pool
            if not _pick(d, "Rectified", "rectified")
            or str(_pick(d, "Rectified", "rectified"))[:10] <= as_of_date
        ]
        target_pool = in_window if in_window else pool
        target_pool.sort(
            key=lambda d: int(
                _pick(d, "RectificationVersionNumber", "rectificationVersionNumber") or 0
            )
        )
        return dict(target_pool[-1])

    def _is_epub(d: dict[str, Any]) -> bool:
        return _pick(d, "Format", "format") in (3, "3", "Epub") or (
            str(_pick(d, "Extension", "extension") or "").lower() == ".epub"
        )

    def _is_word(d: dict[str, Any]) -> bool:
        return _pick(d, "Format", "format") in (1, "1", "Word") or (
            str(_pick(d, "Extension", "extension") or "").lower() == ".docx"
        )

    utns = sorted({utn for utn, _ in by_volume.keys()})
    selected: list[dict[str, Any]] = []
    for utn in utns:
        v0_docs = by_volume.get((utn, 0), [])
        v0_epubs = [d for d in v0_docs if _is_epub(d)]
        if v0_epubs:
            chosen = _pick_latest(v0_epubs)
            v0_words = [d for d in v0_docs if _is_word(d)]
            chosen["_fallback_words"] = sorted(
                v0_words,
                key=lambda d: int(
                    _pick(d, "RectificationVersionNumber", "rectificationVersionNumber") or 0
                ),
            )
            selected.append(chosen)
            continue

        vol_keys = sorted(k for k in by_volume.keys() if k[0] == utn)
        for key in vol_keys:
            candidates = by_volume[key]
            epubs = [d for d in candidates if _is_epub(d)]
            words = [d for d in candidates if _is_word(d)]
            pool = epubs if epubs else words
            if not pool:
                continue
            chosen = _pick_latest(pool)
            chosen["_fallback_words"] = sorted(
                words,
                key=lambda d: int(
                    _pick(d, "RectificationVersionNumber", "rectificationVersionNumber") or 0
                ),
            )
            selected.append(chosen)
    return selected


class RegisterClient:
    def __init__(
        self,
        cache_dir: Path,
        min_interval_sec: float = 0.45,
        timeout_sec: float = 60.0,
    ) -> None:
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.cache_dir / "fetch_cache.sqlite"
        self.min_interval_sec = min_interval_sec
        self.timeout_sec = timeout_sec
        self._last_req_ts = 0.0
        self._conn = sqlite3.connect(self.db_path)
        self._init_db()
        self._httpx_client: Any = None
        try:
            import httpx

            self._httpx_client = httpx.Client(
                headers={"User-Agent": USER_AGENT},
                timeout=self.timeout_sec,
                follow_redirects=True,
            )
        except ImportError:
            self._httpx_client = None

    def close(self) -> None:
        if self._httpx_client is not None:
            self._httpx_client.close()
        self._conn.close()

    def _init_db(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS http_json_cache (
                url TEXT PRIMARY KEY,
                status_code INTEGER NOT NULL,
                body TEXT NOT NULL,
                fetched_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS doc_downloads (
                doc_key TEXT PRIMARY KEY,
                relpath TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                size_bytes INTEGER NOT NULL,
                fetched_at REAL NOT NULL
            );
            """
        )
        self._conn.commit()

    def _throttle(self) -> None:
        now = time.monotonic()
        elapsed = now - self._last_req_ts
        if elapsed < self.min_interval_sec:
            time.sleep(self.min_interval_sec - elapsed)
        self._last_req_ts = time.monotonic()

    def _http_get_bytes(self, url: str, accept: str = "*/*") -> tuple[int, bytes]:
        backoff = 2.0
        for attempt in range(6):
            self._throttle()
            try:
                if self._httpx_client is not None:
                    resp = self._httpx_client.get(url, headers={"Accept": accept})
                    code = resp.status_code
                    data = resp.content
                    retry_after = resp.headers.get("Retry-After")
                else:
                    req = urllib.request.Request(
                        url,
                        headers={"User-Agent": USER_AGENT, "Accept": accept},
                    )
                    try:
                        with urllib.request.urlopen(req, timeout=self.timeout_sec) as r:
                            code = r.status
                            data = r.read()
                            retry_after = r.headers.get("Retry-After")
                    except urllib.error.HTTPError as he:
                        code = he.code
                        data = he.read()
                        retry_after = he.headers.get("Retry-After") if he.headers else None

                if code in (429, 500, 502, 503, 504) and attempt < 5:
                    wait_s = float(retry_after) if retry_after and retry_after.isdigit() else backoff
                    time.sleep(min(wait_s, 60.0))
                    backoff *= 2.0
                    continue
                return code, data
            except Exception:
                if attempt == 5:
                    raise
                time.sleep(backoff)
                backoff *= 2.0
        raise RuntimeError(f"Unreachable retry loop for {url}")

    def get_json(self, url: str) -> tuple[int, Any]:
        row = self._conn.execute(
            "SELECT status_code, body FROM http_json_cache WHERE url = ?",
            (url,),
        ).fetchone()
        if row is not None:
            status_code, body_txt = row
            if status_code == 200:
                return status_code, json.loads(body_txt)
            if status_code == 404:
                return 404, None

        code, raw = self._http_get_bytes(url, accept="application/json")
        text = raw.decode("utf-8", errors="replace")
        if code == 200:
            parsed = json.loads(text)
            self._conn.execute(
                "INSERT OR REPLACE INTO http_json_cache (url, status_code, body, fetched_at) VALUES (?, ?, ?, ?)",
                (url, code, text, time.time()),
            )
            self._conn.commit()
            return 200, parsed
        if code == 404:
            self._conn.execute(
                "INSERT OR REPLACE INTO http_json_cache (url, status_code, body, fetched_at) VALUES (?, ?, ?, ?)",
                (url, 404, "null", time.time()),
            )
            self._conn.commit()
            return 404, None
        raise RuntimeError(f"HTTP {code} from {url}: {text[:300]}")

    def fetch_paged_titles(self, odata_filter: str, page_size: int = 100) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        skip = 0
        page_num = 0
        encoded_filter = urllib.parse.quote(odata_filter, safe="()'=")
        while True:
            url = (
                f"{BASE_API_URL}/Titles?$filter={encoded_filter}"
                f"&$orderby=id&$top={page_size}&$skip={skip}"
            )
            code, payload = self.get_json(url)
            if code != 200 or not payload:
                break
            batch = payload.get("value") or []
            if not batch:
                break
            results.extend(batch)
            page_num += 1
            if page_num % 50 == 0:
                print(f"[fetch] paged {len(results)} titles ({odata_filter})", flush=True)
            if len(batch) < page_size:
                break
            skip += len(batch)
        return results

    def lookup_title_by_exact_name(self, title_name: str) -> list[dict[str, Any]]:
        escaped = title_name.replace("'", "''")
        odata_filter = f"name eq '{escaped}'"
        encoded = urllib.parse.quote(odata_filter, safe="()'=")
        url = f"{BASE_API_URL}/Titles?$filter={encoded}&$top=10"
        code, payload = self.get_json(url)
        if code != 200 or not payload:
            return []
        return payload.get("value") or []

    def fetch_version_as_of(self, series_id: str, as_of_date: str) -> dict[str, Any] | None:
        url = f"{BASE_API_URL}/versions/find(titleid='{series_id}',asat={as_of_date})?$expand=documents"
        code, payload = self.get_json(url)
        if (
            code == 200
            and payload
            and _pick(payload, "RegisterId", "registerId")
            and (_pick(payload, "Documents", "documents") or [])
        ):
            return payload

        had_unregistered_current = bool(
            code == 200 and payload and not (_pick(payload, "Documents", "documents") or [])
        )
        for spec in ("Latest", "AsMade"):
            fb_url = (
                f"{BASE_API_URL}/Versions/Find(titleId='{series_id}',"
                f"asAtSpecification='{spec}')?$expand=documents"
            )
            fb_code, fb_payload = self.get_json(fb_url)
            if (
                fb_code == 200
                and fb_payload
                and (_pick(fb_payload, "Documents", "documents") or [])
            ):
                start_raw = str(_pick(fb_payload, "Start", "start") or "")
                if not start_raw or start_raw[:10] <= as_of_date:
                    if had_unregistered_current:
                        fb_payload = dict(fb_payload)
                        fb_payload["HasUnincorporatedAmendments"] = True
                    return fb_payload
        return None

    def _build_doc_url(self, series_id: str, doc: dict[str, Any], fmt_name: str) -> str:
        start_d = str(_pick(doc, "Start", "start"))[:10]
        retro_raw = _pick(doc, "RetrospectiveStart", "retrospectiveStart")
        retro_d = str(retro_raw)[:10] if retro_raw else start_d
        rect_ver = int(_pick(doc, "RectificationVersionNumber", "rectificationVersionNumber") or 0)
        utn = int(_pick(doc, "UniqueTypeNumber", "uniqueTypeNumber") or 0)
        vol = int(_pick(doc, "VolumeNumber", "volumeNumber") or 0)
        return (
            f"{BASE_API_URL}/documents(titleid='{series_id}',start={start_d},"
            f"retrospectivestart={retro_d},rectificationversionnumber={rect_ver},"
            f"type='Primary',uniqueTypeNumber={utn},volumeNumber={vol},format='{fmt_name}')"
        )

    def download_document(
        self,
        series_id: str,
        compilation_id: str,
        doc: dict[str, Any],
        dest_dir: Path,
    ) -> CompilationDoc | None:
        dest_dir.mkdir(parents=True, exist_ok=True)
        attempts: list[tuple[dict[str, Any], str, str]] = []
        is_epub = _pick(doc, "Format", "format") in (3, "3", "Epub") or (
            str(_pick(doc, "Extension", "extension") or "").lower() == ".epub"
        )
        if is_epub:
            attempts.append((doc, "Epub", ".epub"))
            for fb in doc.get("_fallback_words") or []:
                attempts.append((fb, "Word", ".docx"))
        else:
            attempts.append((doc, "Word", ".docx"))

        for cand_doc, fmt_name, ext in attempts:
            utn = int(_pick(cand_doc, "UniqueTypeNumber", "uniqueTypeNumber") or 0)
            vol = int(_pick(cand_doc, "VolumeNumber", "volumeNumber") or 0)
            rect_ver = int(
                _pick(cand_doc, "RectificationVersionNumber", "rectificationVersionNumber") or 0
            )
            start_d = str(_pick(cand_doc, "Start", "start"))[:10]
            retro_raw = _pick(cand_doc, "RetrospectiveStart", "retrospectiveStart")
            retro_d = str(retro_raw)[:10] if retro_raw else start_d
            doc_key = f"{series_id}:{compilation_id}:u{utn}:v{vol}:r{rect_ver}:{fmt_name}"
            rel_name = f"{series_id}_{compilation_id}_u{utn}_v{vol}_r{rect_ver}{ext}"
            target_file = dest_dir / rel_name

            cached = self._conn.execute(
                "SELECT relpath, sha256, size_bytes FROM doc_downloads WHERE doc_key = ?",
                (doc_key,),
            ).fetchone()
            if cached is not None and target_file.exists() and target_file.stat().st_size > 0:
                return CompilationDoc(
                    volume_number=vol,
                    unique_type_number=utn,
                    rectification_version=rect_ver,
                    format_name=fmt_name,
                    extension=ext,
                    start_date=start_d,
                    retrospective_start=retro_d,
                    size_in_bytes=int(cached[2]),
                    local_relpath=rel_name,
                    sha256=str(cached[1]),
                )

            url = self._build_doc_url(series_id, cand_doc, fmt_name)
            code, data = self._http_get_bytes(url)
            if code == 200 and len(data) >= 4 and data[:4] == b"PK\x03\x04":
                digest = hashlib.sha256(data).hexdigest()
                target_file.write_bytes(data)
                self._conn.execute(
                    "INSERT OR REPLACE INTO doc_downloads (doc_key, relpath, sha256, size_bytes, fetched_at) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (doc_key, rel_name, digest, len(data), time.time()),
                )
                self._conn.commit()
                return CompilationDoc(
                    volume_number=vol,
                    unique_type_number=utn,
                    rectification_version=rect_ver,
                    format_name=fmt_name,
                    extension=ext,
                    start_date=start_d,
                    retrospective_start=retro_d,
                    size_in_bytes=len(data),
                    local_relpath=rel_name,
                    sha256=digest,
                )
        return None


def harvest_snapshot(
    root_dir: Path,
    as_of_date: str,
    min_interval_sec: float = 0.45,
    include_sr_tombstones: bool = True,
    include_legislative_instruments: bool = False,
    limit_acts: int | None = None,
) -> Path:
    cache_dir = root_dir / "data" / "raw"
    snap_dir = root_dir / "data" / "snapshots" / as_of_date
    docs_dir = snap_dir / "docs"
    snap_dir.mkdir(parents=True, exist_ok=True)
    docs_dir.mkdir(parents=True, exist_ok=True)

    client = RegisterClient(cache_dir=cache_dir, min_interval_sec=min_interval_sec)
    try:
        raw_titles: dict[str, dict[str, Any]] = {}
        if include_legislative_instruments:
            for t in client.fetch_paged_titles("isPrincipal eq true", page_size=100):
                tid = _pick(t, "id", "Id")
                if tid:
                    raw_titles[str(tid)] = t
        else:
            for t in client.lookup_title_by_exact_name("Commonwealth of Australia Constitution Act"):
                tid = _pick(t, "id", "Id")
                if tid:
                    raw_titles[str(tid)] = t

            for t in client.fetch_paged_titles("isPrincipal eq true and seriesType eq 'Act'", page_size=100):
                tid = _pick(t, "id", "Id")
                if tid:
                    raw_titles[str(tid)] = t

            if include_sr_tombstones:
                for sr_type in ("SR", "SLI"):
                    for t in client.fetch_paged_titles(
                        f"isPrincipal eq true and seriesType eq '{sr_type}'",
                        page_size=100,
                    ):
                        tid = _pick(t, "id", "Id")
                        if tid and str(tid) not in raw_titles:
                            raw_titles[str(tid)] = t

        acts_by_id: dict[str, ActRecord] = {}
        for tid in sorted(raw_titles.keys()):
            rec = compute_act_record_as_of(raw_titles[tid], as_of_date)
            if rec is not None:
                acts_by_id[rec.series_id] = rec

        target_collections = (
            {"Act", "Constitution", "LegislativeInstrument"}
            if include_legislative_instruments
            else {"Act", "Constitution"}
        )
        in_force_targets = [
            rec
            for rec in acts_by_id.values()
            if rec.is_principal
            and rec.status_as_of == ActStatus.IN_FORCE
            and (rec.collection in target_collections or rec.series_type == "Act")
        ]
        in_force_targets.sort(key=lambda r: r.series_id)
        if limit_acts is not None:
            in_force_targets = in_force_targets[:limit_acts]

        compilations: list[CompilationRecord] = []
        skipped_no_doc: list[str] = []
        total = len(in_force_targets)
        print(
            f"[fetch] indexed={len(acts_by_id)} in_force_targets={total} "
            f"(include_li={include_legislative_instruments})",
            flush=True,
        )
        for idx, act in enumerate(in_force_targets, start=1):
            try:
                ver = client.fetch_version_as_of(act.series_id, as_of_date)
            except Exception as exc:
                print(f"[fetch] warn version error on {act.series_id}: {exc}", flush=True)
                skipped_no_doc.append(act.series_id)
                continue
            if not ver:
                skipped_no_doc.append(act.series_id)
                continue
            comp_id = str(_pick(ver, "RegisterId", "registerId") or act.series_id)
            comp_num = str(_pick(ver, "CompilationNumber", "compilationNumber") or "0")
            v_start = str(_pick(ver, "Start", "start") or "")[:10]
            v_uninc = bool(
                _pick(ver, "HasUnincorporatedAmendments", "hasUnincorporatedAmendments")
            )
            docs_raw = _pick(ver, "Documents", "documents") or []
            chosen_docs = select_primary_documents(docs_raw, as_of_date)
            downloaded: list[CompilationDoc] = []
            for cdoc in chosen_docs:
                try:
                    dl = client.download_document(act.series_id, comp_id, cdoc, docs_dir)
                except Exception as exc:
                    print(f"[fetch] warn doc error on {act.series_id}: {exc}", flush=True)
                    dl = None
                if dl is not None:
                    downloaded.append(dl)
            if not downloaded:
                skipped_no_doc.append(act.series_id)
                continue
            compilations.append(
                CompilationRecord(
                    series_id=act.series_id,
                    compilation_id=comp_id,
                    compilation_number=comp_num,
                    act_title=act.name,
                    start_date=v_start,
                    has_unincorporated_amendments=(act.has_unincorporated_amendments or v_uninc),
                    documents=tuple(downloaded),
                )
            )
            if idx % 100 == 0 or idx == total:
                print(
                    f"[fetch] {idx}/{total} in-force compilations downloaded "
                    f"(ok={len(compilations)} skipped={len(skipped_no_doc)})",
                    flush=True,
                )

        manifest = {
            "snapshot_date": as_of_date,
            "include_legislative_instruments": include_legislative_instruments,
            "indexed_series_count": len(acts_by_id),
            "in_force_target_count": len(in_force_targets),
            "downloaded_compilation_count": len(compilations),
            "skipped_series_ids": skipped_no_doc,
            "series_index": [acts_by_id[k].to_dict() for k in sorted(acts_by_id.keys())],
            "compilations": [c.to_dict() for c in compilations],
        }
        manifest_path = snap_dir / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return manifest_path
    finally:
        client.close()
