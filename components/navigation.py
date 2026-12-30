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
    if "current_page" not in st.session_state or st.session_state["current_page"] not in PAGE_KEYS:
        st.session_state["current_page"] = "Home"


def navigate_to(page_key: str) -> None:
    """Safely switch active page and trigger rerun."""
    if page_key in PAGE_KEYS:
        st.session_state["current_page"] = page_key
        st.rerun()


def render_navigation(auth_enabled: bool = True, recipient_name: str = "Muthe") -> str:
    """Render sidebar vintage navigation plus compact top indicator."""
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
                    st.session_state["current_page"] = key
                    st.rerun()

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
