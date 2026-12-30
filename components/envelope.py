"""Vintage envelope, wax seal, and handwritten letter card renderers."""

from __future__ import annotations

from typing import Optional

import streamlit as st

from components.signature import DEFAULT_CLOSING, DEFAULT_SIGNATURE, build_signature_html
from utils.content_loader import load_svg
from utils.validators import escape_html, escape_html_paragraphs


def render_page_header(eyebrow: str, title: str, subtitle: str = "") -> None:
    """Render consistent vintage stationery page header with botanical divider."""
    divider_svg = load_svg("botanical_divider.svg")
    sub_html = f'<p class="page-subtitle">{escape_html(subtitle)}</p>' if subtitle else ""
    st.markdown(
        f"""
        <div class="page-header">
            <div class="page-eyebrow">{escape_html(eyebrow)}</div>
            <h1 class="page-title">{escape_html(title)}</h1>
            {sub_html}
            <div class="botanical-rule"><div style="width:170px;">{divider_svg}</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_hero_envelope(label: str = "For Muthe — New Year 2027", monogram: str = "P") -> None:
    """Render the large animated vintage envelope with wax seal."""
    st.markdown(
        f"""
        <div class="hero-envelope-wrap">
            <div class="vintage-envelope">
                <div class="envelope-wax-seal" aria-hidden="true">{escape_html(monogram)}</div>
                <div class="envelope-to-label">{escape_html(label)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_mini_envelope_card(
    category: str,
    title: str,
    status_text: str = "",
    seal_char: str = "P",
    seal_variant: str = "",  # "", "sealed", "gold"
) -> None:
    """Render an individual vintage mini-envelope card."""
    seal_cls = f"mini-seal-dot {seal_variant}".strip()
    status_html = f'<div class="mini-envelope-status">{escape_html(status_text)}</div>' if status_text else ""
    st.markdown(
        f"""
        <div class="mini-envelope-card">
            <div class="mini-envelope-flap"></div>
            <div class="{seal_cls}" aria-hidden="true">{escape_html(seal_char)}</div>
            <div class="mini-envelope-body">
                <div class="mini-envelope-category">{escape_html(category)}</div>
                <div class="mini-envelope-title">{escape_html(title)}</div>
                {status_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_letter_paper(
    meta: str,
    title: str,
    greeting: str,
    paragraphs: list[str],
    closing: Optional[str] = DEFAULT_CLOSING,
    signature: Optional[str] = DEFAULT_SIGNATURE,
    gentle_action: str = "",
    handwritten_body: bool = False,
) -> None:
    """Render a full handwritten/stationery letter card with escaped text."""
    body_cls = "letter-handwritten" if handwritten_body else "letter-body"
    para_html = "".join(f"<p>{escape_html_paragraphs(p)}</p>" for p in paragraphs if p)
    action_html = (
        f'<div class="letter-action-note"><strong>A gentle thought:</strong> {escape_html(gentle_action)}</div>'
        if gentle_action
        else ""
    )
    meta_html = f'<div class="letter-meta">{escape_html(meta)}</div>' if meta else ""
    title_html = f'<h2 class="letter-title">{escape_html(title)}</h2>' if title else ""
    signature_html = build_signature_html(closing=closing, signature=signature)

    st.markdown(
        f"""
        <div class="letter-paper">
            {meta_html}
            {title_html}
            <div class="letter-greeting">{escape_html(greeting)}</div>
            <div class="{body_cls}">{para_html}</div>
            {action_html}
            {signature_html}
        </div>
        """,
        unsafe_allow_html=True,
    )
