"""Reusable stationery cards, reminder display, progress bar, and footer."""

from __future__ import annotations

import streamlit as st

from utils.validators import escape_html


def render_reminder_card(label: str, message: str) -> None:
    st.markdown(
        f"""
        <div class="reminder-card">
            <div class="page-eyebrow" style="margin-bottom:0.25rem;">{escape_html(label)}</div>
            <p class="reminder-quote">“{escape_html(message)}”</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_countdown_card(days_remaining: int, target_label: str) -> None:
    if days_remaining > 0:
        num = str(days_remaining)
        caption = f"days until {target_label}"
    elif days_remaining == 0:
        num = "Today"
        caption = f"Celebrating {target_label}"
    else:
        num = "Always"
        caption = f"Since {target_label} — still yours to visit"

    st.markdown(
        f"""
        <div class="countdown-pill">
            <div class="countdown-number">{escape_html(num)}</div>
            <div class="countdown-label">{escape_html(caption)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_gentle_progress(completed: int, total: int, message: str) -> None:
    pct = 0 if total <= 0 else min(100, int(round((completed / total) * 100)))
    st.markdown(
        f"""
        <div class="stationery-card">
            <div style="display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:0.4rem;">
                <span style="font-family:'Cormorant Garamond',Georgia,serif;font-size:1.15rem;font-weight:600;">
                    Gentle Progress
                </span>
                <span style="font-family:'Inter',sans-serif;font-size:0.78rem;color:#6B574C;">
                    {completed} of {total} steps completed
                </span>
            </div>
            <div class="gentle-progress-track">
                <div class="gentle-progress-fill" style="width:{pct}%;"></div>
            </div>
            <p style="font-family:'Cormorant Garamond',Georgia,serif;font-style:italic;
               font-size:1.05rem;color:#6B574C;margin:0.45rem 0 0;">
               {escape_html(message)}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_appreciation_card(title: str, description: str) -> None:
    st.markdown(
        f"""
        <div class="appreciation-card">
            <h3 class="appreciation-card-title">{escape_html(title)}</h3>
            <p class="appreciation-card-body">{escape_html(description)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_footer_whisper(sender_name: str = "Priyam") -> None:
    st.markdown(
        f"""
        <div class="footer-whisper">
            Made quietly, with warmth — by {escape_html(sender_name)}.
            Nothing private is ever shared without your explicit choice.
        </div>
        """,
        unsafe_allow_html=True,
    )
