#TODO: المرحلة التانية من المشروع (tracker.py) — باقي الملفات (storage.py, reports.py, main.py) في الخطوات الجاية
from __future__ import annotations  # تفعيل استخدام أنواع البيانات الحديثة (Type Hints) في تعريف الدوال
from models import Expense, validate_category  # استيراد كلاس المصروف ودالة التحقق من التصنيف من ملف models.py


class ExpenseTracker:  # كلاس مسؤول عن إدارة قائمة كائنات Expense في الذاكرة (إضافة وعرض وبحث وحذف)
    def __init__(self, initial_expenses: list[Expense] | None = None) -> None:  # دالة تهيئة تستقبل قائمة مصاريف محمّلة من الملف أو None عند البدء من الصفر
        self._expenses: list[Expense] = []  # القائمة الداخلية لحفظ كائنات المصاريف (محمية بشرطة واحدة حسب PEP 8)
        if initial_expenses is not None:  # لو تم تمرير مصاريف محمّلة من ملف التخزين
            if not isinstance(initial_expenses, list):  # التأكد إن البيانات الممررة جاية كقائمة list فعلياً
                raise TypeError("Initial expenses must be provided as a list.")  # رفع خطأ نوع لو مش قائمة
            seen_ids: set[int] = set()  # مجموعة مساعدة لاكتشاف أي أرقام ID مكررة داخل البيانات الأولية
            for item in initial_expenses:  # المرور على كل سجل داخل القائمة الأولية للتحقق منه
                if not isinstance(item, Expense):  # التأكد إن كل عنصر فعلاً كائن من كلاس Expense
                    raise TypeError("All items in initial expenses must be Expense objects.")  # رفع خطأ نوع لو فيه عنصر غريب
                if item.expense_id in seen_ids:  # فحص لو رقم المصروف اتكرر قبل كده
                    raise ValueError(f"Duplicate expense ID found: {item.expense_id}.")  # رفض التكرار عشان الـ ID يفضل فريد لكل مصروف
                seen_ids.add(item.expense_id)  # تسجيل الرقم في مجموعة الأرقام اللي اتفحصت
                self._expenses.append(item)  # إضافة الكائن السليم للقائمة الداخلية

    def generate_next_id(self) -> int:  # دالة توليد رقم ID جديد وفريد للمصروف القادم
        if not self._expenses:  # لو قائمة المصاريف فاضية حالياً
            return 1  # أول مصروف ياخد رقم 1
        return max(item.expense_id for item in self._expenses) + 1  # حساب أعلى ID موجود حالياً وإضافة 1 لتفادي التكرار بعد الحذف

    def add_expense(  # دالة إضافة مصروف جديد وإنشاء كائن Expense وحفظه في القائمة
        self,  # مؤشر الكائن الحالي
        title: str,  # عنوان المصروف
        amount: int | float,  # مبلغ المصروف
        category: str,  # تصنيف المصروف
        expense_date: str,  # تاريخ المصروف بصيغة YYYY-MM-DD
    ) -> Expense:  # الدالة ترجع كائن المصروف الجديد بعد إضافته
        next_id = self.generate_next_id()  # توليد الرقم التعريفي الجديد تلقائياً
        new_expense = Expense(  # إنشاء كائن Expense (وهو نفسه بيعمل كل التحققات من العنوان والمبلغ والتصنيف والتاريخ)
            expense_id=next_id,  # تمرير الرقم التعريفي المولّد
            title=title,  # تمرير العنوان
            amount=amount,  # تمرير المبلغ (بيعدي على setter الخاص بـ @property)
            category=category,  # تمرير التصنيف
            expense_date=expense_date,  # تمرير التاريخ
        )  # إغلاق إنشاء الكائن
        self._expenses.append(new_expense)  # إضافة الكائن الجديد للقائمة فقط لو نجح في كل التحققات
        return new_expense  # إرجاع المصروف الجديد عشان main.py يعرض تأكيده للمستخدم

    def get_all_expenses(self) -> list[Expense]:  # دالة ترجع نسخة آمنة من قائمة كل المصاريف
        return list(self._expenses)  # إرجاع نسخة سطحية عشان أي تعديل خارجي على القائمة ميبوظش _expenses

    def search_by_category(self, category: str) -> list[Expense]:  # دالة البحث عن كل المصاريف التابعة لتصنيف معين
        valid_category = validate_category(category)  # التحقق من التصنيف وتوحيد حالة حروفه (مثلاً food تبقى Food)
        return [  # استخدام list comprehension لتصفية المصاريف المطابقة للتصنيف
            item for item in self._expenses if item.category == valid_category  # شرط اختيار المصاريف اللي تصنيفها مطابق
        ]  # إرجاع قائمة المصاريف المطابقة (بتكون فاضية لو مفيش سجلات للتصنيف)

    def delete_expense(self, expense_id: int) -> bool:  # دالة حذف مصروف برقمه التعريفي وإرجاع True أو False حسب النجاح
        if isinstance(expense_id, bool) or not isinstance(expense_id, int):  # منع تمرير bool أو نصوص كرقم ID
            raise TypeError("Expense ID must be an integer.")  # رفع خطأ نوع لو الـ ID مش عدد صحيح حقيقي
        if expense_id < 1:  # رفض الصفر والأرقام السالبة لأن الـ ID يبدأ من 1
            raise ValueError("Expense ID must be greater than or equal to 1.")  # رفع خطأ قيمة لو الرقم أقل من 1
        for index, item in enumerate(self._expenses):  # المرور على القائمة مع رقم الفهرس باستخدام enumerate
            if item.expense_id == expense_id:  # لو لقينا المصروف صاحب الرقم المطلوب
                self._expenses.pop(index)  # حذفه من القائمة الداخلية باستخدام الفهرس
                return True  # إرجاع True لتأكيد نجاح الحذف
        return False  # إرجاع False لو خلصنا البحث والرقم مش موجود في القائمة

    def __len__(self) -> int:  # دالة سحرية تخلي len(tracker) ترجع عدد المصاريف المسجلة حالياً
        return len(self._expenses)  # إرجاع طول القائمة الداخلية