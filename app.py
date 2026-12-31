"""Open When You Need Me — Main Streamlit application entry point.

A personalised New Year 2027 vintage stationery gift from Priyam to Muthu (Muthe).
Run locally with: streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

from components.cards import render_footer_whisper
from components.navigation import render_navigation, render_top_navbar
from components.notifications import render_banner
from services.authentication import is_authenticated
from services.database import init_db
from utils.config import ASSETS_DIR, get_settings
from views.auth import render_auth_screen
from views.future_me import render_future_me_page
from views.home import render_home_page
from views.little_wins import render_little_wins_page
from views.monthly_letters import render_monthly_letters_page
from views.open_when import render_open_when_page
from views.quiet_corner import render_quiet_corner_page
from views.tasks import render_tasks_page
from views.through_my_eyes import render_through_my_eyes_page

st.set_page_config(
    page_title="Open When You Need Me",
    page_icon="✉",
    layout="wide",
    initial_sidebar_state="auto",
)


def _inject_styles() -> None:
    css_path = ASSETS_DIR / "styles.css"
    if css_path.exists():
        css = css_path.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def _dispatch_page(page_key: str, settings) -> None:
    routes = {
        "Home": render_home_page,
        "Open When": render_open_when_page,
        "My Little Steps": render_tasks_page,
        "Little Wins": render_little_wins_page,
        "Quiet Corner": render_quiet_corner_page,
        "Through My Eyes": render_through_my_eyes_page,
        "Monthly Letters": render_monthly_letters_page,
        "Future Me": render_future_me_page,
    }
    renderer = routes.get(page_key, render_home_page)
    renderer(settings)


def main() -> None:
    _inject_styles()
    settings = get_settings()
    init_db(settings.database_url)

    # Strict server-side authentication gate before rendering any protected view
    if not is_authenticated(
        st.session_state,
        settings.app_password_hash,
        allow_unauthenticated_local=settings.allow_unauthenticated_local,
    ):
        render_auth_screen(settings)
        return

    if not settings.auth_configured and settings.allow_unauthenticated_local:
        render_banner(
            "Local preview mode: authentication is currently bypassed because APP_PASSWORD_HASH "
            "is empty and ALLOW_UNAUTHENTICATED_LOCAL=true. Set APP_PASSWORD_HASH before deploying.",
            variant="gold",
        )

    active_page = render_navigation(
        auth_enabled=settings.auth_configured,
        recipient_name=settings.recipient_name,
    )
    render_top_navbar(auth_enabled=settings.auth_configured)
    _dispatch_page(active_page, settings)
    render_footer_whisper(settings.sender_name)


if __name__ == "__main__":
    main()
