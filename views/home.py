"""Homepage with New Year 2027 wax-seal envelope, daily reminder, quick links, countdown, and Need a Hug."""

from __future__ import annotations

import streamlit as st

from components.cards import render_countdown_card, render_reminder_card
from components.envelope import render_hero_envelope, render_letter_paper, render_page_header
from components.navigation import navigate_to
from components.notifications import render_banner
from components.signature import build_signature_html
from services.telegram_service import send_hug_request, validate_telegram_config
from utils.config import AppSettings
from utils.content_loader import (
    get_daily_reminder,
    get_random_reminder,
    load_welcome_letter,
)
from utils.date_utils import days_until, format_display_date, format_long_date, parse_iso_date, today_in_tz
from utils.validators import escape_html


def render_home_page(settings: AppSettings) -> None:
    today = today_in_tz(settings.timezone, settings.app_today_override)
    welcome = load_welcome_letter()
    monogram = (settings.sender_name[:1] or "P").upper()

    render_page_header(
        eyebrow=format_long_date(today),
        title=welcome.get("title", f"Happy New Year, {settings.recipient_name}!"),
        subtitle=welcome.get("subtitle", "A little corner of the world, made just for you."),
    )

    if "welcome_letter_open" not in st.session_state:
        st.session_state["welcome_letter_open"] = False

    if not st.session_state["welcome_letter_open"]:
        render_hero_envelope(
            label=welcome.get("envelope_label", f"For {settings.recipient_name} — Open on New Year's"),
            monogram=monogram,
        )
        _, btn_col, _ = st.columns([1.2, 1.4, 1.2])
        with btn_col:
            if st.button("Open your letter", key="open_welcome_btn", type="primary", use_container_width=True):
                st.session_state["welcome_letter_open"] = True
                st.rerun()
    else:
        render_letter_paper(
            meta=welcome.get("eyebrow", "New Year 2027"),
            title=welcome.get("title", "Happy New Year, Muthe!"),
            greeting=welcome.get("greeting", "Dear Muthe,"),
            paragraphs=welcome.get("paragraphs", []),
            closing=welcome.get("closing"),
            signature=welcome.get("signature"),
            handwritten_body=False,
        )
        c1, c2, c3 = st.columns([1, 1.6, 1])
        with c2:
            if st.button("Explore your little world", key="explore_world_btn", type="primary", use_container_width=True):
                navigate_to("Open When")
            if st.button("Fold letter back into envelope", key="fold_welcome_btn", use_container_width=True):
                st.session_state["welcome_letter_open"] = False
                st.rerun()

    st.markdown("<div style='height:1.1rem;'></div>", unsafe_allow_html=True)

    # Daily Encouraging Reminder + Celebratory Countdown
    daily_msg = get_daily_reminder(today)
    shown_reminder = st.session_state.get("shown_reminder_msg", daily_msg)
    shown_label = (
        "A Little Reminder For Today"
        if shown_reminder == daily_msg
        else "Another Little Reminder"
    )

    col_left, col_right = st.columns([2.2, 1.1])
    with col_left:
        render_reminder_card(shown_label, shown_reminder)
        r_btn1, r_btn2 = st.columns(2)
        with r_btn1:
            if st.button("Draw another reminder", key="random_reminder_btn", use_container_width=True):
                st.session_state["shown_reminder_msg"] = get_random_reminder(exclude=shown_reminder)
                st.rerun()
        with r_btn2:
            if shown_reminder != daily_msg:
                if st.button("Back to today's note", key="daily_reminder_btn", use_container_width=True):
                    st.session_state["shown_reminder_msg"] = daily_msg
                    st.rerun()

    with col_right:
        target = parse_iso_date(settings.countdown_target_date)
        if target:
            remaining = days_until(target, today)
            st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)
            render_countdown_card(remaining, format_display_date(target))
            st.markdown(
                """
                <p style="text-align:center;font-family:'Cormorant Garamond',Georgia,serif;
                   font-style:italic;font-size:0.9rem;color:#847065;margin-top:0.5rem;">
                   Not a deadline — just a gentle milestone to celebrate how far you've come.
                </p>
                """,
                unsafe_allow_html=True,
            )

    # Quick Access Corner
    st.markdown("<div style='height:1.1rem;'></div>", unsafe_allow_html=True)
    st.markdown(
        "<h3 style='text-align:center;font-weight:500;font-size:1.35rem;margin-bottom:0.8rem;'>"
        "Where would you like to wander?</h3>",
        unsafe_allow_html=True,
    )
    q1, q2, q3 = st.columns(3)
    with q1:
        st.markdown(
            """
            <div class="stationery-card" style="text-align:center;min-height:112px;">
                <div class="page-eyebrow">18 Envelopes</div>
                <div style="font-family:'Cormorant Garamond',Georgia,serif;font-size:1.25rem;font-weight:600;">
                    Open When Letters
                </div>
                <div style="font-size:0.86rem;color:#6B574C;margin-top:0.25rem;">
                    Words waiting for whatever today feels like.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open Letters", key="quick_open_when", use_container_width=True):
            navigate_to("Open When")

    with q2:
        st.markdown(
            """
            <div class="stationery-card" style="text-align:center;min-height:112px;">
                <div class="page-eyebrow">Private List</div>
                <div style="font-family:'Cormorant Garamond',Georgia,serif;font-size:1.25rem;font-weight:600;">
                    My Little Steps
                </div>
                <div style="font-size:0.86rem;color:#6B574C;margin-top:0.25rem;">
                    Progress, not perfection. Always private.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Visit My Steps", key="quick_tasks", use_container_width=True):
            navigate_to("My Little Steps")

    with q3:
        st.markdown(
            """
            <div class="stationery-card" style="text-align:center;min-height:112px;">
                <div class="page-eyebrow">Celebration</div>
                <div style="font-family:'Cormorant Garamond',Georgia,serif;font-size:1.25rem;font-weight:600;">
                    Little Wins
                </div>
                <div style="font-size:0.86rem;color:#6B574C;margin-top:0.25rem;">
                    No achievement is too small to keep.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Celebrate Wins", key="quick_wins", use_container_width=True):
            navigate_to("Little Wins")

    # Need a Hug? Feature
    st.markdown("<div style='height:1.4rem;'></div>", unsafe_allow_html=True)
    _render_hug_section(settings)


def _render_hug_section(settings: AppSettings) -> None:
    st.markdown(
        """
        <div class="hug-card">
            <div class="page-eyebrow" style="margin-bottom:0.2rem;">A Quiet Comfort</div>
            <h3 style="font-family:'Playfair Display',Georgia,serif;font-size:1.45rem;margin:0 0 0.35rem;">
                Need a hug?
            </h3>
            <p style="font-family:'Cormorant Garamond',Georgia,serif;font-style:italic;
               font-size:1.08rem;color:#6B574C;margin:0;">
               Choose a quiet virtual hug right here, or gently let Priyam know you'd like one.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    h1, h2 = st.columns(2)
    with h1:
        if st.button("Receive a virtual hug", key="virtual_hug_btn", use_container_width=True):
            st.session_state["show_virtual_hug"] = True
            st.session_state["pending_hug_confirm"] = False
            st.rerun()

    with h2:
        if st.button(f"Send {settings.sender_name} a hug request", key="ask_hug_btn", use_container_width=True):
            st.session_state["pending_hug_confirm"] = True
            st.session_state["show_virtual_hug"] = False
            st.rerun()

    if st.session_state.get("show_virtual_hug"):
        hug_sig = build_signature_html(
            closing="Always yours in warmth,",
            signature=f"{settings.sender_name} ♡",
            centered=True,
            margin_top="0.9rem",
        )
        st.markdown(
            '<div class="letter-paper" style="max-width:620px;text-align:center;margin-top:1rem;">'
            f'<div class="letter-greeting" style="margin-bottom:0.4rem;">Come here, {escape_html(settings.recipient_name)}.</div>'
            '<p style="font-family:\'Lora\',Georgia,serif;font-size:1.02rem;line-height:1.85;margin-bottom:0.6rem;">'
            'Imagine the warmest, quietest hug—no rush, no expectations, nothing you need to explain. '
            'Let your shoulders soften and take one slow breath. You are deeply appreciated, just as you are.'
            '</p>'
            f'{hug_sig}'
            '</div>',
            unsafe_allow_html=True,
        )
        if st.button("Close this hug note", key="close_virtual_hug_btn"):
            st.session_state["show_virtual_hug"] = False
            st.rerun()

    if st.session_state.get("pending_hug_confirm"):
        ok_tg, tg_reason = validate_telegram_config(settings)
        st.markdown(
            f"""
            <div class="parchment-card" style="margin-top:0.9rem;">
                <strong>Confirm hug request</strong><br/>
                <span style="font-size:0.92rem;color:#49382F;">
                    This will send only this message to {escape_html(settings.sender_name)} on Telegram:<br/>
                    <em>“Your Muthe is sending you a little hug request. 🤍”</em>
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if not ok_tg:
            render_banner(f"Telegram is not configured right now: {tg_reason}", variant="terracotta")

        c_yes, c_no = st.columns(2)
        with c_yes:
            if st.button(
                "Yes, send hug request",
                key="confirm_hug_send_btn",
                type="primary",
                use_container_width=True,
                disabled=not ok_tg,
            ):
                result = send_hug_request(settings=settings)
                st.session_state["pending_hug_confirm"] = False
                st.session_state["hug_delivery_feedback"] = (result.success, result.message)
                st.rerun()
        with c_no:
            if st.button("Cancel", key="cancel_hug_send_btn", use_container_width=True):
                st.session_state["pending_hug_confirm"] = False
                st.rerun()

    feedback = st.session_state.get("hug_delivery_feedback")
    if feedback:
        ok, msg = feedback
        render_banner(msg, variant="sage" if ok else "terracotta")
        if st.button("Dismiss note", key="dismiss_hug_feedback"):
            st.session_state.pop("hug_delivery_feedback", None)
            st.rerun()
