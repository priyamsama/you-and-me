"""Little Wins — Achievement journal with explicit, confirmed Telegram sharing."""

from __future__ import annotations

from datetime import datetime

import streamlit as st

from components.envelope import render_page_header
from components.notifications import render_banner
from models.database_models import ACHIEVEMENT_CATEGORIES, ACHIEVEMENT_FEELINGS
from services.achievement_service import (
    count_achievements,
    create_achievement,
    delete_achievement,
    get_achievement,
    get_available_months,
    list_achievements,
    update_achievement,
)
from services.telegram_service import (
    format_achievement_message,
    get_achievement_share_status,
    send_achievement_share,
    validate_telegram_config,
)
from utils.config import AppSettings
from utils.date_utils import format_display_date, today_in_tz
from utils.validators import escape_html, escape_html_paragraphs


def render_little_wins_page(settings: AppSettings) -> None:
    today = today_in_tz(settings.timezone, settings.app_today_override)

    render_page_header(
        eyebrow="Achievement Journal",
        title="Little wins, big smiles.",
        subtitle="No achievement is too small to celebrate.",
    )

    total_wins = count_achievements()
    st.markdown(
        f"""
        <div class="parchment-card" style="text-align:center;">
            <span style="font-family:'Playfair Display',Georgia,serif;font-size:1.7rem;color:#8E564E;">
                {total_wins}
            </span>
            <span style="font-family:'Cormorant Garamond',Georgia,serif;font-style:italic;
                  font-size:1.18rem;color:#49382F;margin-left:0.5rem;">
                {'little win celebrated so far.' if total_wins == 1 else 'little wins celebrated so far.'}
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Feedback banner after saving/sharing
    if "win_feedback" in st.session_state:
        kind, msg = st.session_state.pop("win_feedback")
        render_banner(msg, variant=kind)

    # Explicit confirmation modal/panel for sharing a saved win to Telegram
    pending_share_id = st.session_state.get("pending_share_achievement_id")
    if pending_share_id is not None:
        _render_share_confirmation(pending_share_id, settings)

    # Create a new achievement
    with st.expander("❀ Record a little win", expanded=(total_wins == 0 and pending_share_id is None)):
        with st.form("add_win_form", clear_on_submit=True):
            title = st.text_input("Achievement title", placeholder="e.g., Finished reading a chapter I kept putting off")
            description = st.text_area("What happened?", height=90, placeholder="Write a little story about it…")
            c1, c2, c3 = st.columns(3)
            with c1:
                ach_date = st.date_input("Date", value=today)
            with c2:
                category = st.selectbox("Category", ACHIEVEMENT_CATEGORIES, index=3)
            with c3:
                feeling = st.selectbox("How did it feel?", ACHIEVEMENT_FEELINGS, index=1)
            reflection = st.text_area("Optional reflection", height=70, placeholder="What did you learn or appreciate about yourself?")

            b1, b2 = st.columns(2)
            save_private = b1.form_submit_button("Save privately", use_container_width=True)
            save_and_share = b2.form_submit_button(
                f"Save and share with {settings.sender_name}",
                type="primary",
                use_container_width=True,
            )

        if save_private or save_and_share:
            created, err = create_achievement(
                title=title,
                achievement_date=ach_date,
                description=description,
                category=category,
                feeling=feeling,
                reflection=reflection,
            )
            if err:
                render_banner(err, variant="terracotta")
            elif created:
                st.balloons()
                if save_and_share:
                    st.session_state["pending_share_achievement_id"] = created.id
                    st.session_state["win_feedback"] = (
                        "sage",
                        f"Look at you, {settings.recipient_name}. Another little step forward! "
                        f"Saved safely — please review and confirm below before sharing with {settings.sender_name}.",
                    )
                else:
                    st.session_state["win_feedback"] = (
                        "sage",
                        f"Look at you, {settings.recipient_name}. Another little step forward! Saved privately.",
                    )
                st.rerun()

    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

    # Filters
    months = get_available_months()
    month_options = ["All"] + months
    f1, f2 = st.columns(2)
    with f1:
        selected_month = st.selectbox(
            "Filter by month",
            month_options,
            format_func=lambda m: "All months" if m == "All" else datetime.strptime(m, "%Y-%m").strftime("%B %Y"),
            key="wins_month_filter",
        )
    with f2:
        selected_cat = st.selectbox("Filter by category", ["All"] + list(ACHIEVEMENT_CATEGORIES), key="wins_cat_filter")

    items = list_achievements(month_filter=selected_month, category=selected_cat)
    if not items:
        st.markdown(
            """
            <div class="stationery-card" style="text-align:center;">
                <p style="font-style:italic;color:#6B574C;margin:0;">
                    No little wins recorded for this view yet. Even small moments deserve a place here.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    editing_id = st.session_state.get("editing_win_id")

    for item in items:
        if editing_id == item.id:
            with st.form(f"edit_win_form_{item.id}"):
                st.markdown("**Edit little win**")
                new_title = st.text_input("Title", value=item.title)
                new_desc = st.text_area("Description", value=item.description, height=90)
                ec1, ec2, ec3 = st.columns(3)
                with ec1:
                    new_date = st.date_input("Date", value=item.achievement_date, key=f"wd_{item.id}")
                with ec2:
                    c_idx = ACHIEVEMENT_CATEGORIES.index(item.category) if item.category in ACHIEVEMENT_CATEGORIES else 6
                    new_cat = st.selectbox("Category", ACHIEVEMENT_CATEGORIES, index=c_idx, key=f"wc_{item.id}")
                with ec3:
                    f_idx = ACHIEVEMENT_FEELINGS.index(item.feeling) if item.feeling in ACHIEVEMENT_FEELINGS else 1
                    new_feel = st.selectbox("Feeling", ACHIEVEMENT_FEELINGS, index=f_idx, key=f"wf_{item.id}")
                new_refl = st.text_area("Reflection", value=item.reflection, height=70)
                eb1, eb2 = st.columns(2)
                save_ed = eb1.form_submit_button("Save changes", type="primary", use_container_width=True)
                cancel_ed = eb2.form_submit_button("Cancel", use_container_width=True)

            if save_ed:
                _, err = update_achievement(
                    achievement_id=item.id,
                    title=new_title,
                    achievement_date=new_date,
                    description=new_desc,
                    category=new_cat,
                    feeling=new_feel,
                    reflection=new_refl,
                )
                if err:
                    render_banner(err, variant="terracotta")
                else:
                    st.session_state["editing_win_id"] = None
                    st.rerun()
            elif cancel_ed:
                st.session_state["editing_win_id"] = None
                st.rerun()
            continue

        share_log = get_achievement_share_status(item.id)
        share_badge = ""
        if share_log and share_log.delivery_status == "delivered":
            share_badge = f'<span class="tag-pill sage">Shared with {escape_html(settings.sender_name)}</span>'
        elif share_log and share_log.delivery_status == "failed":
            share_badge = '<span class="tag-pill terracotta">Share failed</span>'

        desc_html = (
            f'<p style="margin:0.55rem 0 0;line-height:1.7;color:#49382F;">{escape_html_paragraphs(item.description)}</p>'
            if item.description
            else ""
        )
        refl_html = (
            f'<div class="letter-action-note" style="margin-top:0.75rem;padding:0.65rem 0.95rem;">'
            f'<em>Reflection:</em> {escape_html_paragraphs(item.reflection)}</div>'
            if item.reflection
            else ""
        )

        st.markdown(
            f"""
            <div class="timeline-item">
                <div class="stationery-card" style="margin-bottom:0.35rem;">
                    <div style="font-family:'Inter',sans-serif;font-size:0.72rem;letter-spacing:0.12em;
                         text-transform:uppercase;color:#A76B62;margin-bottom:0.2rem;">
                        {escape_html(format_display_date(item.achievement_date))}
                    </div>
                    <h3 style="font-family:'Playfair Display',Georgia,serif;font-size:1.25rem;margin:0 0 0.45rem;">
                        {escape_html(item.title)}
                    </h3>
                    <div style="margin-bottom:0.35rem;">
                        <span class="tag-pill">{escape_html(item.category)}</span>
                        <span class="tag-pill gold">Feeling: {escape_html(item.feeling)}</span>
                        {share_badge}
                    </div>
                    {desc_html}
                    {refl_html}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        act1, act2, act3, _ = st.columns([1.4, 0.8, 0.8, 1.2])
        with act1:
            if share_log and share_log.delivery_status == "delivered":
                st.caption("Delivered on Telegram.")
            elif share_log and share_log.delivery_status == "failed":
                if st.button("Retry share", key=f"retry_win_{item.id}", use_container_width=True):
                    res = send_achievement_share(item.id, settings=settings, is_retry=True)
                    st.session_state["win_feedback"] = ("sage" if res.success else "terracotta", res.message)
                    st.rerun()
            else:
                if st.button(f"Share with {settings.sender_name}", key=f"share_win_{item.id}", use_container_width=True):
                    st.session_state["pending_share_achievement_id"] = item.id
                    st.rerun()
        with act2:
            if st.button("Edit", key=f"edit_win_{item.id}", use_container_width=True):
                st.session_state["editing_win_id"] = item.id
                st.rerun()
        with act3:
            if st.button("Delete", key=f"del_win_{item.id}", use_container_width=True):
                delete_achievement(item.id)
                if st.session_state.get("pending_share_achievement_id") == item.id:
                    st.session_state.pop("pending_share_achievement_id", None)
                st.rerun()
        st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)


def _render_share_confirmation(achievement_id: int, settings: AppSettings) -> None:
    item = get_achievement(achievement_id)
    if item is None:
        st.session_state.pop("pending_share_achievement_id", None)
        return

    preview_text = format_achievement_message(
        title=item.title,
        category=item.category,
        feeling=item.feeling,
        achievement_date=item.achievement_date,
        recipient_name=settings.recipient_name,
    )
    ok_tg, tg_err = validate_telegram_config(settings)

    st.markdown(
        f"""
        <div class="parchment-card" style="border:1.5px solid #A76B62;">
            <div class="page-eyebrow">Confirm Before Sharing</div>
            <p style="margin:0.2rem 0 0.65rem;font-size:0.95rem;">
                Here is the exact message that will be sent to {escape_html(settings.sender_name)} on Telegram.
                Your private description and reflection are <strong>not</strong> included.
            </p>
            <div style="background:#FBF8F3;border:1px solid rgba(198,167,125,0.65);border-radius:10px;
                 padding:0.9rem 1rem;font-family:'Inter',sans-serif;font-size:0.86rem;line-height:1.55;">
                {escape_html_paragraphs(preview_text)}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not ok_tg:
        render_banner(
            f"Telegram is not configured yet ({tg_err}). Your win is already safely saved privately.",
            variant="terracotta",
        )

    c1, c2 = st.columns(2)
    with c1:
        if st.button(
            f"Confirm & send to {settings.sender_name}",
            key="confirm_share_win_btn",
            type="primary",
            use_container_width=True,
            disabled=not ok_tg,
        ):
            res = send_achievement_share(item.id, settings=settings)
            st.session_state.pop("pending_share_achievement_id", None)
            st.session_state["win_feedback"] = ("sage" if res.success else "terracotta", res.message)
            st.rerun()
    with c2:
        if st.button("Keep it private", key="cancel_share_win_btn", use_container_width=True):
            st.session_state.pop("pending_share_achievement_id", None)
            st.session_state["win_feedback"] = ("gold", "Kept privately in your Little Wins journal.")
            st.rerun()
