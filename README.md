# Personal Expense Tracker (AMIT Python Mini Project)

A console-based Python application for recording, managing, and analyzing personal daily expenses. Built strictly using Python standard libraries with modular architecture, Object-Oriented Programming (OOP), input validation, and safe text-file persistence.

---

## Project Structure

The project is organized into **5 modular files** following Separation of Concerns, containing the exact **3 OOP classes** required by the assignment:

* **`models.py`**: Defines the fixed `CATEGORIES` tuple, input validation helpers (`validate_category`, `validate_date`), and the two data classes:
  * `ExpenseRecord` *(Abstract Base Class)*
  * `Expense` *(Concrete subclass)*
* **`tracker.py`**: Contains the third class, `ExpenseTracker`, which manages the in-memory list of `Expense` objects (auto-generating unique IDs via `max_id + 1`, adding, viewing safe copies, searching by category, and deleting by ID).
* **`storage.py`**: Handles reading and writing `expenses.txt` with `utf-8` / `utf-8-sig` encoding, skipping corrupt lines safely while creating a backup (`expenses.txt.bak`), and performing atomic saves via a temporary file and `os.replace()`.
* **`reports.py`**: Pure functions for financial summaries (`SUM`, `AVG`, `MAX`, `MIN`) using `tuple()` with a generator expression and `math.fsum()`, category totals via dictionary comprehension, amount filtering via list comprehension, and sorting with `lambda`.
* **`main.py`**: The CLI entry point featuring the numbered main menu (1–6), a reports submenu (filter & sort), user input validation with cancel commands (`b` / `back` / `q`), auto-saving after every add/delete, and graceful exit handling (`KeyboardInterrupt` / `EOFError`).
* **`expenses.txt`**: Plain-text storage file using the pipe-delimited format `id|title|amount|category|date`.

---

## How to Run

1. Make sure you have **Python 3.10+** installed (no third-party packages are required).
2. Open your terminal inside the project folder (`personal_expense_tracker`).
3. Run the application:

```bash
python main.py
```

---

## Features & Menu Overview

1. **Add a new expense**: Prompts for title, positive amount, category (by number or name), and date (`YYYY-MM-DD`, or press `Enter` for today). Auto-saves immediately.
2. **View all expenses**: Displays all recorded expenses in a clean, formatted layout.
3. **Search by category**: Filters and displays expenses matching the selected category.
4. **Delete an expense**: Removes a record by its ID and auto-saves immediately. Handles missing or invalid IDs gracefully.
5. **View expense summary**: Shows total records, total spending (`SUM`), average expense (`AVG`), highest (`MAX`) and lowest (`MIN`) expenses, and a **Category Summary**, followed by a submenu to:
   * Filter expenses above a specified amount (`>`)
   * Sort by amount (lowest to highest)
   * Sort by amount (highest to lowest)
6. **Save and exit**: Performs a final safe save before closing the session.

---

## OOP Concepts Demonstrated

* **Abstraction (`ABC` & `@abstractmethod`)**: `ExpenseRecord` inherits from `abc.ABC` and defines the abstract method `display_details()`, preventing direct instantiation and enforcing a consistent contract for subclasses.
* **Inheritance & `super()`**: `Expense` inherits from `ExpenseRecord` and calls `super().__init__(...)` to initialize and validate shared attributes (`expense_id`, `title`, `category`, `date`).
* **Encapsulation & `@property` (Getter / Setter)**: The expense amount is stored in a protected attribute `_amount` (following **PEP 8** conventions instead of double underscores `__`, which are mainly for avoiding name clashes in inheritance). Accessing and modifying `amount` goes through `@property` getter and setter methods that reject non-numeric values, `bool`, `nan`/`inf`, zero, and negative amounts.
* **Single Responsibility & Stateful Management**: `ExpenseTracker` holds real state (the list of `Expense` objects) and focuses on CRUD operations, while file I/O (`storage.py`) and analytics (`reports.py`) are cleanly separated into dedicated modules.

---

## Data Storage & Reliability

* **File Format**: `id|title|amount|category|date` (e.g., `1|Lunch|120.0|Food|2026-12-14`).
* **UTF-8 Support**: Supports both English and Arabic expense titles safely across operating systems.
* **Validation**: Rejects empty titles, `|` and newline characters in titles, non-finite floats (`nan`/`inf`), negative/zero amounts, invalid categories, and non-existent calendar dates (e.g., `2026-02-30`).
* **Auto-Save & Atomic Writes**: Every add or delete triggers an atomic write using a temporary file and `os.replace()` to prevent data corruption.
