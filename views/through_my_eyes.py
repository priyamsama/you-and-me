"""Through My Eyes — Editable appreciation cards and random reminder reveal."""

from __future__ import annotations

import random

import streamlit as st

from components.cards import render_appreciation_card
from components.envelope import render_page_header
from components.signature import build_signature_html
from utils.config import AppSettings
from utils.content_loader import load_through_my_eyes
from utils.validators import escape_html


def render_through_my_eyes_page(settings: AppSettings) -> None:
    render_page_header(
        eyebrow="With Warmth & Honesty",
        title="Through My Eyes",
        subtitle="Things I see in you that you sometimes forget to see in yourself.",
    )

    cards = load_through_my_eyes()
    if not cards:
        st.info("No appreciation cards found in content/through_my_eyes.json.")
        return

    _, mid, _ = st.columns([1, 1.8, 1])
    with mid:
        if st.button("Remind me who I am", key="remind_who_i_am_btn", type="primary", use_container_width=True):
            prev_id = st.session_state.get("highlighted_eye_card_id")
            candidates = [c for c in cards if c.get("id") != prev_id] if len(cards) > 1 else cards
            chosen = random.choice(candidates)
            st.session_state["highlighted_eye_card_id"] = chosen.get("id")
            st.rerun()

    highlighted_id = st.session_state.get("highlighted_eye_card_id")
    if highlighted_id:
        chosen = next((c for c in cards if c.get("id") == highlighted_id), None)
        if chosen:
            card_sig = build_signature_html(
                closing=chosen.get("closing"),
                signature=chosen.get("signature"),
                centered=True,
                margin_top="0.9rem",
            )
            st.markdown(
                '<div class="letter-paper" style="max-width:660px;text-align:center;margin-top:0.9rem;">'
                '<div class="letter-meta">Just for you right now</div>'
                '<h2 style="font-family:\'Caveat\',cursive;font-size:2.15rem;color:#8E564E;margin:0.2rem 0 0.7rem;">'
                f'{escape_html(chosen.get("title", ""))}'
                '</h2>'
                '<p style="font-family:\'Lora\',Georgia,serif;font-size:1.06rem;line-height:1.85;margin:0;">'
                f'{escape_html(chosen.get("description", ""))}'
                '</p>'
                f'{card_sig}'
                '</div>',
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)

    cols_per_row = 2
    for i in range(0, len(cards), cols_per_row):
        row = cards[i : i + cols_per_row]
        cols = st.columns(cols_per_row)
        for col, card in zip(cols, row):
            with col:
                render_appreciation_card(
                    title=card.get("title", ""),
                    description=card.get("description", ""),
                )
