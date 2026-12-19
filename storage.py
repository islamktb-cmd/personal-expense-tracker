#TODO: المرحلة التالتة من المشروع (storage.py) — باقي الملفات (reports.py, main.py) في الخطوات الجاية
from __future__ import annotations  # تفعيل استخدام أنواع البيانات الحديثة (Type Hints) في تعريف الدوال
import os  # استيراد os لاستخدام fsync لثبات الكتابة على القرص و replace للاستبدال الذري
from pathlib import Path  # استيراد Path لإدارة مسارات الملفات بطريقة واضحة ومتوافقة مع كل الأنظمة
import shutil  # استيراد shutil لنسخ ملف expenses.txt احتياطياً عند اكتشاف سطور تالفة
import tempfile  # استيراد tempfile لإنشاء ملف مؤقت آمن داخل نفس مجلد البيانات
from models import Expense  # استيراد كلاس Expense لإعادة بناء كائنات المصاريف من سطور الملف

DEFAULT_FILE_PATH: Path = Path(__file__).resolve().parent / "expenses.txt"  # تثبيت مسار الملف جنب ملفات المشروع عشان التشغيل من أي مكان في التيرمينال
FIELD_SEPARATOR: str = "|"  # الفاصل المعتمد بين حقول السجل الواحد داخل الملف النصي


def format_expense_line(expense: Expense) -> str:  # دالة تحويل كائن Expense لسطر نصي جاهز للتخزين
    if not isinstance(expense, Expense):  # التأكد إن العنصر الممرر فعلاً كائن من كلاس Expense
        raise TypeError("Expected an Expense object to format.")  # رفع خطأ نوع لو القيمة مش مصروف صالح
    return FIELD_SEPARATOR.join(  # دمج حقول المصروف بعلامة | بالترتيب المعتمد في التكليف
        (  # صف بالترتيب الرسمي: id|title|amount|category|date
            str(expense.expense_id),  # تحويل رقم المصروف لنص
            expense.title,  # عنوان المصروف المنظف
            str(expense.amount),  # حفظ القيمة الدقيقة للمبلغ كـ float نصي بدون تقريب يضيع القروش
            expense.category,  # تصنيف المصروف الرسمي
            expense.date,  # تاريخ المصروف بصيغة YYYY-MM-DD
        )  # إغلاق الصف الممرر للدالة join
    )  # إرجاع السطر النهائي جاهز للكتابة في الملف


def parse_expense_line(line: str, seen_ids: set[int]) -> Expense:  # دالة تحليل سطر نصي من الملف وبناء كائن Expense بعد فحصه
    parts = line.rstrip("\r\n").split(FIELD_SEPARATOR)  # إزالة نهاية السطر وتقطيع الحقول باستخدام الفاصل |
    if len(parts) != 5:  # التأكد إن السطر فيه 5 حقول بالظبط مش أقل ولا أكتر
        raise ValueError(f"Expected 5 fields separated by '{FIELD_SEPARATOR}', got {len(parts)}.")  # رفع خطأ لو شكل السطر مكسور
    raw_id, raw_title, raw_amount, raw_category, raw_date = parts  # فك الخمس حقول لمتغيرات واضحة الأسماء
    clean_id = raw_id.strip()  # إزالة المسافات الزائدة حول رقم المصروف
    if not clean_id or not clean_id.isascii() or not clean_id.isdigit():  # التأكد إن الـ ID أرقام إنجليزية موجبة فقط
        raise ValueError(f"Invalid expense ID '{raw_id}'.")  # رفع خطأ لو الـ ID نص أو سالب أو أرقام غير ASCII
    expense_id = int(clean_id)  # تحويل الـ ID لعدد صحيح int
    if expense_id in seen_ids:  # فحص إن الرقم مش متكرر في سطر سابق بنفس الملف
        raise ValueError(f"Duplicate expense ID '{expense_id}'.")  # رفض السطر المكرر لحماية فرادة الـ ID
    clean_amount = raw_amount.strip()  # تنظيف المسافات حول قيمة المبلغ
    if not clean_amount or not clean_amount.isascii() or "_" in clean_amount:  # رفض الفاضي وغير الإنجليزي والشرطة السفلية اللي float بتقبلها
        raise ValueError(f"Invalid amount '{raw_amount}'.")  # رفع خطأ لو صيغة المبلغ غير مقبولة
    try:  # محاولة تحويل المبلغ لـ float بأمان
        amount = float(clean_amount)  # تحويل النص الرقمي إلى float
    except ValueError as exc:  # اصطياد خطأ التحويل لو النص مش رقم (مثلاً abc)
        raise ValueError(f"Invalid numeric amount '{raw_amount}'.") from exc  # رفع خطأ واضح يوضح إن المبلغ مش رقمي
    expense = Expense(  # إعادة بناء كائن Expense (وبيطبق تلقائياً كل تحققات models.py)
        expense_id=expense_id,  # تمرير الرقم التعريفي المتحقق منه
        title=raw_title,  # تمرير العنوان كما هو عشان Expense ينظفه ويتحقق منه
        amount=amount,  # تمرير المبلغ عشان يعدي على setter الخاص بـ @property
        category=raw_category,  # تمرير التصنيف عشان يتفحص ويتوحد
        expense_date=raw_date,  # تمرير التاريخ عشان يتفحص كـ YYYY-MM-DD حقيقي
    )  # إغلاق إنشاء كائن Expense
    seen_ids.add(expense.expense_id)  # تسجيل الرقم في المجموعة فقط بعد ما الكائن اتبنى بنجاح
    return expense  # إرجاع كائن المصروف السليم


def _create_corrupt_backup(target: Path) -> Path:  # دالة مساعدة لأخذ نسخة احتياطية من الملف عند وجود سطور تالفة
    backup_path = target.with_name(f"{target.name}.bak")  # تكوين اسم النسخة الاحتياطية مثل expenses.txt.bak
    shutil.copy2(target, backup_path)  # نسخ المحتوى الخام والبيانات الوصفية لحماية السجلات قبل أي حفظ جديد
    return backup_path  # إرجاع مسار النسخة الاحتياطية لإظهاره في رسالة التحذير


def load_expenses(file_path: Path | str = DEFAULT_FILE_PATH) -> tuple[list[Expense], list[str]]:  # دالة تحميل المصاريف وإرجاع (القائمة السليمة، قائمة التحذيرات)
    target = Path(file_path)  # تحويل المسار لكائن Path لدعم تمرير str أو Path
    expenses: list[Expense] = []  # القائمة اللي هتتجمع فيها الكائنات السليمة
    warnings: list[str] = []  # القائمة اللي هتتجمع فيها أي رسائل تنبيه أو أخطاء سطور
    seen_ids: set[int] = set()  # مجموعة لمنع تحميل سجلين بنفس رقم الـ ID
    has_corrupt_lines = False  # علم يحدد هل قابلتنا سطور تالفة فعلاً أثناء القراءة
    try:  # محاولة فتح وقراءة ملف المصاريف
        with open(target, mode="r", encoding="utf-8-sig") as file:  # فتح الملف بـ utf-8-sig لقراءة العربي وتجاهل BOM لو اتحفظ من Notepad
            for line_number, raw_line in enumerate(file, start=1):  # قراءة الملف سطراً بسطر مع حفظ رقم السطر للتحذيرات
                if not raw_line.strip():  # تجاهل السطور الفاضية أو المسافات فقط بدون اعتبارها تالفة
                    continue  # الانتقال مباشرة للسطر التالي
                try:  # محاولة تحليل السطر وبناء كائن Expense
                    expense = parse_expense_line(raw_line, seen_ids)  # استدعاء دالة التحليل للسطر الحالي
                except (ValueError, TypeError, OverflowError) as exc:  # اصطياد أي خلل في بيانات السطر بدون إسقاط البرنامج
                    has_corrupt_lines = True  # تفعيل علم وجود سطور تالفة عشان ناخد نسخة احتياطية
                    warnings.append(f"Skipped line {line_number}: {exc}")  # تسجيل رقم السطر وسبب التخطي
                    continue  # متابعة تحميل باقي السطور السليمة
                expenses.append(expense)  # إضافة السجل السليم لقائمة المصاريف
    except FileNotFoundError:  # حالة أول تشغيل للبرنامج لما يكون الملف لسه مش موجود
        warnings.append(f"Data file '{target.name}' not found. Starting with an empty list.")  # رسالة إرشادية واضحة بدل الكراش
        return expenses, warnings  # إرجاع قائمة فاضية ومعاها الرسالة
    except (OSError, UnicodeDecodeError) as exc:  # اصطياد مشاكل صلاحيات القراءة أو الملفات بترميز تالف غير UTF-8
        warnings.append(f"Could not read '{target.name}': {exc}")  # تسجيل سبب فشل القراءة
        return expenses, warnings  # إرجاع القائمة الفاضية مع التحذير
    if has_corrupt_lines:  # لو تم تخطي سطر تالف واحد أو أكتر خلال التحميل
        try:  # محاولة حفظ نسخة احتياطية من الملف الخام قبل ما الحفظ التلقائي يعدّله
            backup_path = _create_corrupt_backup(target)  # إنشاء نسخة احتياطية باسم expenses.txt.bak
            warnings.append(f"Backup of original file saved to '{backup_path.name}'.")  # إبلاغ المستخدم باسم النسخة الاحتياطية
        except OSError as exc:  # لو فشل إنشاء النسخة الاحتياطية بسبب الصلاحيات أو المساحة
            warnings.append(f"Warning: could not create backup file: {exc}")  # إضافة تحذير بعدم نجاح النسخ الاحتياطي
    return expenses, warnings  # إرجاع الكائنات السليمة وكل التحذيرات ليعرضها main.py


def save_expenses(expenses: list[Expense], file_path: Path | str = DEFAULT_FILE_PATH) -> None:  # دالة حفظ كل المصاريف ذرّياً باستخدام ملف مؤقت واستبدال آمن
    if not isinstance(expenses, list):  # التأكد إن البيانات المطلوب حفظها جاية كقائمة list
        raise TypeError("Expenses to save must be provided as a list.")  # رفع خطأ نوع لو مش قائمة
    seen_ids: set[int] = set()  # مجموعة للتأكد من عدم وجود أرقام ID مكررة قبل الكتابة فوق الملف
    for item in expenses:  # فحص كل عنصر قبل لمس القرص أصلاً عشان الملف الأصلي ميبوظش
        if not isinstance(item, Expense):  # التأكد إن كل عنصر فعلاً كائن Expense
            raise TypeError("All items to save must be Expense objects.")  # رفع خطأ نوع لو فيه عنصر غريب
        if item.expense_id in seen_ids:  # التأكد إن مفيش سجلين بنفس الرقم
            raise ValueError(f"Duplicate expense ID found before saving: {item.expense_id}.")  # إيقاف الحفظ برسالة واضحة
        seen_ids.add(item.expense_id)  # تسجيل الرقم في مجموعة الفحص
    target = Path(file_path)  # تحويل المسار لكائن Path
    target.parent.mkdir(parents=True, exist_ok=True)  # إنشاء المجلد الأب لو مش موجود لمنع FileNotFoundError عند الكتابة
    lines = [f"{format_expense_line(item)}\n" for item in expenses]  # تجهيز كل السطور بـ list comprehension قبل فتح الملف المؤقت
    temp_path: Path | None = None  # متغير يحتفظ بمسار الملف المؤقت لتنظيفه لو حصل خطأ
    replaced = False  # علم يحدد هل تم استبدال الملف الأصلي بنجاح أم لا
    try:  # محاولة الكتابة في الملف المؤقت ثم استبدال الملف الأصلي
        with tempfile.NamedTemporaryFile(  # إنشاء ملف مؤقت فريد في نفس مجلد الملف الأصلي (شرط ذرية os.replace)
            mode="w",  # وضع الكتابة النصية
            encoding="utf-8",  # تثبيت ترميز UTF-8 لدعم الأسماء العربية بدون إضافة BOM
            newline="\n",  # توحيد رمز نهاية السطر على Windows و Linux
            dir=target.parent,  # حفظ الملف المؤقت بنفس المجلد ونفس القرص
            prefix=f".{target.stem}_",  # بادئة واضحة لتمييز الملف المؤقت لو اتشاف
            suffix=".tmp",  # امتداد ملف مؤقت
            delete=False,  # منع الحذف التلقائي عند الإغلاق عشان نقدر نستبدل بيه الملف الأصلي
        ) as temp_file:  # تسمية كائن الملف المؤقت المفتوح
            temp_path = Path(temp_file.name)  # حفظ مسار الملف المؤقت للوصول إليه بعد الإغلاق
            temp_file.writelines(lines)  # كتابة جميع سطور المصاريف دفعة واحدة
            temp_file.flush()  # تفريغ ذاكرة بايثون المؤقتة إلى نظام التشغيل
            os.fsync(temp_file.fileno())  # إجبار نظام التشغيل على تثبيت البيانات فعلياً على القرص قبل الاستبدال
        os.replace(temp_path, target)  # استبدال الملف الأصلي بالملف المؤقت ذرّياً بعد إغلاق الملف (مهم جداً على Windows)
        replaced = True  # تأكيد إن الاستبدال نجح والملف المؤقت لم يعد موجوداً
    finally:  # بلوك ينفّذ دائماً سواء نجح الحفظ أو حصل خطأ
        if temp_path is not None and not replaced and temp_path.exists():  # لو الاستبدال ما تمش ولسه فيه ملف مؤقت متروك
            try:  # محاولة حذف الملف المؤقت بأمان
                temp_path.unlink()  # مسح الملف المؤقت المتبقي لمنع تراكم ملفات تالفة
            except OSError:  # تجاهل خطأ الحذف عشان ما يخفيش الخطأ الأصلي لو موجود
                pass  # عدم رفع استثناء جديد داخل finally