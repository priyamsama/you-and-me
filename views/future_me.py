"""Future Me — Digital time capsule and June 30 six-month reflection."""

from __future__ import annotations

from datetime import timedelta

import streamlit as st

from components.cards import render_countdown_card
from components.envelope import render_hero_envelope, render_letter_paper, render_page_header
from components.notifications import render_banner
from components.signature import build_signature_html
from services.reflection_service import (
    build_six_month_summary,
    export_achievements_json,
    export_achievements_markdown,
)
from services.time_capsule_service import (
    CAPSULE_PROMPTS,
    DEFAULT_CAPSULE_UNLOCK_DATE,
    create_time_capsule,
    delete_time_capsule,
    list_time_capsules_safe,
)
from utils.config import AppSettings
from utils.content_loader import load_closing_letter
from utils.date_utils import format_display_date, today_in_tz
from utils.validators import escape_html, escape_html_paragraphs


def render_future_me_page(settings: AppSettings) -> None:
    today = today_in_tz(settings.timezone, settings.app_today_override)

    render_page_header(
        eyebrow="Time Capsule & Reflection",
        title="Future Me",
        subtitle="Seal a quiet letter for the person you are becoming — and look back gently when the season turns.",
    )

    tab_capsule, tab_reflection = st.tabs(["Time Capsule", "Six-Month Reflection"])

    with tab_capsule:
        _render_time_capsule_tab(today, settings)

    with tab_reflection:
        _render_reflection_tab(today, settings)


def _render_time_capsule_tab(today, settings: AppSettings) -> None:
    st.markdown(
        """
        <div class="gentle-banner">
            Letters sealed here stay private in your own database and are never sent to Priyam.
            Normal access to the letter is held until the opening date you choose.
            <span style="font-size:0.84rem;color:#6B574C;">
            (Application-level date lock — not cryptographic time-locking.)
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        "<div style='font-family:Inter,sans-serif;font-size:0.74rem;letter-spacing:0.14em;"
        "text-transform:uppercase;color:#847065;margin:0.7rem 0 0.35rem;'>Optional prompts to spark your letter</div>",
        unsafe_allow_html=True,
    )
    prompt_bullets = " · ".join(CAPSULE_PROMPTS)
    st.markdown(
        f"<p style='font-family:Cormorant Garamond,Georgia,serif;font-style:italic;"
        f"font-size:1.05rem;color:#6B574C;margin-top:0;'>{escape_html(prompt_bullets)}</p>",
        unsafe_allow_html=True,
    )

    min_unlock = today + timedelta(days=1)
    default_unlock = (
        DEFAULT_CAPSULE_UNLOCK_DATE
        if DEFAULT_CAPSULE_UNLOCK_DATE > today
        else today + timedelta(days=180)
    )

    draft = st.session_state.get("capsule_draft")
    if draft:
        st.markdown(
            f"""
            <div class="parchment-card" style="border:1.5px solid #A76B62;">
                <div class="page-eyebrow">Ready to seal this letter?</div>
                <p style="margin:0.2rem 0 0.5rem;font-size:0.94rem;">
                    Opening date: <strong>{escape_html(format_display_date(draft['unlock_at']))}</strong>.
                    Once sealed, you won't be able to read it here until that date (though an emergency delete option remains).
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        c1, c2 = st.columns(2)
        if c1.button("Confirm & seal my letter", key="confirm_seal_capsule", type="primary", use_container_width=True):
            created, err = create_time_capsule(
                content=draft["content"],
                unlock_at=draft["unlock_at"],
                reference_date=today,
            )
            st.session_state.pop("capsule_draft", None)
            if err:
                render_banner(err, variant="terracotta")
            elif created:
                st.toast("Your letter is safely sealed for your future self.")
                st.rerun()
        if c2.button("Go back and edit", key="cancel_seal_capsule", use_container_width=True):
            st.session_state.pop("capsule_draft", None)
            st.rerun()
    else:
        with st.form("capsule_form"):
            content = st.text_area(
                "Dear Future Me,",
                height=180,
                placeholder="Tell your future self what matters to you right now…",
            )
            unlock_at = st.date_input(
                "When should this envelope unlock?",
                value=default_unlock,
                min_value=min_unlock,
            )
            review_btn = st.form_submit_button("Seal this letter", type="primary", use_container_width=True)

        if review_btn:
            if not content.strip():
                render_banner("Please write a few words before sealing your time capsule.", variant="terracotta")
            else:
                st.session_state["capsule_draft"] = {
                    "content": content.strip(),
                    "unlock_at": unlock_at,
                }
                st.rerun()

    st.markdown("<div style='height:1.1rem;'></div>", unsafe_allow_html=True)
    st.markdown("<h3 style='font-weight:500;'>Your Time Capsules</h3>", unsafe_allow_html=True)

    capsules = list_time_capsules_safe(reference_date=today)
    if not capsules:
        st.markdown(
            """
            <div class="stationery-card" style="text-align:center;">
                <p style="font-style:italic;color:#6B574C;margin:0;">
                    No sealed letters yet. Write one whenever you feel ready.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    confirm_del = st.session_state.get("confirm_capsule_delete")
    for cap in capsules:
        if cap.unlocked and cap.content is not None:
            render_letter_paper(
                meta=f"Sealed on {format_display_date(cap.created_at)} · Opened {format_display_date(cap.unlock_at)}",
                title="A Letter From Your Past Self",
                greeting="Dear Future Me,",
                paragraphs=[p for p in cap.content.split("\n\n") if p.strip()] or [cap.content],
                closing="With hope,",
                signature=settings.recipient_name,
                handwritten_body=True,
            )
        else:
            render_hero_envelope(
                label=f"Sealed until {format_display_date(cap.unlock_at)}",
                monogram="⧗",
            )
            _, mid, _ = st.columns([1, 1.4, 1])
            with mid:
                render_countdown_card(cap.days_remaining, format_display_date(cap.unlock_at))

        if confirm_del == cap.id:
            render_banner("Permanently delete this time capsule? This cannot be undone.", variant="terracotta")
            dc1, dc2 = st.columns(2)
            if dc1.button("Yes, delete permanently", key=f"conf_del_cap_{cap.id}", type="primary", use_container_width=True):
                delete_time_capsule(cap.id)
                st.session_state.pop("confirm_capsule_delete", None)
                st.rerun()
            if dc2.button("Keep it sealed", key=f"canc_del_cap_{cap.id}", use_container_width=True):
                st.session_state.pop("confirm_capsule_delete", None)
                st.rerun()
        else:
            if st.button("Emergency delete", key=f"ask_del_cap_{cap.id}"):
                st.session_state["confirm_capsule_delete"] = cap.id
                st.rerun()

        st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)


def _render_reflection_tab(today, settings: AppSettings) -> None:
    summary = build_six_month_summary(today)
    closing = load_closing_letter()

    m1, m2 = st.columns(2)
    with m1:
        st.markdown(
            f"""
            <div class="stationery-card" style="text-align:center;">
                <div class="countdown-number" style="color:#82947B;">{summary['completed_tasks']}</div>
                <div class="countdown-label">Little steps completed</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown(
            f"""
            <div class="stationery-card" style="text-align:center;">
                <div class="countdown-number" style="color:#A76B62;">{summary['total_achievements']}</div>
                <div class="countdown-label">Little wins recorded</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown(
        """
        <p style="text-align:center;font-family:'Cormorant Garamond',Georgia,serif;
           font-style:italic;font-size:1.1rem;color:#6B574C;margin-top:0.2rem;">
           No scores, no comparisons — just quiet evidence that you kept moving forward.
        </p>
        """,
        unsafe_allow_html=True,
    )

    # Monthly achievement summaries
    if summary["monthly_summaries"]:
        st.markdown("<h3 style='font-weight:500;margin-top:1rem;'>Month by month</h3>", unsafe_allow_html=True)
        for ms in summary["monthly_summaries"]:
            label = "win" if ms["count"] == 1 else "wins"
            st.markdown(
                f"""
                <div class="parchment-card" style="padding:0.8rem 1.15rem;margin-bottom:0.45rem;
                     display:flex;justify-content:space-between;align-items:center;">
                    <span style="font-family:'Cormorant Garamond',Georgia,serif;font-size:1.15rem;font-weight:600;">
                        {escape_html(ms['month_label'])}
                    </span>
                    <span class="tag-pill gold">{ms['count']} little {label}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Achievement timeline
    if summary["achievements"]:
        st.markdown("<h3 style='font-weight:500;margin-top:1.1rem;'>Your Little Wins Timeline</h3>", unsafe_allow_html=True)
        for ach in summary["achievements"]:
            st.markdown(
                f"""
                <div class="timeline-item">
                    <div class="stationery-card" style="padding:0.85rem 1.15rem;margin-bottom:0.25rem;">
                        <div class="page-eyebrow" style="margin-bottom:0.15rem;">
                            {escape_html(format_display_date(ach.achievement_date))} · {escape_html(ach.category)}
                        </div>
                        <div style="font-family:'Playfair Display',Georgia,serif;font-size:1.08rem;">
                            {escape_html(ach.title)}
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Export achievements & reflections
    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
    ex1, ex2 = st.columns(2)
    with ex1:
        st.download_button(
            "Export reflections (Markdown)",
            data=export_achievements_markdown(),
            file_name="six_month_reflections.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with ex2:
        st.download_button(
            "Export reflections (JSON)",
            data=export_achievements_json(),
            file_name="six_month_reflections.json",
            mime="application/json",
            use_container_width=True,
        )

    # Unlocked time capsule preview
    if summary["unlocked_capsules"]:
        st.markdown("<h3 style='font-weight:500;margin-top:1.2rem;'>Unlocked Time Capsule</h3>", unsafe_allow_html=True)
        for cap in summary["unlocked_capsules"]:
            st.markdown(
                f"""
                <div class="letter-paper">
                    <div class="letter-meta">Opened {escape_html(format_display_date(cap.unlock_at))}</div>
                    <div class="letter-handwritten"><p>{escape_html_paragraphs(cap.content)}</p></div>
                    {build_signature_html(closing="With hope,", signature=settings.recipient_name)}
                </div>
                """,
                unsafe_allow_html=True,
            )
    elif summary["sealed_capsule_count"] > 0:
        render_banner(
            "Your sealed time capsule is still resting patiently until its opening date.",
            variant="gold",
        )

    # Personal closing letter from Priyam
    st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)
    render_letter_paper(
        meta=closing.get("subtitle", "June 30, 2027"),
        title=closing.get("title", "Six Months Later"),
        greeting=closing.get("greeting", f"Dearest {settings.recipient_name},"),
        paragraphs=closing.get("paragraphs", []),
        closing=closing.get("closing"),
        signature=closing.get("signature"),
        handwritten_body=False,
    )
