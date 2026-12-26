# ! واجهة ويب بـ Streamlit لمشروع متتبع المصاريف الشخصية مبنية على وحداتك (models, tracker, storage, reports)
from __future__ import annotations  # تفعيل استخدام أنواع البيانات الحديثة (Type Hints) في تعريف الدوال

from datetime import date  # استيراد date لتحديد تاريخ اليوم كقيمة افتراضية في خانة التاريخ
import streamlit as st  # استيراد مكتبة Streamlit لبناء واجهة الويب التفاعلية

from models import CATEGORIES, Expense  # استيراد التصنيفات الثابتة وكلاس المصروف من ملف models.py
from reports import (  # استيراد دوال التقارير والتحليل المالي من ملف reports.py
    calculate_category_summary,  # دالة حساب إجمالي الصرف لكل تصنيف
    calculate_summary,  # دالة حساب الملخص الإحصائي (العدد، الإجمالي، المتوسط، الأعلى، الأقل)
    filter_above_amount,  # دالة فلترة المصاريف الأكبر من مبلغ محدد
    sort_by_amount,  # دالة ترتيب المصاريف حسب المبلغ تصاعدياً أو تنازلياً
)  # إغلاق استيراد دوال reports.py
from storage import DEFAULT_FILE_PATH, load_expenses, save_expenses  # استيراد مسار الملف الافتراضي ودوال التحميل والحفظ الذري
from tracker import ExpenseTracker  # استيراد كلاس إدارة قائمة المصاريف في الذاكرة

st.set_page_config(  # ضبط الإعدادات الأساسية لصفحة المتصفح
    page_title="Personal Expense Tracker",  # عنوان الصفحة الذي يظهر في تاب المتصفح
    page_icon="💸",  # الأيقونة (Favicon) التي تظهر بجانب اسم التاب
    layout="wide",  # استخدام العرض الكامل للشاشة ليناسب عرض الجداول والرسوم البيانية
)  # إغلاق دالة إعدادات الصفحة

st.title("💸 Personal Expense Tracker")  # عرض العنوان الرئيسي الكبير في أعلى الصفحة
st.caption("Powered by your modular OOP engine (models, tracker, storage, reports)")  # عرض وصف مختصر يوضح اعتماد الواجهة على الكود المعياري بتاعك

if "tracker" not in st.session_state:  # فحص هل كائن التراكر غير موجود في ذاكرة الجلسة الحالية حتى لا يُعاد تحميله مع كل ضغطة
    loaded_expenses, warnings = load_expenses(DEFAULT_FILE_PATH)  # تحميل المصاريف المحفوظة وأي تحذيرات من ملف expenses.txt
    st.session_state.tracker = ExpenseTracker(loaded_expenses)  # إنشاء كائن ExpenseTracker وحفظه داخل ذاكرة الجلسة
    st.session_state.load_warnings = warnings  # حفظ تحذيرات التحميل داخل ذاكرة الجلسة لعرضها إن وجدت

tracker: ExpenseTracker = st.session_state.tracker  # أخذ مرجع مباشر لكائن التراكر من ذاكرة الجلسة لسهولة الاستخدام

if st.session_state.get("load_warnings"):  # فحص لو في أي تحذيرات ظهرت أثناء قراءة الملف لأول مرة
    with st.expander("Loading notices"):  # وضع التحذيرات داخل قائمة قابلة للطي حتى لا تزحم الشاشة
        for w in st.session_state.load_warnings:  # المرور على كل رسالة تحذير
            st.warning(w)  # عرض رسالة التحذير في شريط أصفر واضح


def persist() -> None:  # دالة مساعدة لحفظ المصاريف الحالية في الملف النصي بأمان عبر storage.py
    try:  # محاولة تنفيذ عملية الحفظ الذري على القرص
        save_expenses(tracker.get_all_expenses(), DEFAULT_FILE_PATH)  # حفظ نسخة من كل المصاريف في المسار الافتراضي
    except (OSError, TypeError, ValueError) as exc:  # اصطياد أي خطأ في الكتابة أو الصلاحيات بدون إسقاط التطبيق
        st.warning(f"Could not save to file ({exc}). Changes remain in memory.")  # تنبيه المستخدم إن البيانات لسه محفوظة في الذاكرة فقط


def expenses_to_rows(expenses: list[Expense]) -> list[dict[str, int | str | float]]:  # دالة مساعدة لتحويل قائمة كائنات Expense لصفوف قواميس
    return [item.to_dict() for item in expenses]  # استخدام to_dict() من models.py لتجهيز البيانات للعرض في جدول


tab_add, tab_view, tab_summary, tab_delete = st.tabs(  # تقسيم واجهة التطبيق إلى 4 تبويبات رئيسية واضحة
    ["➕ Add Expense", "📋 View & Search", "📊 Summary & Reports", "🗑️ Delete"]  # أسماء التبويبات مع الأيقونات
)  # إغلاق تعريف التبويبات

with tab_add:  # محتوى التبويب الأول: إضافة مصروف جديد
    st.subheader("Add a New Expense")  # عنوان فرعي للتبويب
    with st.form("add_expense_form", clear_on_submit=True):  # إنشاء نموذج إدخال مع تفريغ الخانات تلقائياً بعد الإضافة
        col1, col2 = st.columns(2)  # تقسيم عرض النموذج إلى عمودين لتنظيم الخانات بشكل شيك
        with col1:  # محتوى العمود الأول (الشمال)
            title = st.text_input("Title", placeholder="e.g., Lunch, Metro ticket")  # خانة إدخال عنوان المصروف
            category = st.selectbox("Category", options=CATEGORIES)  # قائمة منسدلة لاختيار التصنيف من القائمة الرسمية
        with col2:  # محتوى العمود الثاني (اليمين)
            amount = st.number_input("Amount", min_value=0.01, step=1.0, format="%.2f")  # خانة إدخال المبلغ برقم موجب ومنزلتين عشريتين
            expense_date = st.date_input("Date", value=date.today())  # أداة اختيار التاريخ بقيمة افتراضية هي تاريخ اليوم

        submitted = st.form_submit_button("Add Expense", type="primary")  # زر إرسال النموذج لإضافة المصروف
        if submitted:  # لو المستخدم ضغط على زر الإضافة
            try:  # محاولة إنشاء وحفظ المصروف مع الاستفادة من كل تحققات models.py
                new_expense = tracker.add_expense(  # استدعاء دالة الإضافة في كائن التراكر
                    title=title,  # تمرير العنوان المدخل
                    amount=float(amount),  # تمرير المبلغ كـ float
                    category=category,  # تمرير التصنيف المختار
                    expense_date=expense_date.isoformat(),  # تحويل التاريخ لصيغة YYYY-MM-DD النصية المطلوبة
                )  # إغلاق استدعاء add_expense
                persist()  # الحفظ التلقائي الفوري في الملف النصي
                st.success(f"Added: {new_expense.display_details()}")  # عرض رسالة نجاح خضراء بتفاصيل المصروف الجديد
            except (ValueError, TypeError, OverflowError) as exc:  # اصطياد أي خطأ تحقق (مثل عنوان فاضي أو يحتوي على |)
                st.error(str(exc))  # عرض رسالة الخطأ بوضوح للمستخدم

with tab_view:  # محتوى التبويب الثاني: عرض الكل والبحث بالتصنيف
    st.subheader("All Expenses & Category Search")  # عنوان فرعي للتبويب
    selected_cat = st.selectbox("Filter by category", options=["All"] + list(CATEGORIES))  # قائمة منسدلة لاختيار الكل أو تصنيف محدد
    if selected_cat == "All":  # لو المستخدم اختار عرض كل المصاريف
        displayed = tracker.get_all_expenses()  # جلب نسخة من كل المصاريف المسجلة
    else:  # لو المستخدم اختار تصنيف معين للبحث
        displayed = tracker.search_by_category(selected_cat)  # تنفيذ البحث بالتصنيف من خلال كلاس التراكر

    if not displayed:  # لو القائمة الناتجة فاضية
        st.info(  # عرض رسالة معلومات زرقاء مناسبة للسياق
            "No expenses recorded yet."  # لو مفيش مصاريف متسجلة أصلاً
            if selected_cat == "All"  # شرط التحقق من اختيار الكل
            else f"No expenses found in '{selected_cat}'."  # لو التصنيف المختار مفيهوش مصاريف
        )  # إغلاق رسالة المعلومات
    else:  # لو في مصاريف للعرض
        st.dataframe(expenses_to_rows(displayed), use_container_width=True, hide_index=True)  # عرض البيانات في جدول تفاعلي بعرض الصفحة بدون عمود الفهرس

with tab_summary:  # محتوى التبويب الثالث: الملخص الإحصائي والتقارير الإضافية
    st.subheader("Expense Summary")  # عنوان فرعي للتبويب
    all_expenses = tracker.get_all_expenses()  # جلب كل المصاريف الحالية
    summary = calculate_summary(all_expenses)  # حساب الإحصائيات الأساسية من ملف reports.py

    if summary is None:  # لو مفيش مصاريف مسجلة لسه
        st.info("No expenses recorded yet. Add an expense first.")  # عرض رسالة تنبه المستخدم بإضافة مصروف أولاً
    else:  # لو في مصاريف جاهزة للتحليل
        c1, c2, c3, c4 = st.columns(4)  # تقسيم الصف إلى 4 أعمدة لعرض مؤشرات الأداء (Metrics)
        c1.metric("Total Records", summary["count"])  # عرض إجمالي عدد السجلات
        c2.metric("Total Spending", f"{summary['total']:.2f}")  # عرض إجمالي الصرف بمنزلتين عشريتين
        c3.metric("Average Expense", f"{summary['average']:.2f}")  # عرض متوسط قيمة المصروف الواحد
        c4.metric("Highest / Lowest", f"{summary['max_amount']:.2f} / {summary['min_amount']:.2f}")  # عرض أعلى وأقل مصروف

        st.markdown("#### Category Summary")  # عنوان قسم ملخص التصنيفات
        category_totals = calculate_category_summary(all_expenses)  # حساب إجمالي كل تصنيف من reports.py
        st.bar_chart(category_totals)  # رسم بياني بالأعمدة (Bar Chart) يوضح الصرف لكل تصنيف

        st.divider()  # خط فاصل أفقي قبل خيارات التقارير الإضافية
        st.markdown("#### More Report Options")  # عنوان قسم الفلترة والترتيب
        r_col1, r_col2 = st.columns(2)  # تقسيم القسم لعمودين: عمود للفلترة وعمود للترتيب
        with r_col1:  # محتوى عمود الفلترة
            min_threshold = st.number_input(  # خانة إدخال حد الفلترة بالمبلغ
                "Filter expenses greater than (>)", min_value=0.0, step=10.0, format="%.2f"  # تقبل صفر فأكثر مع منزلتين عشريتين
            )  # إغلاق number_input
            filtered = filter_above_amount(all_expenses, float(min_threshold))  # تطبيق دالة الفلترة من reports.py
            st.caption(f"Showing {len(filtered)} expense(s) above {min_threshold:.2f}")  # توضيح عدد المصاريف المطابقة للشرط
            if filtered:  # لو في نتائج مطابقة للفلتر
                st.dataframe(expenses_to_rows(filtered), use_container_width=True, hide_index=True)  # عرض المصاريف المفلترة في جدول
        with r_col2:  # محتوى عمود الترتيب
            sort_order = st.radio(  # أزرار اختيار (Radio) لتحديد اتجاه الترتيب
                "Sort by amount",  # عنوان الخيارات
                options=["Lowest to Highest", "Highest to Lowest"],  # خيارات الترتيب التصاعدي والتنازلي
                horizontal=True,  # عرض الخيارات أفقياً جنب بعض
            )  # إغلاق radio
            sorted_list = sort_by_amount(  # استدعاء دالة الترتيب من reports.py
                all_expenses, descending=(sort_order == "Highest to Lowest")  # تمرير True لو المستخدم اختار التنازلي
            )  # إغلاق استدعاء sort_by_amount
            st.dataframe(expenses_to_rows(sorted_list), use_container_width=True, hide_index=True)  # عرض القائمة المرتبة في جدول

with tab_delete:  # محتوى التبويب الرابع: حذف مصروف بالـ ID
    st.subheader("Delete an Expense")  # عنوان فرعي للتبويب
    all_expenses = tracker.get_all_expenses()  # جلب كل المصاريف الحالية
    if not all_expenses:  # لو مفيش مصاريف مسجلة للحذف
        st.info("No expenses recorded yet.")  # عرض رسالة واضحة
    else:  # لو في مصاريف موجودة
        st.dataframe(expenses_to_rows(all_expenses), use_container_width=True, hide_index=True)  # عرض الجدول عشان المستخدم يشوف الـ IDs بسهولة
        id_options = [item.expense_id for item in all_expenses]  # استخراج قائمة بأرقام الـ ID المتاحة فقط
        selected_id = st.selectbox("Select expense ID to delete", options=id_options)  # قائمة منسدلة لاختيار الـ ID المطلوب حذفه
        if st.button("Delete Selected Expense", type="secondary"):  # زر تنفيذ الحذف
            try:  # طبقة أمان حول عملية الحذف
                deleted = tracker.delete_expense(int(selected_id))  # استدعاء دالة الحذف من التراكر
                if deleted:  # لو تم الحذف بنجاح
                    persist()  # الحفظ التلقائي الفوري بعد الحذف
                    st.success(f"Expense #{selected_id} deleted successfully.")  # عرض رسالة تأكيد الحذف
                    st.rerun()  # إعادة تحديث الصفحة فوراً لاختفاء المصروف من الجدول وباقي التبويبات
                else:  # لو الـ ID غير موجود
                    st.error(f"No expense found with ID {selected_id}.")  # عرض رسالة خطأ واضحة
            except (ValueError, TypeError) as exc:  # اصطياد أي خطأ في نوع أو قيمة الـ ID
                st.error(str(exc))  # عرض سبب الخطأ للمستخدم