"""Vintage sealed sign-in screen."""

from __future__ import annotations

import streamlit as st

from components.notifications import render_banner
from services.authentication import AUTH_ATTEMPTS_KEY, login_session
from utils.config import AppSettings
from utils.content_loader import load_svg
from utils.validators import escape_html


def render_auth_screen(settings: AppSettings) -> None:
    # Hide sidebar completely while unauthenticated for a serene sealed-entry view
    st.markdown(
        """
        <style>
            section[data-testid="stSidebar"] { display: none !important; }
            [data-testid="collapsedControl"] { display: none !important; }
            [data-testid="stSidebarCollapsedControl"] { display: none !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )
    divider = load_svg("botanical_divider.svg")
    monogram = (settings.sender_name[:1] or "P").upper()

    st.markdown(
        f"""
        <div class="auth-wrapper fade-in">
            <div class="auth-seal">{escape_html(monogram)}</div>
            <div class="page-eyebrow">Private Keepsake</div>
            <h1 class="page-title" style="font-size:2.1rem;">Open When You Need Me</h1>
            <p class="page-subtitle">A little corner of the world, kept just for {escape_html(settings.recipient_name)}.</p>
            <div class="botanical-rule" style="margin-bottom:1.2rem;"><div style="width:150px;">{divider}</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, center, _ = st.columns([1, 2.2, 1])
    with center:
        if not settings.auth_configured:
            render_banner(
                "Authentication is not configured yet. Please set APP_PASSWORD_HASH "
                "in your .env file (or Streamlit secrets) using: "
                "python scripts/generate_password_hash.py",
                variant="terracotta",
            )
            st.markdown(
                """
                <p style="font-size:0.88rem;color:#6B574C;text-align:center;">
                For an isolated local preview only, you can temporarily set
                <code>ALLOW_UNAUTHENTICATED_LOCAL=true</code> in <code>.env</code>.
                </p>
                """,
                unsafe_allow_html=True,
            )
            return

        with st.form("login_form", clear_on_submit=True):
            password = st.text_input(
                "Enter your secret passphrase",
                type="password",
                placeholder="Your private key…",
            )
            submitted = st.form_submit_button(
                "Unseal & Enter",
                type="primary",
                use_container_width=True,
            )

        if submitted:
            if login_session(st.session_state, password, settings.app_password_hash):
                st.rerun()
            else:
                attempts = int(st.session_state.get(AUTH_ATTEMPTS_KEY, 0))
                if attempts >= 5:
                    render_banner(
                        "That passphrase didn't match. Take a quiet breath and double-check your passphrase.",
                        variant="terracotta",
                    )
                else:
                    render_banner("That passphrase didn't match. Please try again.", variant="terracotta")

        st.markdown(
            """
            <p style="text-align:center;font-family:'Cormorant Garamond',Georgia,serif;
               font-style:italic;font-size:0.95rem;color:#847065;margin-top:1.1rem;">
               Your letters, steps, wins, and journal entries stay private behind this seal.
            </p>
            """,
            unsafe_allow_html=True,
        )
