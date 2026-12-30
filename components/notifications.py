"""Gentle inline notice banner helpers."""

from __future__ import annotations

import streamlit as st

from utils.validators import escape_html


def render_banner(message: str, variant: str = "gold") -> None:
    """variant: 'gold', 'sage', or 'terracotta'."""
    cls = "gentle-banner" if variant == "gold" else f"gentle-banner {variant}"
    st.markdown(f'<div class="{cls}">{escape_html(message)}</div>', unsafe_allow_html=True)
