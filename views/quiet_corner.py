"""Quiet Corner — Strictly private journaling space."""

from __future__ import annotations

import streamlit as st

from components.envelope import render_page_header
from components.notifications import render_banner
from services.journal_service import (
    JOURNAL_PROMPTS,
    create_journal_entry,
    delete_journal_entry,
    export_journal_json,
    export_journal_markdown,
    list_journal_entries,
    update_journal_entry,
)
from utils.config import AppSettings
from utils.date_utils import format_display_date, today_in_tz
from utils.validators import escape_html, escape_html_paragraphs


def render_quiet_corner_page(settings: AppSettings) -> None:
    today = today_in_tz(settings.timezone, settings.app_today_override)

    render_page_header(
        eyebrow="Private Journal",
        title="Leave your thoughts here.",
        subtitle="Just paper, ink, and breathing room. Entries are never shared, analysed, or scored.",
    )

    # Optional writing prompts
    st.markdown(
        "<div style='font-family:Inter,sans-serif;font-size:0.74rem;letter-spacing:0.14em;"
        "text-transform:uppercase;color:#847065;margin-bottom:0.45rem;'>Optional gentle prompts</div>",
        unsafe_allow_html=True,
    )
    prompt_cols = st.columns(3)
    for idx, prompt in enumerate(JOURNAL_PROMPTS):
        with prompt_cols[idx % 3]:
            if st.button(prompt, key=f"jp_{idx}", use_container_width=True):
                st.session_state["journal_draft_title"] = prompt
                st.rerun()

    st.markdown("<div style='height:0.4rem;'></div>", unsafe_allow_html=True)

    # New entry form
    with st.form("new_journal_form", clear_on_submit=True):
        default_title = st.session_state.get("journal_draft_title", "")
        c1, c2 = st.columns([2.2, 1])
        with c1:
            j_title = st.text_input("Heading or prompt (optional)", value=default_title, placeholder="A quiet thought…")
        with c2:
            j_date = st.date_input("Date", value=today)
        j_content = st.text_area(
            "Write freely",
            height=190,
            placeholder="Say whatever is on your mind—messy, unfinished, hopeful, or unsure.",
        )
        submitted = st.form_submit_button("Save entry privately", type="primary", use_container_width=True)

    if submitted:
        entry, err = create_journal_entry(content=j_content, entry_date=j_date, title=j_title)
        if err:
            render_banner(err, variant="terracotta")
        elif entry:
            st.session_state.pop("journal_draft_title", None)
            st.toast("Saved quietly in your journal.")
            st.rerun()

    st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)

    # Previous entries & export
    all_entries = list_journal_entries()
    h1, h2, h3 = st.columns([1.8, 1.1, 1.1])
    with h1:
        st.markdown("<h3 style='margin:0;font-weight:500;'>Previous entries</h3>", unsafe_allow_html=True)
    with h2:
        st.download_button(
            "Export Markdown",
            data=export_journal_markdown(),
            file_name="quiet_corner_journal.md",
            mime="text/markdown",
            use_container_width=True,
            disabled=(len(all_entries) == 0),
        )
    with h3:
        st.download_button(
            "Export JSON",
            data=export_journal_json(),
            file_name="quiet_corner_journal.json",
            mime="application/json",
            use_container_width=True,
            disabled=(len(all_entries) == 0),
        )

    filter_by_date = st.checkbox("Filter by a specific date", value=False, key="journal_date_filter_toggle")
    selected_date = st.date_input("Pick a date", value=today, key="journal_date_filter") if filter_by_date else None

    entries = list_journal_entries(entry_date=selected_date)
    if not entries:
        st.markdown(
            """
            <div class="stationery-card" style="text-align:center;">
                <p style="font-style:italic;color:#6B574C;margin:0;">
                    Your quiet page is waiting whenever you want to leave a few words behind.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    editing_id = st.session_state.get("editing_journal_id")
    confirm_del_id = st.session_state.get("confirm_delete_journal_id")

    for entry in entries:
        if editing_id == entry.id:
            with st.form(f"edit_journal_{entry.id}"):
                new_t = st.text_input("Heading", value=entry.title)
                new_d = st.date_input("Date", value=entry.entry_date, key=f"jd_{entry.id}")
                new_c = st.text_area("Entry", value=entry.content, height=160)
                b1, b2 = st.columns(2)
                save_b = b1.form_submit_button("Save changes", type="primary", use_container_width=True)
                cancel_b = b2.form_submit_button("Cancel", use_container_width=True)

            if save_b:
                _, err = update_journal_entry(entry.id, content=new_c, entry_date=new_d, title=new_t)
                if err:
                    render_banner(err, variant="terracotta")
                else:
                    st.session_state["editing_journal_id"] = None
                    st.rerun()
            elif cancel_b:
                st.session_state["editing_journal_id"] = None
                st.rerun()
            continue

        heading = entry.title if entry.title else "Quiet reflection"
        st.markdown(
            f"""
            <div class="stationery-card">
                <div class="page-eyebrow" style="margin-bottom:0.2rem;">{escape_html(format_display_date(entry.entry_date))}</div>
                <h4 style="font-family:'Cormorant Garamond',Georgia,serif;font-size:1.25rem;
                    font-weight:600;margin:0 0 0.55rem;color:#49382F;">
                    {escape_html(heading)}
                </h4>
                <p style="font-family:'Lora',Georgia,serif;font-size:0.98rem;line-height:1.8;
                   color:#49382F;margin:0;">
                    {escape_html_paragraphs(entry.content)}
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if confirm_del_id == entry.id:
            render_banner("Delete this journal entry permanently? This cannot be undone.", variant="terracotta")
            dc1, dc2 = st.columns(2)
            if dc1.button("Yes, delete entry", key=f"confirm_del_j_{entry.id}", type="primary", use_container_width=True):
                delete_journal_entry(entry.id)
                st.session_state.pop("confirm_delete_journal_id", None)
                st.rerun()
            if dc2.button("Keep it", key=f"cancel_del_j_{entry.id}", use_container_width=True):
                st.session_state.pop("confirm_delete_journal_id", None)
                st.rerun()
        else:
            ec1, ec2, _ = st.columns([0.85, 0.85, 2.5])
            if ec1.button("Edit", key=f"edit_j_{entry.id}", use_container_width=True):
                st.session_state["editing_journal_id"] = entry.id
                st.rerun()
            if ec2.button("Delete", key=f"ask_del_j_{entry.id}", use_container_width=True):
                st.session_state["confirm_delete_journal_id"] = entry.id
                st.rerun()
