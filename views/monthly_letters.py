"""Monthly Surprise Letters (January–June 2027) with server-side date gating."""

from __future__ import annotations

import streamlit as st

from components.envelope import render_letter_paper, render_mini_envelope_card, render_page_header
from components.notifications import render_banner
from utils.config import AppSettings
from utils.content_loader import get_monthly_letters_view_state, get_next_locked_monthly_letter
from utils.date_utils import format_display_date, parse_iso_date, today_in_tz


def render_monthly_letters_page(settings: AppSettings) -> None:
    today = today_in_tz(settings.timezone, settings.app_today_override)

    render_page_header(
        eyebrow="January – June 2027",
        title="Monthly Surprise Letters",
        subtitle="Six sealed notes waiting quietly to unfold, one month at a time.",
    )

    letters = get_monthly_letters_view_state(today)
    next_locked = get_next_locked_monthly_letter(today)

    if next_locked:
        dt = parse_iso_date(next_locked["unlock_date"])
        date_str = format_display_date(dt) if dt else next_locked["unlock_date"]
        render_banner(
            f"Next sealed envelope ({next_locked['month_name']}) opens on {date_str}.",
            variant="gold",
        )
    else:
        render_banner(
            "All six monthly letters have unfolded. Re-read them anytime you like.",
            variant="sage",
        )

    active_id = st.session_state.get("active_monthly_letter_id")
    active = next((l for l in letters if l["id"] == active_id and l["unlocked"]), None)

    if active is not None:
        if st.button("← Back to monthly envelopes", key="back_to_monthly", use_container_width=False):
            st.session_state["active_monthly_letter_id"] = None
            st.rerun()

        render_letter_paper(
            meta=f"{active['month_name']} · {active['theme']}",
            title=active["month_name"],
            greeting=active["greeting"],
            paragraphs=active["paragraphs"],
            closing=active.get("closing"),
            signature=active.get("signature"),
            handwritten_body=False,
        )
        return

    st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)

    cols_per_row = 3
    for i in range(0, len(letters), cols_per_row):
        row = letters[i : i + cols_per_row]
        cols = st.columns(cols_per_row)
        for col, item in zip(cols, row):
            dt = parse_iso_date(item["unlock_date"])
            date_str = format_display_date(dt) if dt else item["unlock_date"]
            with col:
                if item["unlocked"]:
                    render_mini_envelope_card(
                        category=item["month_name"],
                        title=item["theme"],
                        status_text="Unsealed — ready to read",
                        seal_char="P",
                        seal_variant="gold",
                    )
                    if st.button("Read letter", key=f"read_ml_{item['id']}", type="primary", use_container_width=True):
                        st.session_state["active_monthly_letter_id"] = item["id"]
                        st.rerun()
                else:
                    render_mini_envelope_card(
                        category=item["month_name"],
                        title="A little surprise is waiting for you.",
                        status_text=f"Opens {date_str}",
                        seal_char="✦",
                        seal_variant="sealed",
                    )
                    st.button(
                        f"Sealed until {date_str}",
                        key=f"locked_ml_{item['id']}",
                        disabled=True,
                        use_container_width=True,
                    )
                st.markdown("<div style='height:0.55rem;'></div>", unsafe_allow_html=True)
