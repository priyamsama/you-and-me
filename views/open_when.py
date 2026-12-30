"""Core feature: 18 interactive 'Open When' vintage envelopes."""

from __future__ import annotations

import streamlit as st

from components.envelope import render_letter_paper, render_mini_envelope_card, render_page_header
from services.favourite_service import get_favourite_letter_ids, toggle_favourite_letter
from utils.config import AppSettings
from utils.content_loader import load_open_when_letters


def render_open_when_page(settings: AppSettings) -> None:
    render_page_header(
        eyebrow="Handwritten Collection",
        title="Open When You Need Me",
        subtitle="Eighteen quiet envelopes, ready whenever your heart asks for one. Nothing here sends any notification.",
    )

    letters = load_open_when_letters()
    if not letters:
        st.info("No letters were found in content/letters.json.")
        return

    favourites = get_favourite_letter_ids()
    active_id = st.session_state.get("active_letter_id")
    active_letter = next((l for l in letters if l.get("id") == active_id), None)

    # Opened letter view
    if active_letter is not None:
        is_fav = active_letter["id"] in favourites
        top_l, top_r = st.columns([1.4, 1])
        with top_l:
            if st.button("← Back to all envelopes", key="back_to_envelopes", use_container_width=True):
                st.session_state["active_letter_id"] = None
                st.rerun()
        with top_r:
            fav_label = "★ Saved in Favourites" if is_fav else "☆ Save as Favourite"
            if st.button(fav_label, key=f"fav_open_{active_letter['id']}", use_container_width=True):
                toggle_favourite_letter(active_letter["id"])
                st.rerun()

        render_letter_paper(
            meta=active_letter.get("category", "Open When"),
            title=active_letter.get("title", ""),
            greeting=active_letter.get("greeting", f"Dear {settings.recipient_name},"),
            paragraphs=active_letter.get("body", []),
            gentle_action=active_letter.get("gentle_action", ""),
            closing=active_letter.get("closing", "With love,"),
            signature=active_letter.get("signature", settings.sender_name),
            handwritten_body=False,
        )

        # Gentle next/previous letter navigation
        idx = next((i for i, l in enumerate(letters) if l["id"] == active_letter["id"]), 0)
        p_col, n_col = st.columns(2)
        with p_col:
            if idx > 0 and st.button("← Previous envelope", key="prev_letter_btn", use_container_width=True):
                st.session_state["active_letter_id"] = letters[idx - 1]["id"]
                st.rerun()
        with n_col:
            if idx < len(letters) - 1 and st.button("Next envelope →", key="next_letter_btn", use_container_width=True):
                st.session_state["active_letter_id"] = letters[idx + 1]["id"]
                st.rerun()
        return

    # Filter bar
    categories = ["All"] + sorted({l.get("category", "Note") for l in letters})
    f1, f2 = st.columns([1.8, 1.2])
    with f1:
        selected_cat = st.selectbox("Filter by mood", categories, key="ow_cat_filter")
    with f2:
        st.markdown("<div style='height:1.75rem;'></div>", unsafe_allow_html=True)
        only_favs = st.checkbox(f"Favourites only ({len(favourites)})", key="ow_fav_only")

    filtered = [
        l for l in letters
        if (selected_cat == "All" or l.get("category") == selected_cat)
        and (not only_favs or l.get("id") in favourites)
    ]

    if not filtered:
        st.markdown(
            """
            <div class="stationery-card" style="text-align:center;">
                <p style="font-style:italic;color:#6B574C;margin:0;">
                    No envelopes match this filter yet. You can star any letter after opening it to keep it close here.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    monogram = (settings.sender_name[:1] or "P").upper()
    cols_per_row = 3
    for i in range(0, len(filtered), cols_per_row):
        row = filtered[i : i + cols_per_row]
        cols = st.columns(cols_per_row)
        for col, letter in zip(cols, row):
            lid = letter["id"]
            is_fav = lid in favourites
            with col:
                render_mini_envelope_card(
                    category=letter.get("category", "Note"),
                    title=letter.get("title", ""),
                    status_text="★ Favourite" if is_fav else "Tap to unseal",
                    seal_char="★" if is_fav else monogram,
                    seal_variant="gold" if is_fav else "",
                )
                if st.button("Open envelope", key=f"open_letter_{lid}", use_container_width=True):
                    st.session_state["active_letter_id"] = lid
                    st.rerun()
                st.markdown("<div style='height:0.55rem;'></div>", unsafe_allow_html=True)
