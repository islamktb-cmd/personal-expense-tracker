from __future__ import annotations

from datetime import date
import streamlit as st

from models import CATEGORIES, Expense
from reports import (
    calculate_category_summary,
    calculate_summary,
    filter_above_amount,
    sort_by_amount,
)
from storage import DEFAULT_FILE_PATH, load_expenses, save_expenses
from tracker import ExpenseTracker

st.set_page_config(
    page_title="Personal Expense Tracker",
    page_icon="💸",
    layout="wide",
)

st.title("💸 Personal Expense Tracker")
st.caption("Powered by your modular OOP engine (models, tracker, storage, reports)")

# تهيئة التراكر مرة واحدة فقط داخل session_state حتى لا تُعاد قراءة الملف مع كل ضغطة
if "tracker" not in st.session_state:
    loaded_expenses, warnings = load_expenses(DEFAULT_FILE_PATH)
    st.session_state.tracker = ExpenseTracker(loaded_expenses)
    st.session_state.load_warnings = warnings

tracker: ExpenseTracker = st.session_state.tracker

# عرض أي تحذيرات ظهرت عند تحميل expenses.txt لأول مرة
if st.session_state.get("load_warnings"):
    with st.expander("Loading notices"):
        for w in st.session_state.load_warnings:
            st.warning(w)


def persist() -> None:
    """حفظ المصاريف بأمان عبر storage.py"""
    try:
        save_expenses(tracker.get_all_expenses(), DEFAULT_FILE_PATH)
    except (OSError, TypeError, ValueError) as exc:
        st.warning(f"Could not save to file ({exc}). Changes remain in memory.")


def expenses_to_rows(expenses: list[Expense]) -> list[dict[str, int | str | float]]:
    """تحويل كائنات Expense إلى صفوف جاهزة للعرض في جدول"""
    return [item.to_dict() for item in expenses]


# تقسيم الواجهة لـ 4 تبويبات واضحة
tab_add, tab_view, tab_summary, tab_delete = st.tabs(
    ["➕ Add Expense", "📋 View & Search", "📊 Summary & Reports", "🗑️ Delete"]
)

# 1. تبويب إضافة مصروف
with tab_add:
    st.subheader("Add a New Expense")
    with st.form("add_expense_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            title = st.text_input("Title", placeholder="e.g., Lunch, Metro ticket")
            category = st.selectbox("Category", options=CATEGORIES)
        with col2:
            amount = st.number_input("Amount", min_value=0.01, step=1.0, format="%.2f")
            expense_date = st.date_input("Date", value=date.today())

        submitted = st.form_submit_button("Add Expense", type="primary")
        if submitted:
            try:
                new_expense = tracker.add_expense(
                    title=title,
                    amount=float(amount),
                    category=category,
                    expense_date=expense_date.isoformat(),
                )
                persist()
                st.success(f"Added: {new_expense.display_details()}")
            except (ValueError, TypeError, OverflowError) as exc:
                st.error(str(exc))

# 2. تبويب العرض والبحث بالتصنيف
with tab_view:
    st.subheader("All Expenses & Category Search")
    selected_cat = st.selectbox("Filter by category", options=["All"] + list(CATEGORIES))
    if selected_cat == "All":
        displayed = tracker.get_all_expenses()
    else:
        displayed = tracker.search_by_category(selected_cat)

    if not displayed:
        st.info(
            "No expenses recorded yet."
            if selected_cat == "All"
            else f"No expenses found in '{selected_cat}'."
        )
    else:
        st.dataframe(expenses_to_rows(displayed), use_container_width=True, hide_index=True)

# 3. تبويب الملخص والتقارير الإضافية
with tab_summary:
    st.subheader("Expense Summary")
    all_expenses = tracker.get_all_expenses()
    summary = calculate_summary(all_expenses)

    if summary is None:
        st.info("No expenses recorded yet. Add an expense first.")
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Records", summary["count"])
        c2.metric("Total Spending", f"{summary['total']:.2f}")
        c3.metric("Average Expense", f"{summary['average']:.2f}")
        c4.metric("Highest / Lowest", f"{summary['max_amount']:.2f} / {summary['min_amount']:.2f}")

        st.markdown("#### Category Summary")
        category_totals = calculate_category_summary(all_expenses)
        st.bar_chart(category_totals)

        st.divider()
        st.markdown("#### More Report Options")
        r_col1, r_col2 = st.columns(2)
        with r_col1:
            min_threshold = st.number_input(
                "Filter expenses greater than (>)", min_value=0.0, step=10.0, format="%.2f"
            )
            filtered = filter_above_amount(all_expenses, float(min_threshold))
            st.caption(f"Showing {len(filtered)} expense(s) above {min_threshold:.2f}")
            if filtered:
                st.dataframe(expenses_to_rows(filtered), use_container_width=True, hide_index=True)
        with r_col2:
            sort_order = st.radio(
                "Sort by amount",
                options=["Lowest to Highest", "Highest to Lowest"],
                horizontal=True,
            )
            sorted_list = sort_by_amount(
                all_expenses, descending=(sort_order == "Highest to Lowest")
            )
            st.dataframe(expenses_to_rows(sorted_list), use_container_width=True, hide_index=True)

# 4. تبويب حذف مصروف
with tab_delete:
    st.subheader("Delete an Expense")
    all_expenses = tracker.get_all_expenses()
    if not all_expenses:
        st.info("No expenses recorded yet.")
    else:
        st.dataframe(expenses_to_rows(all_expenses), use_container_width=True, hide_index=True)
        id_options = [item.expense_id for item in all_expenses]
        selected_id = st.selectbox("Select expense ID to delete", options=id_options)
        if st.button("Delete Selected Expense", type="secondary"):
            try:
                deleted = tracker.delete_expense(int(selected_id))
                if deleted:
                    persist()
                    st.success(f"Expense #{selected_id} deleted successfully.")
                    st.rerun()
                else:
                    st.error(f"No expense found with ID {selected_id}.")
            except (ValueError, TypeError) as exc:
                st.error(str(exc))