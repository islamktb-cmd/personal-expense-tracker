#TODO: المرحلة الرابعة من المشروع (reports.py) — باقي ملف التشغيل النهائي (main.py) في الخطوة الجاية
from __future__ import annotations  # تفعيل استخدام أنواع البيانات الحديثة (Type Hints) في تعريف الدوال
import math  # استيراد مكتبة math لاستخدام fsum لدقة الجمع و isfinite لفحص الأعداد المنتهية
from models import CATEGORIES, Expense, validate_category  # استيراد التصنيفات وكلاس المصروف ودالة التحقق من التصنيف


def _validate_expenses(expenses: list[Expense]) -> None:  # دالة مساعدة مشتركة للتحقق من قائمة المصاريف ومنع تكرار الفحص (DRY)
    if not isinstance(expenses, list):  # التأكد إن البيانات الممررة جاية كقائمة list فعلاً
        raise TypeError("Expenses must be provided as a list.")  # رفع خطأ نوع لو القيمة مش قائمة
    for item in expenses:  # المرور على كل عنصر جوه القائمة للتأكد من سلامته
        if not isinstance(item, Expense):  # التأكد إن كل عنصر كائن من كلاس Expense
            raise TypeError("All items in expenses must be Expense objects.")  # رفع خطأ نوع لو فيه عنصر غريب


def _ensure_finite_total(value: float, label: str) -> float:  # دالة مساعدة تمنع فيض الأرقام العشرية في الإجماليات أو المتوسطات
    if not math.isfinite(value):  # فحص هل الناتج الحسابي لا نهائي أو غير رقمي
        raise OverflowError(f"{label} exceeds the maximum finite float range.")  # رفع خطأ فيض واضح لو الرقم خرج عن حدود float
    return value  # إرجاع الرقم السليم بعد التأكد من إنه منتهي


def calculate_summary(expenses: list[Expense]) -> dict[str, int | float | Expense] | None:  # دالة حساب الملخص الإحصائي الأساسي (الإجمالي، المتوسط، الأعلى، الأقل)
    _validate_expenses(expenses)  # التحقق من إن المدخل قائمة كائنات Expense سليمة
    if not expenses:  # لو القائمة فاضية مفيش إحصائيات ينفع تتحسب
        return None  # إرجاع None عشان main.py يعرض رسالة إن مفيش مصاريف مسجّلة
    amounts: tuple[float, ...] = tuple(item.amount for item in expenses)  # استخدام tuple() مع generator expression لسحب كل المبالغ مرة واحدة في بنية ثابتة
    try:  # حماية عملية الجمع ضد فيض float لو المبالغ ضخمة جداً
        total = _ensure_finite_total(math.fsum(amounts), "Total spending")  # جمع المبالغ بـ math.fsum لتقليل أخطاء تقريب الأرقام العشرية
    except OverflowError as exc:  # اصطياد خطأ الفيض اللي math.fsum نفسه ممكن يرفعه
        raise OverflowError("Total spending exceeds the maximum finite float range.") from exc  # توحيد رسالة خطأ الفيض
    average = _ensure_finite_total(total / len(amounts), "Average expense")  # حساب المتوسط بقسمة الإجمالي على عدد السجلات
    highest_expense = max(expenses, key=lambda item: item.amount)  # تحديد كائن أعلى مصروف باستخدام lambda للمقارنة حسب المبلغ
    lowest_expense = min(expenses, key=lambda item: item.amount)  # تحديد كائن أقل مصروف باستخدام lambda للمقارنة حسب المبلغ
    return {  # إرجاع قاموس منظم بكل نتائج الملخص الإحصائي
        "count": len(amounts),  # عدد المصاريف المحسوبة
        "total": total,  # إجمالي الصرف (SUM)
        "average": average,  # متوسط المصروف الواحد (AVG)
        "max_amount": highest_expense.amount,  # قيمة أعلى مصروف (MAX)
        "min_amount": lowest_expense.amount,  # قيمة أقل مصروف (MIN)
        "highest_expense": highest_expense,  # كائن أعلى مصروف لعرض اسمه وتاريخه مش رقمه بس
        "lowest_expense": lowest_expense,  # كائن أقل مصروف لعرض اسمه وتاريخه مش رقمه بس
    }  # إغلاق القاموس المرجع


def calculate_category_summary(expenses: list[Expense], include_empty: bool = False) -> dict[str, float]:  # دالة حساب إجمالي الصرف لكل تصنيف على حدة
    _validate_expenses(expenses)  # التحقق من سلامة قائمة المصاريف الممررة
    if not isinstance(include_empty, bool):  # التأكد إن خيار إظهار التصنيفات الفاضية قيمة منطقية bool
        raise TypeError("include_empty must be a boolean.")  # رفع خطأ نوع لو اتمرر غير True أو False
    grouped: dict[str, list[float]] = {cat: [] for cat in CATEGORIES}  # تهيئة قاموس قوائم مبالغ لكل تصنيف بـ dict comprehension
    for item in expenses:  # المرور على المصاريف مرة واحدة لتوزيع كل مبلغ جوه تصنيفه
        valid_cat = validate_category(item.category)  # التحقق من التصنيف تحسباً لأي تعديل يدوي بعد إنشاء الكائن
        grouped[valid_cat].append(item.amount)  # إضافة مبلغ المصروف لقائمة تصنيفه المناسبة
    totals: dict[str, float] = {}  # قاموس مبدئي لتخزين الإجمالي المتحقق منه لكل تصنيف
    for cat, values in grouped.items():  # المرور على كل تصنيف وقائمة مبالغه
        if not include_empty and not values:  # تخطي التصنيفات اللي مفيهاش سجلات لو المستخدم مش عايز يظهرها
            continue  # الانتقال للتصنيف التالي
        try:  # حماية جمع مبالغ التصنيف ضد فيض float
            cat_total = _ensure_finite_total(math.fsum(values), f"Total for '{cat}'")  # جمع مبالغ التصنيف بدقة باستخدام math.fsum
        except OverflowError as exc:  # اصطياد خطأ الفيض من math.fsum لو حصل
            raise OverflowError(f"Total for '{cat}' exceeds the maximum finite float range.") from exc  # رفع رسالة خطأ واضحة باسم التصنيف
        totals[cat] = cat_total  # حفظ إجمالي التصنيف بعد التحقق من إنه رقم منتهي
    return {cat: amount for cat, amount in totals.items()}  # إرجاع نسخة قاموس نظيفة بنفس ترتيب التصنيفات باستخدام dict comprehension


def filter_above_amount(expenses: list[Expense], min_amount: int | float) -> list[Expense]:  # دالة فلترة وإرجاع المصاريف اللي مبلغها أكبر من حد معين
    _validate_expenses(expenses)  # التحقق من سلامة قائمة المصاريف
    if isinstance(min_amount, bool) or not isinstance(min_amount, (int, float)):  # منع bool والنصوص و None كحد فلترة
        raise TypeError("Filter threshold must be a real number (int or float).")  # رفع خطأ نوع لو الحد مش رقم حقيقي
    try:  # حماية تحويل الرقم الضخم جداً إلى float
        threshold = float(min_amount)  # تحويل الحد لـ float عشان نقارنه بمبالغ المصاريف
    except OverflowError as exc:  # اصطياد خطأ الفيض عند تحويل عدد صحيح ضخم
        raise OverflowError("Filter threshold is too large to represent as float.") from exc  # رفع خطأ أوضح للمستخدم
    if not math.isfinite(threshold):  # رفض قيم nan و inf و -inf لأن مقارنتها بتدي نتائج مضللة
        raise ValueError("Filter threshold must be a finite number.")  # رفع خطأ قيمة لو الحد غير منتهي
    if threshold < 0:  # منع الفلترة بحد سالب لأن كل المصاريف المسجّلة موجبة أصلاً
        raise ValueError("Filter threshold cannot be negative.")  # رفع خطأ قيمة لو الحد أقل من صفر
    return [item for item in expenses if item.amount > threshold]  # استخدام list comprehension لإرجاع المصاريف اللي مبلغها أكبر من الحد


def sort_by_amount(expenses: list[Expense], descending: bool = False) -> list[Expense]:  # دالة ترتيب المصاريف حسب المبلغ تصاعدياً أو تنازلياً بدون تعديل القائمة الأصلية
    _validate_expenses(expenses)  # التحقق من سلامة قائمة المصاريف الممررة
    if not isinstance(descending, bool):  # التأكد إن خيار الترتيب العكسي قيمة منطقية bool فقط
        raise TypeError("descending must be a boolean.")  # رفع خطأ نوع لو اتمرر غير True أو False
    return sorted(expenses, key=lambda item: item.amount, reverse=descending)  # الترتيب بدالة sorted مع lambda حسب المبلغ وإرجاع قائمة جديدة