"""My Little Steps — Personal, private task management view."""

from __future__ import annotations

import streamlit as st

from components.cards import render_gentle_progress
from components.envelope import render_page_header
from components.notifications import render_banner
from models.database_models import TASK_CATEGORIES, TASK_PRIORITIES
from services.task_service import (
    create_task,
    delete_task,
    gentle_progress_message,
    get_task_stats,
    list_tasks,
    set_task_completed,
    update_task,
)
from utils.config import AppSettings
from utils.date_utils import format_display_date, today_in_tz
from utils.validators import escape_html, escape_html_paragraphs


def render_tasks_page(settings: AppSettings) -> None:
    today = today_in_tz(settings.timezone, settings.app_today_override)

    render_page_header(
        eyebrow="Private To-Do Space",
        title="One small step at a time.",
        subtitle="Progress, not perfection. Everything here stays strictly private.",
    )

    stats = get_task_stats()
    render_gentle_progress(
        completed=stats["completed"],
        total=stats["total"],
        message=gentle_progress_message(stats["completed"]),
    )

    # Add a new task
    with st.expander("＋ Add a little step", expanded=(stats["total"] == 0)):
        with st.form("add_task_form", clear_on_submit=True):
            title = st.text_input("What is one small step?", placeholder="e.g., Read about two Master's programmes")
            c1, c2, c3 = st.columns(3)
            with c1:
                category = st.selectbox("Category", TASK_CATEGORIES, index=3)
            with c2:
                priority = st.selectbox("Priority (optional)", TASK_PRIORITIES, index=0)
            with c3:
                has_due = st.checkbox("Add optional date", value=False)
                due_date = st.date_input("Date", value=today, disabled=not has_due) if has_due else None
            notes = st.text_area("Notes (optional)", height=80, placeholder="Any gentle details or thoughts…")
            submitted = st.form_submit_button("Save step privately", type="primary", use_container_width=True)

        if submitted:
            created, err = create_task(
                title=title,
                description=notes,
                category=category,
                priority=priority,
                due_date=due_date if has_due else None,
            )
            if err:
                render_banner(err, variant="terracotta")
            elif created:
                st.toast("Saved gently to My Little Steps.")
                st.rerun()

    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

    # View selector & filters
    view_labels = {
        "Today": "today",
        "Upcoming": "upcoming",
        "All tasks": "all",
        "Completed": "completed",
    }
    selected_view_label = st.radio(
        "View",
        list(view_labels.keys()),
        horizontal=True,
        label_visibility="collapsed",
        key="tasks_view_radio",
    )
    active_view = view_labels[selected_view_label]

    f1, f2, f3 = st.columns([1.8, 1.1, 1.1])
    with f1:
        search = st.text_input("Search", placeholder="Search your steps…", label_visibility="collapsed", key="task_search")
    with f2:
        cat_filter = st.selectbox("Category", ["All"] + list(TASK_CATEGORIES), label_visibility="collapsed", key="task_cat_filter")
    with f3:
        prio_filter = st.selectbox("Priority", ["All"] + list(TASK_PRIORITIES), label_visibility="collapsed", key="task_prio_filter")

    tasks = list_tasks(
        view=active_view,
        today=today,
        category=cat_filter,
        priority=prio_filter,
        search=search,
    )

    if not tasks:
        empty_messages = {
            "today": "Nothing scheduled specifically for today. Enjoy the breathing room.",
            "upcoming": "No upcoming dated steps yet. Plan ahead only when it feels helpful.",
            "completed": "Completed steps will rest here as quiet proof of your effort.",
            "all": "No steps match this filter yet.",
        }
        st.markdown(
            f"""
            <div class="stationery-card" style="text-align:center;">
                <p style="font-style:italic;color:#6B574C;margin:0;">{escape_html(empty_messages[active_view])}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    editing_id = st.session_state.get("editing_task_id")

    for task in tasks:
        if editing_id == task.id:
            with st.form(f"edit_task_form_{task.id}"):
                st.markdown("**Edit step**")
                new_title = st.text_input("Title", value=task.title)
                ec1, ec2, ec3 = st.columns(3)
                with ec1:
                    cat_idx = TASK_CATEGORIES.index(task.category) if task.category in TASK_CATEGORIES else 5
                    new_cat = st.selectbox("Category", TASK_CATEGORIES, index=cat_idx)
                with ec2:
                    pr_idx = TASK_PRIORITIES.index(task.priority) if task.priority in TASK_PRIORITIES else 0
                    new_prio = st.selectbox("Priority", TASK_PRIORITIES, index=pr_idx)
                with ec3:
                    use_due = st.checkbox("Has date", value=(task.due_date is not None), key=f"ed_hasdue_{task.id}")
                    new_due = st.date_input(
                        "Date",
                        value=task.due_date or today,
                        key=f"ed_due_{task.id}",
                        disabled=not use_due,
                    )
                new_notes = st.text_area("Notes", value=task.description, height=80)
                b1, b2 = st.columns(2)
                save_edit = b1.form_submit_button("Save changes", type="primary", use_container_width=True)
                cancel_edit = b2.form_submit_button("Cancel", use_container_width=True)

            if save_edit:
                _, err = update_task(
                    task_id=task.id,
                    title=new_title,
                    description=new_notes,
                    category=new_cat,
                    priority=new_prio,
                    due_date=new_due if use_due else None,
                )
                if err:
                    render_banner(err, variant="terracotta")
                else:
                    st.session_state["editing_task_id"] = None
                    st.rerun()
            elif cancel_edit:
                st.session_state["editing_task_id"] = None
                st.rerun()
            continue

        title_style = "text-decoration:line-through;opacity:0.68;" if task.completed else ""
        prio_tag = (
            f'<span class="tag-pill gold">{escape_html(task.priority)}</span>'
            if task.priority and task.priority != "None"
            else ""
        )
        due_tag = (
            f'<span class="tag-pill">{escape_html(format_display_date(task.due_date))}</span>'
            if task.due_date
            else ""
        )
        notes_html = (
            f'<p style="margin:0.45rem 0 0;font-size:0.93rem;color:#6B574C;line-height:1.55;">'
            f'{escape_html_paragraphs(task.description)}</p>'
            if task.description
            else ""
        )

        st.markdown(
            f"""
            <div class="stationery-card" style="margin-bottom:0.45rem;padding:1.05rem 1.25rem;">
                <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:0.6rem;flex-wrap:wrap;">
                    <div style="font-family:'Lora',Georgia,serif;font-size:1.04rem;font-weight:500;{title_style}">
                        {'✓ ' if task.completed else ''}{escape_html(task.title)}
                    </div>
                    <div>
                        <span class="tag-pill sage">{escape_html(task.category)}</span>
                        {prio_tag}
                        {due_tag}
                    </div>
                </div>
                {notes_html}
            </div>
            """,
            unsafe_allow_html=True,
        )

        a1, a2, a3, _ = st.columns([1.3, 0.9, 0.9, 1.5])
        with a1:
            toggle_label = "Reopen step" if task.completed else "Mark complete"
            if st.button(toggle_label, key=f"toggle_task_{task.id}", use_container_width=True):
                set_task_completed(task.id, not task.completed)
                st.rerun()
        with a2:
            if st.button("Edit", key=f"edit_task_{task.id}", use_container_width=True):
                st.session_state["editing_task_id"] = task.id
                st.rerun()
        with a3:
            if st.button("Delete", key=f"del_task_{task.id}", use_container_width=True):
                delete_task(task.id)
                st.rerun()
        st.markdown("<div style='height:0.3rem;'></div>", unsafe_allow_html=True)
