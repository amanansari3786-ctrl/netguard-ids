# Browser Detection Module
# Detects installed browsers and their history database locations.
#
# Safety:
#  - Read-only access only. Never modify or delete original databases.
#  - Handles missing browsers, inaccessible profiles, locked databases
#    and unsupported schemas with clear messages.
#  - Does not collect passwords, cookies, saved logins or auth secrets.
#  - All analysis is local. No network uploads.

from __future__ import annotations

import os
import shutil
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

# ---- Windows environment ---- #
APPDATA = os.environ.get("APPDATA")
LOCALAPPDATA = os.environ.get("LOCALAPPDATA")
USERPROFILE = os.environ.get("USERPROFILE")

# ---- Known browser install locations (Windows) ---- #
BROWSER_INSTALL_PATHS = {
    "google-chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "google-chrome-beta": r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "microsoft-edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "brave": r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
    "opera": r"C:\Program Files\Opera\launcher.exe",
    "vivaldi": r"C:\Program Files (x86)\Vivaldi\Application\vivaldi.exe",
}

# ---- Browser profile search suffixes (Windows) ---- #
BROWSER_PROFILE_SUFFIXES = {
    "google-chrome": "Google\\Chrome\\User Data",
    "google-chrome-beta": "Google\\Chrome\\User Data",
    "microsoft-edge": "Microsoft\\Edge\\User Data",
    "brave": "BraveSoftware\\Brave-Browser\\User Data",
    "opera": "Opera\\User Data",
    "vivaldi": "Vivaldi\\Application",
}

# Browser display names (user-facing)
BROWSER_DISPLAY_NAMES = {
    "google-chrome": "Google Chrome",
    "microsoft-edge": "Microsoft Edge",
    "brave": "Brave",
    "opera": "Opera",
    "vivaldi": "Vivaldi",
}

# Default profile name in each browser
DEFAULT_PROFILE = "Default"

# History database filename per browser
BROWSER_HISTORY_DB = {
    "google-chrome": "History",
    "microsoft-edge": "History",
    "brave": "History",
    "opera": "History",
    "vivaldi": "History",
}

# Security: which tables to read (ONLY history tables)
HISTORY_TABLES = {
    "google-chrome": {"urls", "visits"},
    "microsoft-edge": {"urls", "visits"},
    "brave": {"urls", "visits"},
    "opera": {"urls", "visits"},
    "vivaldi": {"urls", "visits"},
    "firefox": {"moz_places", "moz_historyvisits"},
}


@dataclass
class BrowserCapability:
    """One detected browser with its history database location."""
    name: str
    executable_path: str | None = None
    profile_paths: list[str] = field(default_factory=list)
    default_profile: str = DEFAULT_PROFILE
    db_filename: str = "History"
    supports_read_only: bool = True
    supports_backup_copy: bool = True
    error_message: str = ""
    verified: bool = False

    def is_valid(self) -> bool:
        return bool(self.profile_paths) and not self.error_message

    def __repr__(self):
        return f"<BrowserCapability name={self.name} profiles={len(self.profile_paths)} valid={self.is_valid()}>"


def _get_environment_paths() -> tuple[str, str]:
    """Return (appdata, localappdata) paths."""
    if APPDATA and os.path.isdir(APPDATA):
        return APPDATA, APPDATA
    if LOCALAPPDATA and os.path.isdir(LOCALAPPDATA):
        return LOCALAPPDATA, LOCALAPPDATA
    if USERPROFILE and os.path.isdir(USERPROFILE):
        return USERPROFILE, USERPROFILE
    return os.environ.get("USERPROFILE", ""), os.environ.get("LOCALAPPDATA", "")


def _is_chrome_profile_dir(name: str) -> bool:
    """
    Check if a directory under User Data is a real browser profile.

    Strategy:
      1. Exclude all known non-profile directories.
      2. Only include directories that contain a "Preferences" or "History"
         database file (true indicator of a browser profile).
    """
    if not name or name.startswith("."):
        return False

    # Standard default profile
    if name == "Default":
        return True

    # Named profiles
    if name.lower().startswith("profile"):
        return True

    # Explicit non-profile exclusion
    NON_PROFILE_DIRS = {
        "ActorSafetyLists", "AmountExtractionHeuristicRegexes", "BrowserMetrics",
        "CaptchaProviders", "CertificateRevocation", "Crashpad", "CrashpadMetrics",
        "Crowd Deny", "component_crx_cache", "extensions_crx_cache", "FirstRun",
        "FirstPartySetsPreloaded", "GPUPersistentCache", "GrShaderCache",
        "hyphen-data", "LocalTraces", "MEIPreload", "OnDeviceHeadSuggestModel",
        "OptGuideOnDeviceModel", "OptGuidePredictionModels",
        "optimization_guide_model_store", "OriginTrials", "PKIMetadata",
        "PrivacySandboxAttestationsPreloaded", "segmentation_platform",
        "ShaderCache", "SSLErrorAssistant", "Subresource Filter", "System Profile",
        "TrustTokenKeyCommitments", "WasmTtsEngine", "WidevineCdm", "ZxcvbnData",
        "LastBrowser", "LastVersion", "PreferredApps", "trusted_vault.pb",
        "variations", "VariationsSafeSeedV2", "VariationsSeedV2",
        "collaboration_db", "chrome_cart_db", "commerce_subscription_db",
        "DataSharing", "DIPS", "discount_infos_db", "discounts_db",
        "DNR Extension Rules", "Extension Rules", "Extension Scripts",
        "Extension State", "Favicons", "Feature Engagement Tracker", "GCM Store",
        "GPUCache", "heavy_ad_intervention_opt_out.db", "LocalExtensionSettings",
        "LocalStorage", "Network", "NetworkActionPredictor",
        "optimization_guide_hint_cache_store", "parcel_tracking_db",
        "PersistentOriginTrials", "PlatformNotifications", "SessionStorage",
        "Sessions", "Sessions_Encrypted", "SharedDictionary", "shared_proto_db",
        "Shortcuts", "SiteCharacteristicsDatabase", "Storage", "SyncData",
        "SyncExtensionSettings", "TopSites", "VideoDecodeStats",
        "WebApplications", "WebData", "WebStorage", "blob_storage", "SkipList",
        "Sync", "Wallet", "ont_device_head_suggest_model",
        "OriginTrialsPreallocated", "SafeBrowsing", "First LaunchAfterInstallation",
        "DevToolsActivePort", "lockfile", "Functional SAN Data",
        "en-US-10-1.bdic", "VariationsRuntimeSeedV2", "Functional SAN Data-wal",
        "ProvenanceData", "ProvenanceDataAllowList", "ProvenanceDataTensors",
        "Trust Protection Lists", "Speech Recognition", "SmartScreen",
        "Web Notifications Deny List", "Well Known Domains",
        "WorkspacesNavigationComponent", "Search", "Search 2",
    }

    if name in NON_PROFILE_DIRS:
        return False

    # Also check if the directory (named by `name`) contains a
    # Preferences or History file. This is the strongest signal.
    try:
        base_path = os.path.join(LOCALAPPDATA, "Google", "Chrome", "User Data", name)
        profile_entries = os.listdir(base_path)
    except OSError:
        return False

    has_preferences = "Preferences" in profile_entries
    has_history = "History" in profile_entries

    return has_preferences or has_history


def get_chrome_profile_paths() -> list[str]:
    """Return list of Chrome profile paths under LocalAppData."""
    localapp = LOCALAPPDATA or ""
    if not localapp:
        return []
    base = os.path.join(localapp, "Google", "Chrome", "User Data")
    if not os.path.isdir(base):
        return []
    profiles = []
    for entry in os.listdir(base):
        if _is_chrome_profile_dir(entry):
            profiles.append(os.path.join(base, entry))
    return profiles


def get_edge_profile_paths() -> list[str]:
    """Return list of Edge profile paths."""
    localapp = LOCALAPPDATA or ""
    if not localapp:
        return []
    base = os.path.join(localapp, "Microsoft", "Edge", "User Data")
    if not os.path.isdir(base):
        return []
    profiles = []
    for entry in os.listdir(base):
        if _is_chrome_profile_dir(entry):
            profiles.append(os.path.join(base, entry))
    return profiles


def get_brave_profile_paths() -> list[str]:
    """Return list of Brave profile paths."""
    localapp = LOCALAPPDATA or ""
    if not localapp:
        return []
    base = os.path.join(localapp, "BraveSoftware", "Brave-Browser", "User Data")
    if not os.path.isdir(base):
        return []
    profiles = []
    for entry in os.listdir(base):
        if _is_chrome_profile_dir(entry):
            profiles.append(os.path.join(base, entry))
    return profiles


def get_opera_profile_paths() -> list[str]:
    """Return list of Opera profile paths."""
    localapp = LOCALAPPDATA or ""
    if not localapp:
        return []
    base = os.path.join(localapp, "Opera", "User Data")
    if not os.path.isdir(base):
        return []
    profiles = []
    for entry in os.listdir(base):
        if _is_chrome_profile_dir(entry):
            profiles.append(os.path.join(base, entry))
    return profiles


def get_vivaldi_profile_paths() -> list[str]:
    """Return list of Vivaldi profile paths."""
    localapp = LOCALAPPDATA or ""
    if not localapp:
        return []
    base = os.path.join(localapp, "Vivaldi", "Application")
    if not os.path.isdir(base):
        return []
    profiles = []
    for entry in os.listdir(base):
        if _is_chrome_profile_dir(entry):
            profiles.append(os.path.join(base, entry))
    return profiles


def get_profile_db_path(profile_path: str, db_name: str) -> str | None:
    """Return the full path to the history database for a profile."""
    db_path = os.path.join(profile_path, db_name)
    if os.path.isfile(db_path):
        return db_path
    return None


def get_chromium_db_path(profile_path: str, db_name: str = "History") -> str | None:
    """Return the History database path for Chromium-family browsers."""
    return get_profile_db_path(profile_path, db_name)


def get_firefox_db_path(profile_path: str, db_name: str = "places.sqlite") -> str | None:
    """Return the places.sqlite path for Firefox."""
    return get_profile_db_path(profile_path, db_name)


def get_firefox_profile_paths() -> list[str]:
    """Return Firefox profile paths (classic install and Microsoft Store / MSIX)."""
    localapp = LOCALAPPDATA or ""
    candidates = []
    if localapp:
        # Classic desktop Firefox
        candidates.append(os.path.join(localapp, "Mozilla", "Firefox", "Profiles"))
    # Microsoft Store (MSIX) Firefox keeps its profile inside %LOCALAPPDATA%\Packages
    packages = os.path.join(localapp, "Packages") if localapp else ""
    if packages and os.path.isdir(packages):
        try:
            for entry in os.listdir(packages):
                if entry.startswith("Mozilla.Firefox_"):
                    candidates.append(os.path.join(
                        packages, entry, "LocalCache", "Roaming", "Mozilla", "Firefox", "Profiles"))
        except OSError:
            pass
    profiles = []
    for base in candidates:
        if not os.path.isdir(base):
            continue
        try:
            entries = os.listdir(base)
        except OSError:
            continue
        for entry in entries:
            if (entry.endswith(".default") or entry.endswith(".default-release")
                    or ".Profile" in entry):
                path = os.path.join(base, entry)
                if os.path.isfile(os.path.join(path, "places.sqlite")):
                    profiles.append(path)
    return profiles


def detect_installed_browsers() -> list[BrowserCapability]:
    """
    Detect installed browsers and their history database locations.

    Returns a list of BrowserCapability objects, one per installed browser.
    Each capability includes the path to the history database.

    Safety: This is read-only. It does NOT open or modify any database.
    """
    browsers: list[BrowserCapability] = []
    localapp = LOCALAPPDATA or ""

    # ---- Chrome ----
    chrome_path = BROWSER_INSTALL_PATHS.get("google-chrome")
    if chrome_path and os.path.isfile(chrome_path):
        profiles = get_chrome_profile_paths()
        if profiles:
            browsers.append(
                BrowserCapability(
                    name="Google Chrome",
                    executable_path=chrome_path,
                    profile_paths=profiles,
                    db_filename=BROWSER_HISTORY_DB["google-chrome"],
                    supports_read_only=True,
                    supports_backup_copy=True,
                )
            )
    elif chrome_path and not os.path.isfile(chrome_path):
        browsers.append(
            BrowserCapability(
                name="Google Chrome",
                executable_path=chrome_path,
                profile_paths=[],
                db_filename=BROWSER_HISTORY_DB["google-chrome"],
                error_message=f"Chrome executable not found at {chrome_path}",
            )
        )

    # ---- Edge ----
    edge_path = BROWSER_INSTALL_PATHS.get("microsoft-edge")
    if edge_path and os.path.isfile(edge_path):
        profiles = get_edge_profile_paths()
        if profiles:
            browsers.append(
                BrowserCapability(
                    name="Microsoft Edge",
                    executable_path=edge_path,
                    profile_paths=profiles,
                    db_filename=BROWSER_HISTORY_DB["microsoft-edge"],
                    supports_read_only=True,
                    supports_backup_copy=True,
                )
            )

    # ---- Brave ---- (Program Files ya per-user AppData dono jagah dekho)
    brave_path = BROWSER_INSTALL_PATHS.get("brave")
    if not (brave_path and os.path.isfile(brave_path)) and localapp:
        local_brave = os.path.join(
            localapp, "BraveSoftware", "Brave-Browser", "Application", "brave.exe")
        if os.path.isfile(local_brave):
            brave_path = local_brave
    if brave_path and os.path.isfile(brave_path):
        profiles = get_brave_profile_paths()
        browsers.append(
            BrowserCapability(
                name="Brave",
                executable_path=brave_path,
                profile_paths=profiles,
                db_filename=BROWSER_HISTORY_DB["brave"],
                supports_read_only=True,
                supports_backup_copy=True,
                error_message=("" if profiles else
                               "Brave installed, but no history profile found yet. "
                               "Open Brave once, or paste its profile folder path manually."),
            )
        )

    # ---- Opera ----
    opera_path = BROWSER_INSTALL_PATHS.get("opera")
    if opera_path and os.path.isfile(opera_path):
        profiles = get_opera_profile_paths()
        if profiles:
            browsers.append(
                BrowserCapability(
                    name="Opera",
                    executable_path=opera_path,
                    profile_paths=profiles,
                    db_filename=BROWSER_HISTORY_DB["opera"],
                    supports_read_only=True,
                    supports_backup_copy=True,
                )
            )

    # ---- Vivaldi ----
    vivaldi_path = BROWSER_INSTALL_PATHS.get("vivaldi")
    if vivaldi_path and os.path.isfile(vivaldi_path):
        profiles = get_vivaldi_profile_paths()
        if profiles:
            browsers.append(
                BrowserCapability(
                    name="Vivaldi",
                    executable_path=vivaldi_path,
                    profile_paths=profiles,
                    db_filename=BROWSER_HISTORY_DB["vivaldi"],
                    supports_read_only=True,
                    supports_backup_copy=True,
                )
            )

    return browsers
