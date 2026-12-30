"""Reusable handwritten closing signature component."""

from __future__ import annotations

from typing import Optional

import streamlit as st

from utils.validators import escape_html

DEFAULT_CLOSING = "With love,"
DEFAULT_SIGNATURE = "Priyam ♡"


def resolve_signature(
    closing: Optional[str] = None,
    signature: Optional[str] = None,
) -> tuple[str, str]:
    """Return resolved (closing, signature) falling back to the default."""
    clean_closing = (closing or "").strip() or DEFAULT_CLOSING
    clean_signature = (signature or "").strip() or DEFAULT_SIGNATURE
    return clean_closing, clean_signature


def build_signature_html(
    closing: Optional[str] = None,
    signature: Optional[str] = None,
    centered: bool = False,
    margin_top: Optional[str] = None,
) -> str:
    """Build safe HTML for the handwritten closing signature."""
    resolved_closing, resolved_signature = resolve_signature(closing, signature)
    styles: list[str] = []
    if centered:
        styles.append("text-align:center;")
    if margin_top:
        styles.append(f"margin-top:{margin_top};")
    style_attr = f' style="{"".join(styles)}"' if styles else ""

    return (
        f'<div class="letter-signature"{style_attr}>'
        f"{escape_html(resolved_closing)}<br/>{escape_html(resolved_signature)}"
        f"</div>"
    )


def render_signature(
    closing: Optional[str] = None,
    signature: Optional[str] = None,
    centered: bool = False,
    margin_top: Optional[str] = None,
) -> None:
    """Render the reusable handwritten closing signature in Streamlit."""
    st.markdown(
        build_signature_html(
            closing=closing,
            signature=signature,
            centered=centered,
            margin_top=margin_top,
        ),
        unsafe_allow_html=True,
    )
