#TODO: المرحلة الخامسة والأخيرة في الكود (main.py) — باقي ملفات التسليم (expenses.txt و README.md) في الخطوة الجاية
from __future__ import annotations  # تفعيل استخدام أنواع البيانات الحديثة (Type Hints) في تعريف الدوال
from datetime import date  # استيراد date لتوفير تاريخ اليوم كقيمة افتراضية عند الضغط على Enter
import math  # استيراد math لاستخدام isfinite ورفض القيم غير المنتهية مثل nan و inf
from typing import Callable  # استيراد Callable لتوضيح نوع الدوال داخل قاموس التوجيه
from models import CATEGORIES, Expense, validate_category, validate_date  # استيراد التصنيفات وكلاس المصروف ودوال التحقق
from reports import (  # استيراد دوال التقارير والتحليل من ملف reports.py
    calculate_category_summary,  # دالة إجمالي الصرف لكل تصنيف
    calculate_summary,  # دالة الملخص الإحصائي (SUM, AVG, MAX, MIN)
    filter_above_amount,  # دالة الفلترة فوق مبلغ محدد
    sort_by_amount,  # دالة الترتيب حسب المبلغ تصاعدي أو تنازلي
)  # إغلاق استيراد دوال reports.py
from storage import DEFAULT_FILE_PATH, load_expenses, save_expenses  # استيراد مسار الملف الافتراضي ودوال التحميل والحفظ
from tracker import ExpenseTracker  # استيراد كلاس إدارة قائمة المصاريف

CANCEL_COMMANDS: frozenset[str] = frozenset({"b", "back", "q"})  # أوامر الإلغاء الثابتة للرجوع للقائمة السابقة من أي إدخال
MenuHandler = Callable[[ExpenseTracker], None]  # اسم مختصر لنوع دوال معالجة اختيارات القائمة الرئيسية


def display_expenses(expenses: list[Expense], empty_message: str) -> None:  # دالة مساعدة موحّدة لطباعة أي قائمة مصاريف (DRY)
    if not expenses:  # لو القائمة فاضية نعرض رسالة واضحة بدل شاشة فاضية
        print(empty_message)  # طباعة الرسالة المناسبة للسياق (عرض، بحث، أو فلترة)
        return  # الخروج من الدالة بعد طباعة الرسالة
    lines = [item.display_details() for item in expenses]  # تجهيز سطور العرض باستخدام list comprehension
    print("\n".join(lines))  # طباعة كل السطور مجمّعة بسطر جديد بينها


def persist_expenses(tracker: ExpenseTracker, label: str) -> bool:  # دالة مساعدة للحفظ الآمن في الملف مع إرجاع نجاح أو فشل
    try:  # محاولة حفظ كل المصاريف الحالية ذرّياً على القرص
        save_expenses(tracker.get_all_expenses(), DEFAULT_FILE_PATH)  # استدعاء الحفظ الذري بمسار expenses.txt المثبّت
        print(f"{label} Saved to '{DEFAULT_FILE_PATH.name}'.")  # تأكيد نجاح الحفظ للمستخدم مع اسم الملف
        return True  # إرجاع True لتأكيد إن البيانات اتحفظت فعلاً
    except (OSError, TypeError, ValueError) as exc:  # اصطياد أي خطأ كتابة أو صلاحيات بدون إسقاط البرنامج
        print(f"Warning: could not save data ({exc}). Changes remain in memory.")  # تنبيه المستخدم إن البيانات لسه في الذاكرة فقط
        return False  # إرجاع False عشان الواجهة تقرر التصرف المناسب (زي تأكيد الخروج)


def prompt_title() -> str | None:  # دالة قراءة عنوان المصروف والتحقق منه مع خيار الرجوع
    while True:  # حلقة لإعادة الطلب لحد ما المستخدم يدخل عنوان سليم أو يلغي
        raw = input("Enter expense title (or 'b' to cancel): ").strip()  # قراءة العنوان وحذف المسافات من الطرفين
        if raw.lower() in CANCEL_COMMANDS:  # فحص لو المستخدم عايز يرجع للقائمة الرئيسية
            return None  # إرجاع None كإشارة إلغاء
        if not raw:  # منع قبول عنوان فاضي أو مسافات فقط
            print("Title cannot be empty.")  # رسالة خطأ واضحة للمستخدم
            continue  # إعادة السؤال من جديد
        if "|" in raw or "\n" in raw or "\r" in raw:  # منع الرموز اللي بتكسر تنسيق expenses.txt
            print("Title cannot contain '|' or newline characters.")  # تنبيه المستخدم بالرمز الممنوع
            continue  # إعادة السؤال من جديد
        return raw  # إرجاع العنوان السليم بعد نجاح الفحص


def prompt_float(prompt_text: str, allow_zero: bool = False) -> float | None:  # دالة موحّدة لقراءة مبلغ موجب أو حد فلترة غير سالب (DRY)
    while True:  # حلقة لإعادة الطلب لحد إدخال رقم صحيح أو أمر إلغاء
        raw = input(f"{prompt_text} (or 'b' to cancel): ").strip()  # قراءة النص الرقمي وتنظيف المسافات
        if raw.lower() in CANCEL_COMMANDS:  # فحص أوامر الإلغاء للرجوع للقائمة
            return None  # إرجاع None كإشارة رجوع
        if not raw or not raw.isascii() or "_" in raw:  # رفض الفاضي والأرقام غير ASCII والشرطة السفلية
            print("Please enter a valid number using English digits (e.g., 120.5).")  # رسالة إرشادية واضحة
            continue  # إعادة السؤال
        try:  # محاولة تحويل النص لـ float بأمان
            value = float(raw)  # تحويل الإدخال النصي إلى رقم عشري float
        except ValueError:  # اصطياد خطأ إدخال حروف أو رموز بدل رقم
            print("Invalid number! Please enter digits only (e.g., 50 or 120.75).")  # تنبيه المستخدم بالغلط
            continue  # إعادة السؤال
        if not math.isfinite(value):  # رفض قيم nan و inf و -inf والأرقام الخارجة عن مدى float
            print("Number must be finite (nan, inf, and overflow values are not allowed).")  # رسالة رفض القيم غير المنتهية
            continue  # إعادة السؤال
        if allow_zero and value < 0:  # لو الدالة مستخدمة للفلتر نمنع السالب فقط
            print("Amount cannot be negative.")  # تنبيه إن حد الفلتر لا يقل عن صفر
            continue  # إعادة السؤال
        if not allow_zero and value <= 0:  # لو الدالة مستخدمة لمبلغ مصروف نمنع الصفر والسالب
            print("Amount must be greater than zero.")  # تنبيه إن مبلغ المصروف لازم يكون موجب
            continue  # إعادة السؤال
        return value  # إرجاع الرقم العشري السليم


def prompt_category(prompt_title_text: str) -> str | None:  # دالة عرض التصنيفات واختيارها بالرقم أو بالاسم مع خيار الرجوع
    print(f"\n{prompt_title_text}")  # طباعة عنوان اختيار التصنيف
    for idx, cat in enumerate(CATEGORIES, start=1):  # عرض التصنيفات السبعة مرقّمة من 1 لـ 7
        print(f"  {idx}. {cat}")  # طباعة رقم التصنيف واسمه
    while True:  # حلقة لحد ما يختار المستخدم تصنيف صحيح أو يرجع
        raw = input(f"Choose category (1-{len(CATEGORIES)} or name, 'b' to cancel): ").strip()  # قراءة الاختيار
        if raw.lower() in CANCEL_COMMANDS:  # فحص أوامر الإلغاء للرجوع
            return None  # إرجاع None كإشارة إلغاء
        if raw.isascii() and raw.isdigit():  # لو المستخدم دخل رقم اختيار
            index = int(raw)  # تحويل النص لعدد صحيح
            if 1 <= index <= len(CATEGORIES):  # التأكد إن الرقم جوه مدى التصنيفات
                return CATEGORIES[index - 1]  # إرجاع اسم التصنيف المقابل للرقم
            print(f"Please choose a number between 1 and {len(CATEGORIES)}.")  # رسالة خطأ لو الرقم خارج المدى
            continue  # إعادة السؤال
        try:  # لو كتب اسم التصنيف نصاً نتحقق منه بدالة models.validate_category
            return validate_category(raw)  # إرجاع الاسم الرسمي الموحد لو طابق أحد التصنيفات
        except (ValueError, TypeError) as exc:  # اصطياد خطأ لو كتب اسم تصنيف مش موجود
            print(exc)  # عرض رسالة الخطأ من validate_category للمستخدم


def prompt_date() -> str | None:  # دالة قراءة تاريخ المصروف مع اختيار تاريخ اليوم بالضغط على Enter
    today = date.today().isoformat()  # جلب تاريخ اليوم الحالي بصيغة YYYY-MM-DD
    while True:  # حلقة لحد إدخال تاريخ حقيقي أو إلغاء
        raw = input(f"Enter date YYYY-MM-DD [Enter for {today}] (or 'b' to cancel): ").strip()  # قراءة التاريخ
        if raw.lower() in CANCEL_COMMANDS:  # فحص أوامر الإلغاء للرجوع
            return None  # إرجاع None كإشارة إلغاء
        if not raw:  # لو المستخدم ضغط Enter مباشرة بدون كتابة
            return today  # اعتماد تاريخ اليوم تلقائياً
        try:  # التحقق من صحة التاريخ عبر دالة models.validate_date
            return validate_date(raw)  # إرجاع التاريخ المنظف لو صحيح
        except (ValueError, TypeError) as exc:  # اصطياد خطأ الصيغة أو التاريخ المستحيل
            print(exc)  # طباعة سبب الرفض للمستخدم


def prompt_expense_id() -> int | None:  # دالة قراءة رقم ID موجب للحذف مع خيار الرجوع
    while True:  # حلقة لحد إدخال رقم صحيح موجب أو إلغاء
        raw = input("Enter expense ID to delete (or 'b' to cancel): ").strip()  # قراءة الرقم المطلوب حذفه
        if raw.lower() in CANCEL_COMMANDS:  # فحص أوامر الإلغاء للرجوع
            return None  # إرجاع None كإشارة إلغاء
        if not raw or not raw.isascii() or not raw.isdigit():  # التأكد إن الإدخال أرقام إنجليزية فقط بدون سالب أو حروف
            print("Invalid ID! Please enter a positive whole number.")  # رسالة خطأ واضحة
            continue  # إعادة السؤال
        expense_id = int(raw)  # تحويل الرقم لعدد صحيح int
        if expense_id < 1:  # منع الصفر لأن الترقيم يبدأ من 1
            print("ID must be greater than or equal to 1.")  # رسالة رفض الصفر
            continue  # إعادة السؤال
        return expense_id  # إرجاع الرقم الصحيح الجاهز للحذف


def handle_add_expense(tracker: ExpenseTracker) -> None:  # دالة تنفيذ اختيار 1: إضافة مصروف جديد ثم حفظ تلقائي
    print("\n--- Add New Expense ---")  # عنوان الشاشة
    title = prompt_title()  # استقبال العنوان
    if title is None:  # لو المستخدم ألغى الإضافة
        print("Add cancelled.")  # إشعار الإلغاء
        return  # الرجوع للقائمة الرئيسية
    amount = prompt_float("Enter amount", allow_zero=False)  # استقبال مبلغ موجب
    if amount is None:  # لو المستخدم ألغى
        print("Add cancelled.")  # إشعار الإلغاء
        return  # الرجوع للقائمة الرئيسية
    category = prompt_category("Select a category:")  # استقبال التصنيف
    if category is None:  # لو المستخدم ألغى
        print("Add cancelled.")  # إشعار الإلغاء
        return  # الرجوع للقائمة الرئيسية
    expense_date = prompt_date()  # استقبال التاريخ
    if expense_date is None:  # لو المستخدم ألغى
        print("Add cancelled.")  # إشعار الإلغاء
        return  # الرجوع للقائمة الرئيسية
    try:  # طبقة أمان إضافية عند إنشاء وحفظ المصروف
        expense = tracker.add_expense(title, amount, category, expense_date)  # إنشاء الكائن وإضافته للقائمة
    except (ValueError, TypeError, OverflowError) as exc:  # اصطياد أي خطأ غير متوقع من Expense
        print(f"Could not add expense: {exc}")  # عرض رسالة الخطأ بوضوح
        return  # الرجوع للقائمة بدون حفظ
    print(f"Added: {expense.display_details()}")  # عرض السجل المضاف للمستخدم
    persist_expenses(tracker, "Auto-save:")  # الحفظ التلقائي الفوري بعد كل إضافة


def handle_view_all(tracker: ExpenseTracker) -> None:  # دالة تنفيذ اختيار 2: عرض جميع المصاريف
    print("\n--- All Expenses ---")  # عنوان الشاشة
    display_expenses(tracker.get_all_expenses(), "No expenses recorded yet.")  # عرض الكل أو رسالة فارغة


def handle_search_by_category(tracker: ExpenseTracker) -> None:  # دالة تنفيذ اختيار 3: البحث بالتصنيف
    print("\n--- Search by Category ---")  # عنوان الشاشة
    if len(tracker) == 0:  # لو مفيش مصاريف أصلاً نوفر على المستخدم اختيار تصنيف
        print("No expenses recorded yet.")  # رسالة إرشادية واضحة
        return  # الرجوع للقائمة الرئيسية
    category = prompt_category("Select a category to search:")  # اختيار التصنيف المراد البحث فيه
    if category is None:  # لو المستخدم ألغى البحث
        print("Search cancelled.")  # إشعار الإلغاء
        return  # الرجوع للقائمة الرئيسية
    matches = tracker.search_by_category(category)  # تنفيذ البحث بالتصنيف من خلال ExpenseTracker
    print(f"\nResults for '{category}':")  # عنوان نتائج البحث
    display_expenses(matches, f"No expenses found in '{category}'.")  # طباعة النتائج أو رسالة عدم وجود سجلات


def handle_delete_expense(tracker: ExpenseTracker) -> None:  # دالة تنفيذ اختيار 4: حذف مصروف بالـ ID مع حفظ تلقائي
    print("\n--- Delete an Expense ---")  # عنوان الشاشة
    expenses = tracker.get_all_expenses()  # جلب نسخة من المصاريف الحالية
    if not expenses:  # لو مفيش مصاريف أصلاً نرجع للقائمة
        print("No expenses recorded yet.")  # رسالة واضحة
        return  # الرجوع للقائمة الرئيسية
    display_expenses(expenses, "No expenses recorded yet.")  # عرض القائمة عشان المستخدم يشوف الأرقام المتاحة بسهولة
    expense_id = prompt_expense_id()  # قراءة الرقم المراد حذفه
    if expense_id is None:  # لو المستخدم ألغى الحذف
        print("Delete cancelled.")  # إشعار الإلغاء
        return  # الرجوع للقائمة الرئيسية
    try:  # طبقة أمان حول عملية الحذف
        deleted = tracker.delete_expense(expense_id)  # تنفيذ الحذف واستلام True أو False
    except (ValueError, TypeError) as exc:  # اصطياد أي خطأ في رقم الـ ID
        print(f"Could not delete expense: {exc}")  # عرض رسالة الخطأ
        return  # الرجوع للقائمة
    if not deleted:  # لو الرقم مش موجود ضمن المصاريف
        print(f"No expense found with ID {expense_id}.")  # رسالة واضحة بدل ما يقع البرنامج
        return  # الرجوع للقائمة الرئيسية
    print(f"Expense #{expense_id} deleted successfully.")  # تأكيد الحذف للمستخدم
    persist_expenses(tracker, "Auto-save:")  # الحفظ التلقائي الفوري بعد كل حذف


def _show_reports_submenu(expenses: list[Expense]) -> None:  # دالة مساعدة للقائمة الفرعية للتقارير (فلترة وترتيب)
    while True:  # حلقة القائمة الفرعية لحد ما يختار المستخدم الرجوع
        print("\n--- More Report Options ---")  # عنوان القائمة الفرعية
        print("1. Filter expenses above an amount")  # خيار الفلترة فوق مبلغ
        print("2. Sort by amount (lowest to highest)")  # خيار الترتيب التصاعدي
        print("3. Sort by amount (highest to lowest)")  # خيار الترتيب التنازلي
        print("4. Back to main menu")  # خيار الرجوع للقائمة الرئيسية
        choice = input("Choose a report option (1-4): ").strip()  # قراءة اختيار المستخدم
        if choice == "4" or choice.lower() in CANCEL_COMMANDS:  # شرط الخروج من القائمة الفرعية
            return  # الرجوع للقائمة الرئيسية
        if choice == "1":  # خيار الفلترة فوق مبلغ محدد
            threshold = prompt_float("Show expenses greater than (>)", allow_zero=True)  # قراءة حد الفلترة (مع قبول الصفر)
            if threshold is None:  # لو ألغى الفلترة
                continue  # البقاء في القائمة الفرعية
            try:  # حماية استدعاء دالة الفلترة
                filtered = filter_above_amount(expenses, threshold)  # تنفيذ الفلترة من reports.py
            except (ValueError, TypeError, OverflowError) as exc:  # اصطياد أي خطأ رقمي
                print(f"Could not filter expenses: {exc}")  # عرض السبب
                continue  # البقاء في القائمة الفرعية
            print(f"\nExpenses above {threshold:.2f}:")  # عنوان نتائج الفلترة
            display_expenses(filtered, f"No expenses found above {threshold:.2f}.")  # عرض النتائج أو رسالة فارغة
        elif choice == "2":  # خيار الترتيب من الأصغر للأكبر
            sorted_list = sort_by_amount(expenses, descending=False)  # ترتيب تصاعدي بدون تعديل القائمة الأصلية
            print("\nSorted by Amount (Lowest to Highest):")  # عنوان الترتيب التصاعدي
            display_expenses(sorted_list, "No expenses recorded yet.")  # عرض القائمة المرتبة
        elif choice == "3":  # خيار الترتيب من الأكبر للأصغر
            sorted_list = sort_by_amount(expenses, descending=True)  # ترتيب تنازلي بدون تعديل القائمة الأصلية
            print("\nSorted by Amount (Highest to Lowest):")  # عنوان الترتيب التنازلي
            display_expenses(sorted_list, "No expenses recorded yet.")  # عرض القائمة المرتبة
        else:  # لو المستخدم أدخل اختيار غير 1–4
            print("Invalid option. Please choose 1 to 4.")  # رسالة خطأ واضحة


def handle_view_summary(tracker: ExpenseTracker) -> None:  # دالة تنفيذ اختيار 5: عرض الملخص + ملخص التصنيفات + القائمة الفرعية
    print("\n--- Expense Summary ---")  # عنوان الشاشة
    expenses = tracker.get_all_expenses()  # جلب نسخة من كل المصاريف الحالية
    try:  # حماية حساب الملخصات من أي فيض رقمي غير متوقع
        summary = calculate_summary(expenses)  # حساب الإحصائيات الأساسية من reports.py
        if summary is None:  # لو مفيش مصاريف مسجّلة
            print("No expenses recorded yet. Add an expense first.")  # رسالة واضحة
            return  # الرجوع للقائمة الرئيسية
        category_totals = calculate_category_summary(expenses)  # حساب إجمالي كل تصنيف
    except (ValueError, TypeError, OverflowError) as exc:  # اصطياد أي خطأ في الحسابات
        print(f"Could not calculate summary: {exc}")  # عرض رسالة الخطأ
        return  # الرجوع للقائمة الرئيسية
    highest = summary["highest_expense"]  # استخراج كائن أعلى مصروف للعرض التفصيلي
    lowest = summary["lowest_expense"]  # استخراج كائن أقل مصروف للعرض التفصيلي
    print(f"Total Records   : {summary['count']}")  # طباعة عدد المصاريف
    print(f"Total Spending  : {summary['total']:.2f}")  # طباعة الإجمالي (SUM)
    print(f"Average Expense : {summary['average']:.2f}")  # طباعة المتوسط (AVG)
    print(f"Highest Expense : {highest.display_details()}")  # طباعة تفاصيل أعلى مصروف (MAX)
    print(f"Lowest Expense  : {lowest.display_details()}")  # طباعة تفاصيل أقل مصروف (MIN)
    print("\nCategory Summary:")  # عنوان ملخص التصنيفات
    for cat, total in category_totals.items():  # المرور على قاموس ملخص التصنيفات
        print(f"  {cat:<13} : {total:.2f}")  # طباعة كل تصنيف بمحاذاة ثابتة وإجماليه
    _show_reports_submenu(expenses)  # فتح القائمة الفرعية للفلترة والترتيب بعد عرض الملخص فوراً


def print_main_menu() -> None:  # دالة طباعة القائمة الرئيسية المطابقة لتكليف AMIT
    print("\n========== EXPENSE TRACKER ==========")  # عنوان القائمة الرئيسية
    print("1. Add a new expense")  # الاختيار الأول: إضافة مصروف
    print("2. View all expenses")  # الاختيار التاني: عرض الكل
    print("3. Search by category")  # الاختيار التالت: البحث بالتصنيف
    print("4. Delete an expense")  # الاختيار الرابع: حذف مصروف
    print("5. View expense summary")  # الاختيار الخامس: الملخص والتقارير الإضافية
    print("6. Save and exit")  # الاختيار السادس: حفظ والخروج


def main() -> None:  # نقطة التشغيل الرئيسية للبرنامج
    loaded_expenses, warnings = load_expenses(DEFAULT_FILE_PATH)  # تحميل المصاريف المحفوظة عند بدء البرنامج
    for warning in warnings:  # عرض أي رسائل تحميل أو تحذيرات سطور تالفة للمستخدم
        print(f"[Notice] {warning}")  # طباعة رسالة التنبيه بشكل واضح
    tracker = ExpenseTracker(loaded_expenses)  # إنشاء كائن المدير وتعبئته بالسجلات السليمة
    print(f"Loaded {len(tracker)} expense(s).")  # تأكيد عدد السجلات المحمّلة
    menu_actions: dict[str, MenuHandler] = {  # قاموس توجيه (Dispatch Dictionary) يربط رقم الاختيار بالدالة لمنع تكرار if/elif
        "1": handle_add_expense,  # ربط 1 بدالة الإضافة
        "2": handle_view_all,  # ربط 2 بدالة العرض
        "3": handle_search_by_category,  # ربط 3 بدالة البحث
        "4": handle_delete_expense,  # ربط 4 بدالة الحذف
        "5": handle_view_summary,  # ربط 5 بدالة الملخص والتقارير
    }  # إغلاق قاموس التوجيه
    try:  # تغليف حلقة التشغيل الرئيسية للتعامل مع Ctrl+C و Ctrl+D بهدوء
        while True:  # الحلقة الأساسية للبرنامج لحد اختيار الخروج
            print_main_menu()  # عرض القائمة الرئيسية
            choice = input("Choose an option (1-6): ").strip()  # قراءة اختيار المستخدم وتنظيف المسافات
            if choice == "6":  # حالة حفظ والخروج الطبيعي
                saved = persist_expenses(tracker, "Final save:")  # حفظ كل السجلات قبل إغلاق البرنامج
                if not saved:  # لو فشل الحفظ الأخير نسأل المستخدم قبل ما يقفل وتضيع تعديلاته
                    confirm = input("Exit anyway without saving? (y/n): ").strip().lower()  # طلب تأكيد الخروج
                    if confirm != "y":  # لو المستخدم رفض الخروج
                        continue  # الرجوع للقائمة الرئيسية
                print("Goodbye!")  # رسالة وداع لطيفة
                break  # الخروج من الحلقة الرئيسية
            handler = menu_actions.get(choice)  # البحث عن الدالة المناسبة للاختيار في قاموس التوجيه
            if handler is None:  # لو الاختيار مش من 1 لـ 6
                print("Invalid choice! Please enter a number from 1 to 6.")  # رسالة خطأ واضحة
                continue  # إعادة عرض القائمة الرئيسية
            handler(tracker)  # استدعاء الدالة المناسبة وتمرير كائن التراكر لها
    except (KeyboardInterrupt, EOFError):  # التقاط الإنهاء المفاجئ بـ Ctrl+C أو Ctrl+D بدون Traceback
        print("\nSession interrupted.")  # إشعار المستخدم إن الجلسة اتقطعت
        persist_expenses(tracker, "Emergency save:")  # محاولة أخيرة لحفظ البيانات قبل القفل
    finally:  # بلوك يُنفّذ دائماً سواء بخروج طبيعي أو مقطوع
        print("Expense Tracker closed.")  # رسالة إغلاق واضحة تؤكد انتهاء الجلسة


if __name__ == "__main__":  # تشغيل main() فقط لو الملف اتشغّل مباشرةً مش لو اتعمله import
    main()  # استدعاء الدالة الرئيسية لبدء التطبيق