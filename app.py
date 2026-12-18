"""JAMINBI mobile-first dashboard. Displays only verified local fixture/odds snapshots."""
from __future__ import annotations
import csv
import json
from pathlib import Path
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from odds_matching import match_event_to_fixture
from oddsrelay import normalize_raw_events
from odds_comparison import compare_bookmaker_prices
from odds_snapshot import prepare_snapshot
import streamlit as st

ROOT = Path(__file__).resolve().parent
FIXTURE_FILE = ROOT / "data" / "fixtures.csv"
ODDS_CACHE_FILE = ROOT / "oddsrelay" / "international_soccer_odds.json"
EAT = ZoneInfo("Africa/Kampala")

st.set_page_config(page_title="JAMINBI | Football Intelligence", page_icon="⚽", layout="wide")

st.markdown("""
<style>
.block-container {max-width: 1100px; padding-top: 1.2rem; padding-bottom: 2rem;}
[data-testid="stMetric"] {background: rgba(120,120,120,.08); padding: 14px; border-radius: 12px;}
.jaminbi-note {padding: 12px 14px; border: 1px solid rgba(128,128,128,.3); border-radius: 12px;}
</style>
""", unsafe_allow_html=True)

def load_fixtures():
    if not FIXTURE_FILE.exists():
        return [], "No verified fixture file is installed yet."
    try:
        with FIXTURE_FILE.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        required = {"fixture_id", "competition", "date", "home_team", "away_team", "status"}
        if rows and not required.issubset(rows[0]):
            return [], "Fixture file is missing required columns; data withheld."
        return rows, None
    except (OSError, csv.Error, UnicodeError) as exc:
        return [], f"Could not read fixture data: {exc}"

def get_odds_payload():
    """Prefer a validated session upload; otherwise read the optional local snapshot."""
    uploaded = st.session_state.get("jaminbi_uploaded_odds_snapshot")
    if isinstance(uploaded, dict):
        return uploaded
    if not ODDS_CACHE_FILE.exists():
        return None
    try:
        with ODDS_CACHE_FILE.open(encoding="utf-8") as f:
            payload = json.load(f)
        return payload if isinstance(payload, dict) else None
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError):
        return None


def load_odds_feed_status():
    """Return truthful metadata for the active imported odds snapshot."""
    payload = get_odds_payload()
    if payload is None:
        return None
    try:
        meta = payload.get("meta", {})
        if not isinstance(meta, dict):
            return None
        meta = payload.get("meta", {})
        if not isinstance(meta, dict):
            return None
        return {
            "imported": meta.get("imported_event_count", len(payload.get("data", []))),
            "provider_total": meta.get("total"),
            "processed_at": meta.get("processed_at"),
            "has_more": bool(meta.get("next_cursor")),
        }
    except (TypeError, ValueError):
        return None

def load_matched_odds(fixture):
    """Read a validated session upload or local cache; never makes a network request."""
    payload = get_odds_payload()
    if payload is None:
        return [], "No OddsRelay snapshot has been imported."
    try:
        events = payload.get("data", [])
        if not isinstance(events, list):
            return [], "Odds cache format is invalid; prices withheld."
        event = match_event_to_fixture(fixture, events)
        if event is None:
            return [], "No unique exact team/kickoff match found in the odds cache."
        normalized = normalize_raw_events([event]).get(str(event.get("id")), [])
        fresh = []
        now = datetime.now(timezone.utc)
        for quote in normalized:
            stamp = quote.get("last_update")
            try:
                updated = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
                if updated.tzinfo is None:
                    continue
                age_seconds = (now - updated.astimezone(timezone.utc)).total_seconds()
            except (TypeError, ValueError):
                continue
            if 0 <= age_seconds <= 6 * 60 * 60:
                fresh.append(quote)
        if not fresh:
            return [], "Matched event has no verified bookmaker prices updated within 6 hours."
        return fresh, None
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError):
        return [], "Odds cache could not be read safely; prices withheld."


def kickoff_label(row):
    raw = row.get("kickoff_eat") or row.get("date") or ""
    if not raw:
        return "Kickoff not supplied"
    try:
        value = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if value.tzinfo is None:
            return raw + " (timezone not verified)"
        return value.astimezone(EAT).strftime("%d %b %Y, %I:%M %p EAT")
    except ValueError:
        return raw

st.title("⚽ JAMINBI")
st.caption("Football data intelligence · Evidence before predictions · East Africa Time")
st.markdown('<div class="jaminbi-note">VALUE OPPORTUNITY SCREENING · No bet placement · No invented fixtures or prices</div>', unsafe_allow_html=True)

with st.expander("Import saved OddsRelay odds (no API call)", expanded=False):
    st.caption("Upload a raw JSON response you already have. This does not contact OddsRelay or spend credits. Uploaded data remains in this browser session.")
    uploaded_odds = st.file_uploader("OddsRelay raw JSON file", type=["json"], key="jaminbi_odds_upload")
    if uploaded_odds is not None:
        try:
            parsed_upload = json.loads(uploaded_odds.getvalue().decode("utf-8"))
            validated_upload = prepare_snapshot(parsed_upload)
            st.session_state["jaminbi_uploaded_odds_snapshot"] = validated_upload
            st.success(f"Validated {validated_upload['meta']['imported_event_count']} unique events for this session.")
        except (UnicodeError, json.JSONDecodeError, ValueError, TypeError) as exc:
            st.error(f"Snapshot rejected; existing odds data remains unchanged. {exc}")
    if st.button("Clear uploaded odds from this session"):
        st.session_state.pop("jaminbi_uploaded_odds_snapshot", None)
        st.rerun()

fixtures, load_error = load_fixtures()
today = datetime.now(EAT).date()
def parsed_date(row):
    try:
        return datetime.fromisoformat((row.get("kickoff_eat") or row.get("date") or "").replace("Z","+00:00")).date()
    except ValueError:
        return None

upcoming = [r for r in fixtures if str(r.get("status","")).lower() in {"scheduled","upcoming","not started","ns","not_started"}]
played = [r for r in fixtures if str(r.get("status","")).lower() in {"finished","ft","complete","completed"}]
live = [r for r in fixtures if str(r.get("status","")).lower() in {"live","in play","1h","2h","ht"}]

a,b,c,d = st.columns(4)
a.metric("Fixtures", len(fixtures))
b.metric("Played Matches", len(played))
c.metric("Upcoming Matches", len(upcoming))
d.metric("Live Matches", len(live))

st.subheader("Fixtures")
st.caption("Main match selector · Today's and upcoming matches appear here when verified fixture data is connected.")

feed_status = load_odds_feed_status()
if feed_status:
    imported = feed_status.get("imported")
    provider_total = feed_status.get("provider_total")
    if feed_status.get("has_more") and isinstance(imported, int) and isinstance(provider_total, int):
        st.warning(
            f"PARTIAL ODDS FEED — {imported:,} eligible events imported from one page; "
            f"the provider reports {provider_total:,} total events. More pages are available "
            "but have not been fetched. Prices shown below are limited to this snapshot."
        )
    elif isinstance(imported, int):
        st.info(f"ODDS SNAPSHOT — {imported:,} eligible events are stored locally.")
    if feed_status.get("processed_at"):
        st.caption(f"Odds snapshot processed: {feed_status['processed_at']} (UTC).")
if load_error:
    st.info(load_error)
if not fixtures:
    st.warning("Fixture feed not connected. No matches are displayed until a verified provider supplies them.")
else:
    ordered = sorted(fixtures, key=lambda r: (parsed_date(r) is None, parsed_date(r) or today))
    for row in ordered:
        status = str(row.get("status") or "Unknown").upper()
        with st.container(border=True):
            left, right = st.columns([3,1])
            left.markdown(f"**{row.get('home_team','Unknown')} vs {row.get('away_team','Unknown')}**")
            left.caption(f"{row.get('competition','Competition not supplied')} · {kickoff_label(row)}")
            right.write(status)
            quotes, odds_error = load_matched_odds(row)
            if quotes:
                comparison = compare_bookmaker_prices(quotes)
                best_count = sum(1 for item in comparison if item["best_price"])
                right.caption(f"{len(quotes)} fresh quotes · {best_count} best-price rows · model inputs still required")
            else:
                right.caption("NO BET · odds unavailable")

st.divider()
st.subheader("Popular Matches · Predictions")
st.info("NO BET — no verified xG/team-strength inputs, current bookmaker prices, or independently calibrated probabilities are connected. JAMINBI will show a value opportunity only after all required inputs pass freshness and quality checks.")
st.subheader("Match analysis")
if fixtures:
    labels = [f"{r.get('home_team','?')} vs {r.get('away_team','?')} · {kickoff_label(r)}" for r in fixtures]
    selected = st.selectbox("Select a fixture to inspect", range(len(fixtures)), format_func=lambda i: labels[i])
    match = fixtures[selected]
    st.write(f"**Competition:** {match.get('competition','Not supplied')}")
    st.write(f"**Status:** {match.get('status','Unknown')}")
    quotes, odds_error = load_matched_odds(match)
    st.write("**Current decision:** NO BET.")
    if quotes:
        st.write("**Fresh bookmaker price comparison**")
        comparison = compare_bookmaker_prices(quotes)
        st.caption("Best price is marked for each market and selection. This is price comparison only, not a prediction or bet recommendation.")
        st.dataframe(comparison, use_container_width=True, hide_index=True)
    else:
        st.caption(odds_error or "No verified bookmaker prices available.")
    st.write("**Still required:** verified home/away xG or calibrated team-strength inputs and independent model validation. No probability, edge, or recommended stake is generated while these inputs are missing.")
else:
    st.caption("Select a match here once the verified fixture feed is configured.")

st.caption("JAMINBI is an analytical research tool, not financial advice. No bet is placed by this dashboard; every opportunity must pass data-quality, value, and model-validation checks.")
