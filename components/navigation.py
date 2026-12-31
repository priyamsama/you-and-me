"""Mobile-friendly navigation helper for Open When You Need Me."""

from __future__ import annotations

import streamlit as st

from services.authentication import logout_session
from utils.content_loader import load_svg

PAGES: tuple[tuple[str, str, str], ...] = (
    ("Home", "Home", "✦"),
    ("Open When", "Open When", "✉"),
    ("My Little Steps", "My Little Steps", "✎"),
    ("Little Wins", "Little Wins", "❀"),
    ("Quiet Corner", "Quiet Corner", "☾"),
    ("Through My Eyes", "Through My Eyes", "✧"),
    ("Monthly Letters", "Monthly Letters", "◈"),
    ("Future Me", "Future Me", "⧗"),
)

PAGE_KEYS = [p[0] for p in PAGES]


def init_navigation_state() -> None:
    query_value = st.query_params.get("mobile_page")
    query_page = query_value if query_value in PAGE_KEYS else "Home"
    previous_query_page = st.session_state.get("_last_mobile_page_query")
    current_page = st.session_state.get("current_page", "Home")

    # A changed URL value comes from browser back/forward or a shared link.
    # Otherwise keep a page change made by one of the app's own buttons.
    if previous_query_page is None and query_value:
        current_page = query_page
    elif previous_query_page is not None and query_page != previous_query_page:
        current_page = query_page

    if current_page not in PAGE_KEYS:
        current_page = "Home"

    st.session_state["current_page"] = current_page
    st.session_state["mobile_page"] = current_page
    st.session_state["_last_mobile_page_query"] = query_page


def navigate_to(page_key: str) -> None:
    """Safely switch active page and trigger rerun."""
    if page_key in PAGE_KEYS:
        st.session_state["current_page"] = page_key
        st.session_state["mobile_page"] = page_key
        st.rerun()


def render_navigation(auth_enabled: bool = True, recipient_name: str = "Muthe") -> str:
    """Render the desktop sidebar navigation."""
    init_navigation_state()
    current = st.session_state["current_page"]
    moon_svg = load_svg("moon_stars.svg")

    with st.sidebar:
        st.markdown(
            f"""
            <div class="sidebar-brand">
                <div style="width:92px;margin:0 auto 0.35rem;opacity:0.9;">{moon_svg}</div>
                <p class="sidebar-brand-title">Open When You Need Me</p>
                <p class="sidebar-brand-sub">for {recipient_name}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        for key, label, icon in PAGES:
            is_active = current == key
            if st.button(
                f"{icon}  {label}",
                key=f"nav_{key}",
                use_container_width=True,
                type="primary" if is_active else "secondary",
            ):
                if not is_active:
                    navigate_to(key)

        st.markdown(
            "<hr style='border:none;border-top:1px solid rgba(73,56,47,0.12);margin:1rem 0 0.8rem;'/>",
            unsafe_allow_html=True,
        )
        st.markdown(
            """
            <p style="font-family:'Cormorant Garamond',Georgia,serif;font-style:italic;
               font-size:0.92rem;color:#6B574C;text-align:center;line-height:1.45;margin-bottom:0.8rem;">
               “Take your time, discover yourself, and remember that someone believes in you.”
            </p>
            """,
            unsafe_allow_html=True,
        )

        if auth_enabled:
            if st.button("Lock & Sign Out", key="sidebar_logout", use_container_width=True):
                logout_session(st.session_state)
                st.rerun()

    return st.session_state["current_page"]


def render_top_navbar(auth_enabled: bool = True) -> None:
    """Render an always-visible, mobile-friendly horizontal vintage navigation bar."""
    current = st.session_state.get("current_page", "Home")
    short_labels = {
        "Home": "Home",
        "Open When": "Open When",
        "My Little Steps": "Little Steps",
        "Little Wins": "Little Wins",
        "Quiet Corner": "Quiet Corner",
        "Through My Eyes": "Through My Eyes",
        "Monthly Letters": "Monthly",
        "Future Me": "Future Me",
    }

    with st.container(key="top-navbar"):
        cols = st.columns(len(PAGES))
        for col, (key, label, icon) in zip(cols, PAGES):
            is_active = current == key
            btn_label = f"{icon} {short_labels.get(key, label)}"
            with col:
                if st.button(
                    btn_label,
                    key=f"topnav_{key}",
                    use_container_width=True,
                    type="primary" if is_active else "secondary",
                    help=label,
                ):
                    if not is_active:
                        navigate_to(key)

    if auth_enabled:
        with st.container(key="mobile-logout-bar"):
            if st.button("Lock & Sign Out", key="mobile_logout", use_container_width=True):
                logout_session(st.session_state)
                st.rerun()


def render_mobile_navigation(auth_enabled: bool = True) -> None:
    """Kept for backwards compatibility; top navbar now serves both desktop & mobile."""
    return None
