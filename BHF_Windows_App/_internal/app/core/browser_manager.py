# Browser Manager — Coordinates all browser adapter modules.
#
# Responsibilities:
#  - Detect installed browsers
#  - Let user select a browser and profile
#  - Read history using the appropriate adapter
#  - Normalize to common record format
#  - Attach source browser and profile metadata
#  - Handle errors gracefully with clear messages
#  - Use read-only access and safe temporary database copies

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from app.browser_detection import (
    BrowserCapability,
    detect_installed_browsers,
    get_chrome_profile_paths,
    get_edge_profile_paths,
    get_brave_profile_paths,
    get_opera_profile_paths,
    get_vivaldi_profile_paths,
    get_firefox_profile_paths,
)
from app.adapters.chromium import read_chromium_history, inspect_chromium_schema
from app.adapters.firefox import read_firefox_history, inspect_firefox_schema


@dataclass
class BrowserResult:
    """Result of a browser history import."""
    name: str
    profile_path: str
    profile_name: str
    records: list[dict]
    success: bool
    error: str = ""
    source_browser: str = ""
    source_profile: str = ""
    db_path: str = ""


@dataclass
class ImportSession:
    """A complete import session with the user's consent."""
    source_browser: str
    source_profile: str
    db_path: str
    records: list[dict]
    result: list[dict] = field(default_factory=list)


class BrowserManager:
    """
    Manages browser detection, profile selection, and history import.
    """

    def __init__(self):
        self.installed_browsers: list[BrowserCapability] = []
        self.firefox_profiles: list[str] = []
        self.selected_browser: str | None = None
        self.selected_profile: str | None = None
        self.current_result: BrowserResult | None = None

    def detect_all(self) -> list[BrowserCapability]:
        """Detect all installed browsers."""
        self.installed_browsers = detect_installed_browsers()
        return self.installed_browsers

    def get_browser_profiles(self, browser_name: str) -> list[str]:
        """Get all profile paths for a given browser."""
        browser = next((b for b in self.installed_browsers if b.name == browser_name), None)
        if browser:
            return browser.profile_paths
        return []

    def get_firefox_profiles(self) -> list[str]:
        """Get Firefox profile paths."""
        return get_firefox_profile_paths()

    def get_profile_db_paths(self, browser_name: str) -> list[str]:
        """Get all history database paths for a given browser."""
        browser = next((b for b in self.installed_browsers if b.name == browser_name), None)
        if browser:
            db_paths = []
            for profile in browser.profile_paths:
                db_path = os.path.join(profile, browser.db_filename)
                if os.path.isfile(db_path):
                    db_paths.append(db_path)
            return db_paths
        return []

    def _normalize_records(
        self,
        records: list[dict],
        source_browser: str,
        source_profile: str,
    ) -> list[dict]:
        """
        Normalize raw records to the common record format.
        """
        normalized = []
        for rec in records:
            if isinstance(rec, dict) and "error" in rec:
                continue
            if isinstance(rec, dict) and "note" in rec:
                continue
            if not isinstance(rec, dict):
                continue

            url = str(rec.get("url", "")).strip()
            if not url:
                continue

            normalized.append({
                "url": url,
                "title": str(rec.get("title", "Unknown") or "Unknown").strip(),
                "timestamp": str(rec.get("timestamp", "") or "").strip(),
                "domain": str(rec.get("domain", "") or "").strip(),
                "source_browser": source_browser,
                "source_profile": source_profile,
            })
        return normalized

    def import_browser_history(
        self,
        browser_name: str,
        profile_path: str,
        db_name: str,
        max_records: int = 50000,
        on_progress: Optional[Callable[[str], None]] = None,
    ) -> BrowserResult:
        """
        Import history from a specific browser profile.

        Returns a BrowserResult object with normalized records.
        """
        # Verify schema before importing
        if browser_name in ("Google Chrome", "Microsoft Edge", "Brave", "Opera", "Vivaldi"):
            db_path = os.path.join(profile_path, db_name)
            if not os.path.isfile(db_path):
                return BrowserResult(
                    name=browser_name,
                    profile_path=profile_path,
                    profile_name=os.path.basename(profile_path),
                    records=[],
                    success=False,
                    error="History database not found",
                    source_browser=browser_name,
                    source_profile=os.path.basename(profile_path),
                    db_path=db_path,
                )

            schema = inspect_chromium_schema(db_path)
            if not schema["ok"]:
                return BrowserResult(
                    name=browser_name,
                    profile_path=profile_path,
                    profile_name=os.path.basename(profile_path),
                    records=[],
                    success=False,
                    error=schema.get("error", "Cannot read database"),
                    source_browser=browser_name,
                    source_profile=os.path.basename(profile_path),
                    db_path=db_path,
                )

            if "urls" not in schema["tables"] or "visits" not in schema["tables"]:
                return BrowserResult(
                    name=browser_name,
                    profile_path=profile_path,
                    profile_name=os.path.basename(profile_path),
                    records=[],
                    success=False,
                    error="Incompatible history database schema",
                    source_browser=browser_name,
                    source_profile=os.path.basename(profile_path),
                    db_path=db_path,
                )

            # Read history using the Chromium adapter
            records = read_chromium_history(
                profile_path,
                db_name,
                max_records,
                on_progress,
            )

        elif browser_name == "Mozilla Firefox":
            db_path = os.path.join(profile_path, "places.sqlite")
            if not os.path.isfile(db_path):
                return BrowserResult(
                    name=browser_name,
                    profile_path=profile_path,
                    profile_name=os.path.basename(profile_path),
                    records=[],
                    success=False,
                    error="places.sqlite database not found",
                    source_browser=browser_name,
                    source_profile=os.path.basename(profile_path),
                    db_path=db_path,
                )

            schema = inspect_firefox_schema(db_path)
            if not schema["ok"]:
                return BrowserResult(
                    name=browser_name,
                    profile_path=profile_path,
                    profile_name=os.path.basename(profile_path),
                    records=[],
                    success=False,
                    error=schema.get("error", "Cannot read database"),
                    source_browser=browser_name,
                    source_profile=os.path.basename(profile_path),
                    db_path=db_path,
                )

            if "moz_places" not in schema["tables"] or "moz_historyvisits" not in schema["tables"]:
                return BrowserResult(
                    name=browser_name,
                    profile_path=profile_path,
                    profile_name=os.path.basename(profile_path),
                    records=[],
                    success=False,
                    error="Incompatible history database schema",
                    source_browser=browser_name,
                    source_profile=os.path.basename(profile_path),
                    db_path=db_path,
                )

            records = read_firefox_history(profile_path, max_records, on_progress)

        else:
            return BrowserResult(
                name=browser_name,
                profile_path=profile_path,
                profile_name=os.path.basename(profile_path),
                records=[],
                success=False,
                error=f"Unsupported browser: {browser_name}",
                source_browser=browser_name,
                source_profile=os.path.basename(profile_path),
            )

        # Filter out error/limit-note entries
        clean_records = []
        for rec in records:
            if isinstance(rec, dict):
                if "error" in rec or "note" in rec:
                    continue
                if any(k in rec for k in ("url", "title", "timestamp", "domain")):
                    clean_records.append(rec)

        # Normalize
        normalized = self._normalize_records(clean_records, browser_name, os.path.basename(profile_path))

        result = BrowserResult(
            name=browser_name,
            profile_path=profile_path,
            profile_name=os.path.basename(profile_path),
            records=normalized,
            success=len(normalized) > 0,
            error="No records found" if len(normalized) == 0 else "",
            source_browser=browser_name,
            source_profile=os.path.basename(profile_path),
            db_path=db_path,
        )

        self.current_result = result
        return result

    def get_import_session(self) -> ImportSession:
        """Get the current import session."""
        if self.current_result is None:
            return ImportSession(
                source_browser="",
                source_profile="",
                db_path="",
                records=[],
            )
        return ImportSession(
            source_browser=self.current_result.source_browser,
            source_profile=self.current_result.source_profile,
            db_path=self.current_result.db_path,
            records=self.current_result.records,
        )

    def clear(self):
        """Clear the current import session."""
        self.current_result = None

    def get_session_db_path(self) -> str:
        """Get the database path from the current session."""
        if self.current_result:
            return self.current_result.db_path
        return ""

    def _safe_import_chromium(self, profile_path: str, db_name: str) -> list[dict]:
        """Import history from a Chromium-family browser profile (read-only).
        Wraps import_browser_history and returns a flat list of normalised records.
        """
        result = self.import_browser_history(
            browser_name="Google Chrome",
            profile_path=profile_path,
            db_name=db_name,
            max_records=50000,
        )
        return list(result.records or [])

    def _safe_import_firefox(self, profile_path: str) -> list[dict]:
        """Import history from a Firefox profile (read-only).
        Wraps import_browser_history and returns a flat list of normalised records.
        """
        result = self.import_browser_history(
            browser_name="Mozilla Firefox",
            profile_path=profile_path,
            db_name="places.sqlite",
            max_records=50000,
        )
        return list(result.records or [])


def normalize_records(records: list[dict]) -> list[dict]:
    """Normalize records to the common format (standalone utility)."""
    normalized = []
    for rec in records:
        if isinstance(rec, dict) and "error" in rec:
            continue
        if isinstance(rec, dict) and "note" in rec:
            continue
        if not isinstance(rec, dict):
            continue

        url = str(rec.get("url", "")).strip()
        if not url:
            continue

        normalized.append({
            "url": url,
            "title": str(rec.get("title", "Unknown") or "Unknown").strip(),
            "timestamp": str(rec.get("timestamp", "") or "").strip(),
            "domain": str(rec.get("domain", "") or "").strip(),
            "source_browser": rec.get("source_browser", ""),
            "source_profile": rec.get("source_profile", ""),
        })
    return normalized
