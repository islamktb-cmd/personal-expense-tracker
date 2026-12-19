#TODO: المرحلة الأولى من المشروع (models.py) — باقي الملفات (tracker.py, storage.py, reports.py, main.py) في الخطوات الجاية
from __future__ import annotations  # تفعيل استخدام أنواع البيانات الحديثة (Type Hints) في تعريف الدوال
from abc import ABC, abstractmethod  # استيراد ABC لبناء كلاس مجرد و abstractmethod لإجبار الأبناء على تطبيق الدالة
from datetime import date  # استيراد نوع date للتحقق من إن التاريخ حقيقي وموجود في التقويم
import math  # استيراد مكتبة math لاستخدام isfinite ورفض القيم غير المنتهية مثل nan و inf

CATEGORIES: tuple[str, ...] = (  # تعريف التصنيفات الثابتة كـ tuple عشان محدش يعدّلها أثناء تشغيل البرنامج
    "Food",  # تصنيف الأكل والمشروبات
    "Transport",  # تصنيف المواصلات
    "Bills",  # تصنيف الفواتير
    "Shopping",  # تصنيف المشتريات
    "Health",  # تصنيف الصحة والأدوية
    "Entertainment",  # تصنيف الترفيه
    "Other",  # تصنيف لأي مصروفات أخرى
)  # إغلاق الـ tuple الخاصة بالتصنيفات الثابتة

_CATEGORY_LOOKUP: dict[str, str] = {item.lower(): item for item in CATEGORIES}  # قاموس مساعد لتوحيد حالة حروف التصنيف عند البحث بالـ lowercase


def validate_category(category: str) -> str:  # دالة مساعدة للتحقق من صحة التصنيف وإرجاعه بالصيغة الرسمية
    if not isinstance(category, str):  # التأكد إن التصنيف نص (str) مش رقم أو None
        raise TypeError("Category must be a string.")  # إيقاف العملية برسالة واضحة لو النوع مش نص
    cleaned = category.strip().lower()  # حذف المسافات الزائدة وتحويل الحروف لصغيرة للمقارنة
    if cleaned not in _CATEGORY_LOOKUP:  # فحص هل التصنيف موجود ضمن التصنيفات السبعة المسموح بيها
        allowed = ", ".join(CATEGORIES)  # تجميع أسماء التصنيفات المسموح بيها في نص واحد للرسالة
        raise ValueError(f"Invalid category '{category}'. Allowed: {allowed}.")  # رفع خطأ لو التصنيف مش مسموح
    return _CATEGORY_LOOKUP[cleaned]  # إرجاع اسم التصنيف بالشكل الموحد (مثلاً food ترجع Food)


def validate_date(date_str: str) -> str:  # دالة مساعدة للتحقق من إن التاريخ بصيغة YYYY-MM-DD وتاريخ فعلي
    if not isinstance(date_str, str):  # التأكد إن التاريخ جاي كنص مش نوع تاني
        raise TypeError("Date must be a string in YYYY-MM-DD format.")  # رفع خطأ نوع لو مش نص
    cleaned = date_str.strip()  # إزالة أي مسافات قبل أو بعد التاريخ
    is_valid_format = (  # فحص الشكل النصي يدوياً عشان نمنع صيغ زي 20261214 أو الأرقام العربية
        len(cleaned) == 10  # التأكد إن طول النص 10 حروف بالظبط (YYYY-MM-DD)
        and cleaned[4] == "-"  # التأكد إن الحرف الخامس شرطة فاصلة
        and cleaned[7] == "-"  # التأكد إن الحرف الثامن شرطة فاصلة
        and (cleaned[:4] + cleaned[5:7] + cleaned[8:]).isascii()  # التأكد إن كل الأرقام إنجليزية (ASCII)
        and (cleaned[:4] + cleaned[5:7] + cleaned[8:]).isdigit()  # التأكد إن أجزاء السنة والشهر واليوم أرقام بس
    )  # إغلاق شرط فحص الشكل النصي للتاريخ
    if not is_valid_format:  # لو الشكل النصي طلع مخالف لصيغة YYYY-MM-DD
        raise ValueError("Date must follow YYYY-MM-DD format.")  # رفع خطأ يوضح الصيغة المطلوبة
    date.fromisoformat(cleaned)  # التحقق إن التاريخ موجود فعلاً في التقويم (يرفض مثلاً 2026-02-30)
    return cleaned  # إرجاع التاريخ المنظف بعد ما نجح في كل الفحوصات


class ExpenseRecord(ABC):  # تعريف الكلاس الأب المجرد (Abstract Base Class) لأي سجل مصروف
    def __init__(  # دالة تهيئة الكلاس الأب للحقول المشتركة بين سجلات المصاريف
        self,  # مؤشر الكائن الحالي
        expense_id: int,  # رقم تعريفي فريد للمصروف (عدد صحيح موجب)
        title: str,  # عنوان أو وصف مختصر للمصروف
        category: str,  # تصنيف المصروف من القائمة الثابتة
        expense_date: str,  # تاريخ المصروف بصيغة YYYY-MM-DD
    ) -> None:  # توضيح إن __init__ مش بترجع قيمة
        if isinstance(expense_id, bool) or not isinstance(expense_id, int):  # منع تمرير bool لأن Python بتعتبره int أو أي نوع تاني
            raise TypeError("Expense ID must be an integer.")  # رفع خطأ نوع لو الـ ID مش عدد صحيح حقيقي
        if expense_id < 1:  # التأكد إن رقم المصروف موجب ويبدأ من 1
            raise ValueError("Expense ID must be greater than or equal to 1.")  # رفع خطأ قيمة لو الـ ID صفر أو سالب
        if not isinstance(title, str):  # التأكد إن العنوان نص مش رقم أو None
            raise TypeError("Title must be a string.")  # رفع خطأ نوع لو العنوان مش نص
        cleaned_title = title.strip()  # تنظيف المسافات من أول وآخر العنوان
        if not cleaned_title:  # منع تسجيل عنوان فاضي أو مسافات فقط
            raise ValueError("Title cannot be empty.")  # رفع خطأ قيمة لو العنوان فاضي
        if "|" in cleaned_title or "\n" in cleaned_title or "\r" in cleaned_title:  # منع علامة | أو السطر الجديد عشان ملف expenses.txt ميبوظش
            raise ValueError("Title cannot contain '|' or newline characters.")  # رفع خطأ يوضح الرموز الممنوعة
        self.expense_id = expense_id  # حفظ الرقم التعريفي بعد التحقق
        self.title = cleaned_title  # حفظ العنوان المنظف بعد التحقق
        self.category = validate_category(category)  # التحقق من التصنيف وحفظه بالصيغة الرسمية
        self.date = validate_date(expense_date)  # التحقق من التاريخ وحفظه

    @abstractmethod  # وسم يجبر أي كلاس ابن على تنفيذ الدالة التالية قبل إنشاء كائن منه
    def display_details(self) -> str:  # دالة مجردة لإرجاع تفاصيل المصروف كنص منسّق للعرض
        pass  # بدون تنفيذ هنا لأن كل كلاس ابن مسؤول عن صياغة عرضه


class Expense(ExpenseRecord):  # تعريف كلاس المصروف الذي يرث من الكلاس المجرد ExpenseRecord
    def __init__(  # دالة تهيئة كائن المصروف
        self,  # مؤشر الكائن الحالي
        expense_id: int,  # الرقم التعريفي للمصروف
        title: str,  # عنوان المصروف
        amount: int | float,  # مبلغ المصروف (عدد صحيح أو عشري)
        category: str,  # تصنيف المصروف
        expense_date: str,  # تاريخ المصروف
    ) -> None:  # توضيح إن __init__ مش بترجع قيمة
        super().__init__(expense_id, title, category, expense_date)  # استدعاء مُنشئ الكلاس الأب لتهيئة والتحقق من الحقول المشتركة
        self._amount: float = 0.0  # تهيئة المتغير الداخلي بشرطة واحدة كاتفاقية PEP 8
        self.amount = amount  # الإسناد للخاصية العامة عشان يمر فوراً على تحقق الـ setter

    @property  # تعريف getter للوصول الآمن إلى قيمة المبلغ من برّه الكلاس
    def amount(self) -> float:  # دالة قراءة المبلغ وإرجاعه كـ float
        return self._amount  # إرجاع القيمة المخزنة داخل المتغير الداخلي

    @amount.setter  # تعريف setter للتحقق من أي قيمة جديدة قبل حفظها في _amount
    def amount(self, value: int | float) -> None:  # دالة تعديل المبلغ مع فحص صارم للنوع والقيمة
        if isinstance(value, bool) or not isinstance(value, (int, float)):  # منع bool والنصوص و None عشان الحسابات متضربش
            raise TypeError("Amount must be a real number (int or float).")  # رفع خطأ نوع لو القيمة مش رقم حقيقي
        try:  # محاولة تحويل القيمة لـ float بأمان ضد الأعداد الضخمة جداً
            numeric_value = float(value)  # تحويل المبلغ لـ float زي ما التكليف طالب
        except OverflowError as exc:  # اصطياد خطأ فيض التحويل لو دخل رقم ضخم جداً زي 10**400
            raise OverflowError("Amount is too large to represent as float.") from exc  # رفع رسالة خطأ أوضح للمستخدم
        if not math.isfinite(numeric_value):  # رفض قيم nan و inf و -inf اللي float بتقبلها بصمت
            raise ValueError("Amount must be a finite number.")  # رفع خطأ قيمة لو الرقم غير منتهي
        if numeric_value <= 0:  # منع المبالغ الصفرية أو السالبة
            raise ValueError("Amount must be greater than zero.")  # رفع خطأ قيمة لو المبلغ مش موجب
        self._amount = numeric_value  # حفظ المبلغ السليم أخيراً داخل المتغير الداخلي

    def to_dict(self) -> dict[str, int | str | float]:  # دالة مساعدة ترجع بيانات المصروف كقاموس مستقل
        return {  # بناء وإرجاع قاموس جديد بيحتوي على كل حقول المصروف
            "id": self.expense_id,  # حفظ الرقم التعريفي تحت مفتاح id
            "title": self.title,  # حفظ العنوان تحت مفتاح title
            "amount": self.amount,  # حفظ المبلغ تحت مفتاح amount
            "category": self.category,  # حفظ التصنيف تحت مفتاح category
            "date": self.date,  # حفظ التاريخ تحت مفتاح date
        }  # إغلاق القاموس المرجع

    def display_details(self) -> str:  # تنفيذ الدالة المجردة الموروثة من ExpenseRecord
        return (  # إرجاع سطر منسّق يحتوي كل تفاصيل المصروف جاهز للطباعة
            f"[{self.expense_id}] {self.date} | {self.category:<13} | "  # تنسيق الرقم والتاريخ والتصنيف بعرض ثابت 13 حرف
            f"{self.title} - {self.amount:.2f}"  # عرض العنوان والمبلغ مقربين لمنزلتين عشريتين
        )  # إغلاق جملة الإرجاع

    def __str__(self) -> str:  # دالة سحرية تتحكم في ناتج print(expense) مباشرةً
        return self.display_details()  # إعادة استخدام نفس تنسيق display_details لمنع تكرار الكود