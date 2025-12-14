import tkinter as tk
from tkinter import messagebox, ttk
from tkcalendar import DateEntry
import mysql.connector
from mysql.connector import Error
from db_config import DB_CONFIG
from datetime import datetime, timedelta
import threading
import time
from plyer import notification


# --- Visual Theme ---
COLORS = {
    "bg_default": "#f3f4f6",
    "bg_white": "#ffffff",
    "primary": "#3b82f6",
    "primary_hover": "#2563eb",
    "danger": "#ef4444",
    "danger_hover": "#dc2626",
    "success": "#22c55e",
    "success_hover": "#16a34a",
    "muted": "#6b7280",
    "text": "#1f2937",
    "border": "#e5e7eb",
    "selected": "#dbeafe",
}

FONT_HEADING = ("Segoe UI", 20, "bold")
FONT_SUBHEADING = ("Segoe UI", 14, "bold")
FONT_BODY = ("Segoe UI", 10)
FONT_BUTTON = ("Segoe UI", 10, "bold")

FORM_INPUT_WIDTH = 32
FORM_COMBO_WIDTH = 24


def setup_styles(root):
    """Configure global ttk styles for a flatter, web-like look."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        # Reason: fallback to current theme if clam unavailable
        pass

    root.configure(bg=COLORS["bg_default"])
    root.option_add("*Font", FONT_BODY)
    root.option_add("*Foreground", COLORS["text"])

    style.configure(
        "Treeview",
        background=COLORS["bg_white"],
        fieldbackground=COLORS["bg_white"],
        foreground=COLORS["text"],
        rowheight=26,
        bordercolor=COLORS["border"],
        borderwidth=1,
    )
    style.configure(
        "Treeview.Heading",
        background=COLORS["bg_white"],
        foreground=COLORS["muted"],
        font=FONT_BUTTON,
        relief="flat",
        bordercolor=COLORS["border"],
    )
    style.map(
        "Treeview",
        background=[("selected", COLORS["selected"])],
        foreground=[("selected", COLORS["text"])],
    )

    style.configure(
        "TNotebook",
        background=COLORS["bg_default"],
        borderwidth=0,
        tabmargins=0,
    )
    style.configure(
        "TNotebook.Tab",
        background=COLORS["bg_default"],
        padding=(12, 8),
        font=FONT_BODY,
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", COLORS["bg_white"])],
        foreground=[("selected", COLORS["text"])],
    )

    style.configure(
        "TCombobox",
        fieldbackground=COLORS["bg_white"],
        background=COLORS["bg_white"],
        bordercolor=COLORS["border"],
        lightcolor=COLORS["primary"],
        darkcolor=COLORS["border"],
        arrowcolor=COLORS["muted"],
        foreground=COLORS["text"],
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", COLORS["bg_white"])],
        foreground=[("!disabled", COLORS["text"])],
    )


def style_entry(entry):
    """Apply flat styling to entry widgets."""
    entry.configure(
        font=FONT_BODY,
        bg=COLORS["bg_white"],
        fg=COLORS["text"],
        relief=tk.FLAT,
        bd=1,
        highlightthickness=1,
        highlightbackground=COLORS["border"],
        highlightcolor=COLORS["primary"],
        insertbackground=COLORS["text"],
    )


def style_text(text_widget):
    """Apply flat styling to multi-line text widgets."""
    text_widget.configure(
        font=FONT_BODY,
        bg=COLORS["bg_white"],
        fg=COLORS["text"],
        relief=tk.FLAT,
        bd=1,
        highlightthickness=1,
        highlightbackground=COLORS["border"],
        highlightcolor=COLORS["primary"],
        insertbackground=COLORS["text"],
    )


def style_dateentry(date_entry):
    """Apply consistent font to DateEntry widgets."""
    date_entry.configure(font=FONT_BODY)


class ModernButton(tk.Button):
    """Flat button with hover effect to mimic web buttons."""

    def __init__(self, master=None, variant="primary", *args, **kwargs):
        variant_map = {
            "primary": (COLORS["primary"], COLORS["primary_hover"], "white"),
            "secondary": (COLORS["bg_white"], COLORS["border"], COLORS["text"]),
            "danger": (COLORS["danger"], COLORS["danger_hover"], "white"),
            "success": (COLORS["success"], COLORS["success_hover"], "white"),
        }
        base, hover, fg = variant_map.get(variant, variant_map["primary"])

        super().__init__(
            master,
            *args,
            bg=base,
            fg=fg,
            activebackground=hover,
            activeforeground=fg,
            relief=tk.FLAT,
            bd=0,
            highlightthickness=0,
            font=FONT_BUTTON,
            cursor="hand2",
            padx=12,
            pady=8,
            **kwargs,
        )
        self.base_bg = base
        self.hover_bg = hover
        self.bind("<Enter>", lambda e: self.configure(bg=self.hover_bg))
        self.bind("<Leave>", lambda e: self.configure(bg=self.base_bg))


def create_button(master, text, command, variant="primary", width=None):
    """Factory to create a ModernButton with optional width."""
    btn = ModernButton(master, text=text, command=command, variant=variant)
    if width:
        btn.configure(width=width)
    return btn


# --- Database Helper ---
class Database:
    def __init__(self):
        self.config = DB_CONFIG

    def get_connection(self):
        return mysql.connector.connect(**self.config)

    def execute_query(self, query, params=None):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(query, params or ())
            conn.commit()
            return cursor
        except Error as e:
            print(f"Error: {e}")
            return None
        finally:
            conn.close()

    def fetch_all(self, query, params=None):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(query, params or ())
            return cursor.fetchall()
        except Error as e:
            print(f"Error: {e}")
            return []
        finally:
            conn.close()

    def fetch_one(self, query, params=None):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(query, params or ())
            return cursor.fetchone()
        except Error as e:
            print(f"Error: {e}")
            return None
        finally:
            conn.close()


db = Database()


# --- Login Frame ---
class LoginFrame(tk.Frame):
    def __init__(self, master, on_login_success):
        super().__init__(master)
        self.on_login_success = on_login_success
        self.configure(bg=COLORS["bg_default"])

        # Container
        container = tk.Frame(
            self,
            bg=COLORS["bg_white"],
            padx=40,
            pady=40,
            relief=tk.FLAT,
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
        )
        container.pack(expand=True)

        tk.Label(
            container,
            text="DeadLiner",
            font=FONT_HEADING,
            bg=COLORS["bg_white"],
            fg=COLORS["primary"],
        ).pack(pady=(0, 20))

        tk.Label(
            container,
            text="Email",
            bg=COLORS["bg_white"],
            anchor="w",
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(fill="x")
        self.email_entry = tk.Entry(container, width=FORM_INPUT_WIDTH)
        self.email_entry.pack(fill="x", pady=(5, 15))
        style_entry(self.email_entry)

        tk.Label(
            container,
            text="Password",
            bg=COLORS["bg_white"],
            anchor="w",
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(fill="x")
        self.password_entry = tk.Entry(container, width=FORM_INPUT_WIDTH, show="*")
        self.password_entry.pack(fill="x", pady=(5, 20))
        style_entry(self.password_entry)

        create_button(
            container, text="Login", command=self.login, variant="primary", width=24
        ).pack(pady=5)

        # Quick Login (Demo)
        demo_frame = tk.Frame(container, bg=COLORS["bg_white"], pady=20)
        demo_frame.pack()
        tk.Label(
            demo_frame,
            text="Quick Login (Demo):",
            bg=COLORS["bg_white"],
            fg=COLORS["muted"],
            font=("Segoe UI", 9, "bold"),
        ).pack()
        create_button(
            demo_frame,
            text="As Instructor",
            command=lambda: self.quick_login("instructor"),
            variant="secondary",
        ).pack(side=tk.LEFT, padx=5)
        create_button(
            demo_frame,
            text="As Student",
            command=lambda: self.quick_login("student"),
            variant="secondary",
        ).pack(side=tk.LEFT, padx=5)
        create_button(
            demo_frame,
            text="As Admin",
            command=lambda: self.quick_login("admin"),
            variant="secondary",
        ).pack(side=tk.LEFT, padx=5)

    def login(self):
        email = self.email_entry.get()
        password = self.password_entry.get()

        user = db.fetch_one(
            "SELECT * FROM users WHERE email=%s AND password=%s", (email, password)
        )
        if user:
            self.on_login_success(user)
        else:
            messagebox.showerror("Login Failed", "Invalid email or password")

    def quick_login(self, role_type):
        if role_type == "instructor":
            self.email_entry.delete(0, tk.END)
            self.email_entry.insert(0, "instructor@uni.edu")
            self.password_entry.delete(0, tk.END)
            self.password_entry.insert(0, "Password123!")
        elif role_type == "admin":
            self.email_entry.delete(0, tk.END)
            self.email_entry.insert(0, "admin@uni.edu")
            self.password_entry.delete(0, tk.END)
            self.password_entry.insert(0, "AdminPass123!")
        else:
            self.email_entry.delete(0, tk.END)
            self.email_entry.insert(0, "student@uni.edu")
            self.password_entry.delete(0, tk.END)
            self.password_entry.insert(0, "Password123!")
        self.login()


# --- Instructor Dashboard ---
class InstructorDashboard(tk.Frame):
    def __init__(self, master, user, logout_callback):
        super().__init__(master)
        self.user = user
        self.logout_callback = logout_callback
        self.configure(bg=COLORS["bg_default"])

        # Header
        header = tk.Frame(
            self,
            bg=COLORS["bg_white"],
            height=60,
            padx=20,
            pady=10,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
        )
        header.pack(fill="x")
        tk.Label(
            header,
            text=f"Welcome, {user['name']} (Instructor)",
            font=FONT_SUBHEADING,
            bg=COLORS["bg_white"],
            fg=COLORS["text"],
        ).pack(side=tk.LEFT, pady=5)
        create_button(
            header, text="Logout", command=self.logout_callback, variant="danger"
        ).pack(side=tk.RIGHT, pady=5)

        # Content
        content = tk.Frame(self, bg=COLORS["bg_default"], padx=20, pady=20)
        content.pack(fill="both", expand=True)

        # Toolbar
        toolbar = tk.Frame(content, bg=COLORS["bg_default"])
        toolbar.pack(fill="x", pady=(0, 10), padx=5)

        # Filters
        tk.Label(
            toolbar,
            text="Filter by Course:",
            bg=COLORS["bg_default"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(side=tk.LEFT, padx=5)
        self.filter_course = ttk.Combobox(
            toolbar, state="readonly", width=FORM_COMBO_WIDTH
        )
        self.filter_course.pack(side=tk.LEFT, padx=5)
        self.filter_course.bind("<<ComboboxSelected>>", lambda e: self.load_deadlines())

        tk.Label(
            toolbar,
            text="Type:",
            bg=COLORS["bg_default"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(side=tk.LEFT, padx=5)
        self.filter_type = ttk.Combobox(
            toolbar,
            values=["All Types", "Assignment", "Exam", "Project"],
            state="readonly",
            width=FORM_COMBO_WIDTH,
        )
        self.filter_type.current(0)
        self.filter_type.pack(side=tk.LEFT, padx=5)
        self.filter_type.bind("<<ComboboxSelected>>", lambda e: self.load_deadlines())

        tk.Label(
            toolbar,
            text="Sort:",
            bg=COLORS["bg_default"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(side=tk.LEFT, padx=5)
        self.sort_by = ttk.Combobox(
            toolbar,
            values=["Date Asc", "Date Desc"],
            state="readonly",
            width=FORM_COMBO_WIDTH,
        )
        self.sort_by.current(0)
        self.sort_by.pack(side=tk.LEFT, padx=5)
        self.sort_by.bind("<<ComboboxSelected>>", lambda e: self.load_deadlines())

        create_button(
            toolbar,
            text="+ Add Deadline",
            command=self.open_add_deadline_window,
            variant="primary",
        ).pack(side=tk.RIGHT)
        create_button(
            toolbar,
            text="Refresh",
            command=self.reload_and_refresh,
            variant="secondary",
        ).pack(side=tk.RIGHT, padx=10)

        # Table
        columns = ("ID", "Course", "Title", "Type", "Due Date")
        self.tree = ttk.Treeview(content, columns=columns, show="headings")
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150)

        self.tree.pack(fill="both", expand=True)

        # Context Menu
        self.tree.bind("<Button-3>", self.show_context_menu)
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Edit", command=self.edit_deadline)
        self.context_menu.add_command(label="Delete", command=self.delete_deadline)

        self.populate_course_filter()
        self.load_deadlines()

    def populate_course_filter(self):
        courses = db.fetch_all(
            "SELECT course_name FROM courses WHERE instructor_id=%s",
            (self.user["user_id"],),
        )
        values = ["All Courses"] + [c["course_name"] for c in courses]
        self.filter_course["values"] = values
        self.filter_course.current(0)

    def reload_and_refresh(self):
        self.populate_course_filter()
        self.load_deadlines()

    def load_deadlines(self):
        # Clear existing
        for i in self.tree.get_children():
            self.tree.delete(i)

        # Build Query
        query = """
            SELECT d.deadline_id, c.course_name, d.title, d.type, d.due_date 
            FROM deadlines d
            JOIN courses c ON d.course_id = c.course_id
            WHERE c.instructor_id = %s
        """
        params = [self.user["user_id"]]

        # Apply Filters
        selected_course = self.filter_course.get()
        if selected_course and selected_course != "All Courses":
            query += " AND c.course_name = %s"
            params.append(selected_course)

        selected_type = self.filter_type.get()
        if selected_type and selected_type != "All Types":
            query += " AND d.type = %s"
            params.append(selected_type)

        # Apply Sort
        if self.sort_by.get() == "Date Desc":
            query += " ORDER BY d.due_date DESC"
        else:
            query += " ORDER BY d.due_date ASC"

        deadlines = db.fetch_all(query, tuple(params))

        for d in deadlines:
            self.tree.insert(
                "",
                tk.END,
                values=(
                    d["deadline_id"],
                    d["course_name"],
                    d["title"],
                    d["type"],
                    d["due_date"],
                ),
            )

    def open_add_deadline_window(self, deadline_id=None):
        window = tk.Toplevel(self)
        window.title("Edit Deadline" if deadline_id else "Add New Deadline")
        window.geometry("400x500")
        window.configure(bg=COLORS["bg_default"])

        form = tk.Frame(window, bg=COLORS["bg_default"])
        form.pack(fill="x", padx=40)

        # Get courses
        courses = db.fetch_all(
            "SELECT * FROM courses WHERE instructor_id=%s", (self.user["user_id"],)
        )
        if not courses:
            tk.Label(
                window, text="No courses found. Create a course first (DB)."
            ).pack()
            return

        course_names = [c["course_name"] for c in courses]
        course_map = {c["course_name"]: c["course_id"] for c in courses}
        id_course_map = {c["course_id"]: c["course_name"] for c in courses}

        tk.Label(
            form,
            text="Title",
            bg=COLORS["bg_default"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(pady=5)
        e_title = tk.Entry(form, width=FORM_INPUT_WIDTH)
        e_title.pack(fill="x")
        style_entry(e_title)

        tk.Label(
            form,
            text="Description",
            bg=COLORS["bg_default"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(pady=5)
        e_desc = tk.Text(form, height=3, width=40)
        e_desc.pack(fill="x")
        style_text(e_desc)

        tk.Label(
            form,
            text="Course",
            bg=COLORS["bg_default"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(pady=5)
        e_course = ttk.Combobox(
            form, values=course_names, state="readonly", width=FORM_COMBO_WIDTH
        )
        e_course.pack(fill="x")
        e_course.current(0)

        tk.Label(
            form,
            text="Type",
            bg=COLORS["bg_default"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(pady=5)
        e_type = ttk.Combobox(
            form,
            values=["Assignment", "Exam", "Project"],
            state="readonly",
            width=FORM_COMBO_WIDTH,
        )
        e_type.pack(fill="x")
        e_type.current(0)

        tk.Label(
            form,
            text="Due Date",
            bg=COLORS["bg_default"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(pady=5)
        e_date = DateEntry(
            form, width=12, background="darkblue", foreground="white", borderwidth=2
        )
        e_date.pack(fill="x")
        style_dateentry(e_date)

        tk.Label(
            form,
            text="Due Time (HH:MM 24h)",
            bg=COLORS["bg_default"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(pady=5)
        e_time = tk.Entry(form, width=FORM_INPUT_WIDTH)
        e_time.insert(0, "23:59")
        e_time.pack(fill="x")
        style_entry(e_time)

        # If editing, populate fields
        if deadline_id:
            d = db.fetch_one(
                "SELECT * FROM deadlines WHERE deadline_id=%s", (deadline_id,)
            )
            if d:
                e_title.insert(0, d["title"])
                e_desc.insert("1.0", d["description"])
                e_course.set(id_course_map.get(d["course_id"], ""))
                e_type.set(d["type"])
                if isinstance(d["due_date"], datetime):
                    e_date.set_date(d["due_date"].date())
                    e_time.delete(0, tk.END)
                    e_time.insert(0, d["due_date"].strftime("%H:%M"))

        def save():
            title = e_title.get()
            desc = e_desc.get("1.0", tk.END).strip()
            course_id = course_map.get(e_course.get())
            d_type = e_type.get()
            date_str = e_date.get_date().strftime("%Y-%m-%d")
            time_str = e_time.get()

            full_datetime = f"{date_str} {time_str}:00"

            if not title or not course_id:
                messagebox.showerror("Error", "Title and Course are required")
                return

            try:
                if deadline_id:
                    # Update
                    db.execute_query(
                        "UPDATE deadlines SET course_id=%s, title=%s, description=%s, type=%s, due_date=%s WHERE deadline_id=%s",
                        (course_id, title, desc, d_type, full_datetime, deadline_id),
                    )
                    messagebox.showinfo("Success", "Deadline Updated")
                else:
                    # Insert
                    db.execute_query(
                        "INSERT INTO deadlines (course_id, title, description, type, due_date) VALUES (%s, %s, %s, %s, %s)",
                        (course_id, title, desc, d_type, full_datetime),
                    )
                    messagebox.showinfo("Success", "Deadline Added")

                window.destroy()
                self.load_deadlines()
            except Exception as e:
                messagebox.showerror("Error", str(e))

        create_button(
            window,
            text="Update" if deadline_id else "Save",
            command=save,
            variant="primary",
            width=16,
        ).pack(pady=20)

    def show_context_menu(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)

    def edit_deadline(self):
        selected = self.tree.selection()
        if not selected:
            return
        item = self.tree.item(selected[0])
        d_id = item["values"][0]
        self.open_add_deadline_window(d_id)

    def delete_deadline(self):
        selected = self.tree.selection()
        if not selected:
            return
        item = self.tree.item(selected[0])
        d_id = item["values"][0]

        if messagebox.askyesno("Confirm", "Delete this deadline?"):
            db.execute_query("DELETE FROM deadlines WHERE deadline_id=%s", (d_id,))
            self.load_deadlines()


# --- Student Dashboard ---
class StudentDashboard(tk.Frame):
    def __init__(self, master, user, logout_callback):
        super().__init__(master)
        self.user = user
        self.logout_callback = logout_callback
        self.configure(bg=COLORS["bg_default"])

        # Header
        header = tk.Frame(
            self,
            bg=COLORS["bg_white"],
            height=60,
            padx=20,
            pady=10,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
        )
        header.pack(fill="x")
        tk.Label(
            header,
            text=f"Welcome, {user['name']} (Student)",
            font=FONT_SUBHEADING,
            bg=COLORS["bg_white"],
            fg=COLORS["text"],
        ).pack(side=tk.LEFT, pady=5)
        create_button(
            header, text="Logout", command=self.logout_callback, variant="danger"
        ).pack(side=tk.RIGHT, pady=5)

        # Content
        content = tk.Frame(self, bg=COLORS["bg_default"], padx=20, pady=20)
        content.pack(fill="both", expand=True)

        # Tabs
        notebook = ttk.Notebook(content)
        notebook.pack(fill="both", expand=True)

        # Tab 1: Course Deadlines
        self.frame_deadlines = tk.Frame(notebook, bg=COLORS["bg_white"])
        notebook.add(self.frame_deadlines, text="Course Deadlines")

        # Deadlines Filter Bar
        d_toolbar = tk.Frame(self.frame_deadlines, bg=COLORS["bg_white"], pady=5)
        d_toolbar.pack(fill="x", padx=10)

        tk.Label(
            d_toolbar,
            text="Filter Course:",
            bg=COLORS["bg_white"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(side=tk.LEFT, padx=5)
        self.d_filter_course = ttk.Combobox(
            d_toolbar, state="readonly", width=FORM_COMBO_WIDTH
        )
        self.d_filter_course.pack(side=tk.LEFT, padx=5)
        self.d_filter_course.bind("<<ComboboxSelected>>", lambda e: self.load_data())

        tk.Label(
            d_toolbar,
            text="Type:",
            bg=COLORS["bg_white"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(side=tk.LEFT, padx=5)
        self.d_filter_type = ttk.Combobox(
            d_toolbar,
            values=["All Types", "Assignment", "Exam", "Project"],
            state="readonly",
            width=FORM_COMBO_WIDTH,
        )
        self.d_filter_type.current(0)
        self.d_filter_type.pack(side=tk.LEFT, padx=5)
        self.d_filter_type.bind("<<ComboboxSelected>>", lambda e: self.load_data())

        tk.Label(
            d_toolbar,
            text="Sort:",
            bg=COLORS["bg_white"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(side=tk.LEFT, padx=5)
        self.d_sort = ttk.Combobox(
            d_toolbar,
            values=["Date Asc", "Date Desc"],
            state="readonly",
            width=FORM_COMBO_WIDTH,
        )
        self.d_sort.current(0)
        self.d_sort.pack(side=tk.LEFT, padx=5)
        self.d_sort.bind("<<ComboboxSelected>>", lambda e: self.load_data())

        self.tree_d = ttk.Treeview(
            self.frame_deadlines,
            columns=("Course", "Title", "Type", "Due Date"),
            show="headings",
        )
        for col in ("Course", "Title", "Type", "Due Date"):
            self.tree_d.heading(col, text=col)
        self.tree_d.pack(fill="both", expand=True, padx=10, pady=10)

        # Tab 2: Personal Reminders
        self.frame_reminders = tk.Frame(notebook, bg=COLORS["bg_white"])
        notebook.add(self.frame_reminders, text="My Reminders")

        create_button(
            self.frame_reminders,
            text="+ Add Reminder",
            command=self.open_add_reminder,
            variant="success",
        ).pack(anchor="e", padx=10, pady=5)

        self.tree_r = ttk.Treeview(
            self.frame_reminders, columns=("ID", "Title", "Date"), show="headings"
        )
        self.tree_r.heading("ID", text="ID")
        self.tree_r.heading("Title", text="Title")
        self.tree_r.heading("Date", text="Date")
        self.tree_r.pack(fill="both", expand=True, padx=10, pady=10)

        # Context menu for reminders
        self.tree_r.bind("<Button-3>", self.show_reminder_menu)
        self.rem_menu = tk.Menu(self, tearoff=0)
        self.rem_menu.add_command(label="Edit", command=self.edit_reminder)
        self.rem_menu.add_command(label="Delete", command=self.delete_reminder)

        self.populate_student_filters()
        self.load_data()

    def populate_student_filters(self):
        # In a real app, join with enrollments. Here show all unique courses in deadlines.
        courses = db.fetch_all("SELECT DISTINCT course_name FROM courses")
        values = ["All Courses"] + [c["course_name"] for c in courses]
        self.d_filter_course["values"] = values
        self.d_filter_course.current(0)

    def load_data(self):
        # 1. Deadlines
        for i in self.tree_d.get_children():
            self.tree_d.delete(i)

        query = """
            SELECT c.course_name, d.title, d.type, d.due_date 
            FROM deadlines d
            JOIN courses c ON d.course_id = c.course_id
        """
        params = []
        conditions = []

        # Filters
        sel_course = self.d_filter_course.get()
        if sel_course and sel_course != "All Courses":
            conditions.append("c.course_name = %s")
            params.append(sel_course)

        sel_type = self.d_filter_type.get()
        if sel_type and sel_type != "All Types":
            conditions.append("d.type = %s")
            params.append(sel_type)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        # Sort
        if self.d_sort.get() == "Date Desc":
            query += " ORDER BY d.due_date DESC"
        else:
            query += " ORDER BY d.due_date ASC"

        deadlines = db.fetch_all(query, tuple(params))
        for d in deadlines:
            self.tree_d.insert(
                "",
                tk.END,
                values=(d["course_name"], d["title"], d["type"], d["due_date"]),
            )

        # 2. Reminders
        for i in self.tree_r.get_children():
            self.tree_r.delete(i)

        reminders = db.fetch_all(
            "SELECT * FROM reminders WHERE student_id=%s ORDER BY date ASC",
            (self.user["user_id"],),
        )
        for r in reminders:
            self.tree_r.insert(
                "", tk.END, values=(r["reminder_id"], r["title"], r["date"])
            )

    def open_add_reminder(self, reminder_id=None):
        window = tk.Toplevel(self)
        window.title("Edit Reminder" if reminder_id else "Add Reminder")
        window.geometry("350x400")
        window.configure(bg=COLORS["bg_default"])

        tk.Label(
            window,
            text="Title",
            bg=COLORS["bg_default"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(pady=5)
        e_title = tk.Entry(window, width=FORM_INPUT_WIDTH)
        e_title.pack(fill="x")
        style_entry(e_title)

        tk.Label(
            window,
            text="Description",
            bg=COLORS["bg_default"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(pady=5)
        e_desc = tk.Text(window, height=3, width=30)
        e_desc.pack()
        style_text(e_desc)

        tk.Label(
            window,
            text="Date",
            bg=COLORS["bg_default"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(pady=5)
        e_date = DateEntry(window, width=12)
        e_date.pack()
        style_dateentry(e_date)

        tk.Label(
            window,
            text="Time (HH:MM)",
            bg=COLORS["bg_default"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(pady=5)
        e_time = tk.Entry(window, width=FORM_INPUT_WIDTH)
        e_time.insert(0, "09:00")
        e_time.pack(fill="x")
        style_entry(e_time)

        # Pre-fill if editing
        if reminder_id:
            r = db.fetch_one(
                "SELECT * FROM reminders WHERE reminder_id=%s", (reminder_id,)
            )
            if r:
                e_title.insert(0, r["title"])
                e_desc.insert("1.0", r["description"])
                if isinstance(r["date"], datetime):
                    e_date.set_date(r["date"].date())
                    e_time.delete(0, tk.END)
                    e_time.insert(0, r["date"].strftime("%H:%M"))

        def save():
            title = e_title.get()
            desc = e_desc.get("1.0", tk.END).strip()
            date_str = e_date.get_date().strftime("%Y-%m-%d")
            time_str = e_time.get()

            full_datetime = f"{date_str} {time_str}:00"

            if not title:
                messagebox.showerror("Error", "Title required")
                return

            try:
                if reminder_id:
                    db.execute_query(
                        "UPDATE reminders SET title=%s, description=%s, date=%s WHERE reminder_id=%s",
                        (title, desc, full_datetime, reminder_id),
                    )
                    messagebox.showinfo("Success", "Reminder Updated")
                else:
                    db.execute_query(
                        "INSERT INTO reminders (student_id, title, description, date) VALUES (%s, %s, %s, %s)",
                        (self.user["user_id"], title, desc, full_datetime),
                    )
                    messagebox.showinfo("Success", "Reminder Added")

                window.destroy()
                self.load_data()
            except Exception as e:
                messagebox.showerror("Error", str(e))

        create_button(
            window,
            text="Update" if reminder_id else "Save",
            command=save,
            variant="success",
            width=14,
        ).pack(pady=20)

    def show_reminder_menu(self, event):
        item = self.tree_r.identify_row(event.y)
        if item:
            self.tree_r.selection_set(item)
            self.rem_menu.post(event.x_root, event.y_root)

    def edit_reminder(self):
        selected = self.tree_r.selection()
        if not selected:
            return
        item = self.tree_r.item(selected[0])
        r_id = item["values"][0]
        self.open_add_reminder(r_id)

    def delete_reminder(self):
        selected = self.tree_r.selection()
        if not selected:
            return
        item = self.tree_r.item(selected[0])
        r_id = item["values"][0]

        if messagebox.askyesno("Confirm", "Delete this reminder?"):
            db.execute_query("DELETE FROM reminders WHERE reminder_id=%s", (r_id,))
            self.load_data()


# --- Admin Dashboard ---
class AdminDashboard(tk.Frame):
    def __init__(self, master, user, logout_callback):
        super().__init__(master)
        self.user = user
        self.logout_callback = logout_callback
        self.configure(bg=COLORS["bg_default"])

        # Header
        header = tk.Frame(self, bg=COLORS["primary"], height=60, padx=20, pady=10)
        header.pack(fill="x")
        tk.Label(
            header,
            text="Admin Dashboard",
            font=FONT_SUBHEADING,
            bg=COLORS["primary"],
            fg="white",
        ).pack(side=tk.LEFT, pady=5)
        create_button(
            header, text="Logout", command=self.logout_callback, variant="danger"
        ).pack(side=tk.RIGHT, pady=5)

        # Content
        content = tk.Frame(self, bg=COLORS["bg_default"], padx=20, pady=20)
        content.pack(fill="both", expand=True)

        notebook = ttk.Notebook(content)
        notebook.pack(fill="both", expand=True)

        # --- Users Tab ---
        self.tab_users = tk.Frame(notebook, bg=COLORS["bg_white"])
        notebook.add(self.tab_users, text="Manage Users")

        u_toolbar = tk.Frame(self.tab_users, bg=COLORS["bg_white"], pady=10)
        u_toolbar.pack(fill="x", padx=10)
        create_button(
            u_toolbar,
            text="+ Add User",
            command=self.add_user,
            variant="success",
        ).pack(side=tk.RIGHT)
        create_button(
            u_toolbar, text="Refresh", command=self.load_users, variant="secondary"
        ).pack(side=tk.RIGHT, padx=5)

        self.tree_users = ttk.Treeview(
            self.tab_users, columns=("ID", "Name", "Email", "Role"), show="headings"
        )
        for col in ("ID", "Name", "Email", "Role"):
            self.tree_users.heading(col, text=col)
            self.tree_users.column(col, width=150)
        self.tree_users.pack(fill="both", expand=True, padx=10, pady=10)

        self.tree_users.bind("<Button-3>", self.user_context_menu)
        self.u_menu = tk.Menu(self, tearoff=0)
        self.u_menu.add_command(label="Edit", command=self.edit_user)
        self.u_menu.add_command(label="Delete", command=self.delete_user)

        self.load_users()

        # --- Courses Tab ---
        self.tab_courses = tk.Frame(notebook, bg=COLORS["bg_white"])
        notebook.add(self.tab_courses, text="Manage Courses & Deadlines")

        c_toolbar = tk.Frame(self.tab_courses, bg=COLORS["bg_white"], pady=10)
        c_toolbar.pack(fill="x", padx=10)
        create_button(
            c_toolbar,
            text="+ Add Course",
            command=self.add_course,
            variant="primary",
        ).pack(side=tk.RIGHT)
        create_button(
            c_toolbar, text="Refresh", command=self.load_courses, variant="secondary"
        ).pack(side=tk.RIGHT, padx=5)

        self.tree_courses = ttk.Treeview(
            self.tab_courses,
            columns=("ID", "Course Name", "Instructor"),
            show="headings",
        )
        for col in ("ID", "Course Name", "Instructor"):
            self.tree_courses.heading(col, text=col)
        self.tree_courses.pack(fill="both", expand=True, padx=10, pady=10)

        self.tree_courses.bind("<Button-3>", self.course_context_menu)
        self.c_menu = tk.Menu(self, tearoff=0)
        self.c_menu.add_command(label="Edit Course", command=self.edit_course)
        self.c_menu.add_command(label="Manage Deadlines", command=self.manage_deadlines)
        self.c_menu.add_command(label="Delete Course", command=self.delete_course)

        self.load_courses()

    def load_users(self):
        for i in self.tree_users.get_children():
            self.tree_users.delete(i)
        users = db.fetch_all("SELECT * FROM users ORDER BY user_id")
        for u in users:
            self.tree_users.insert(
                "", tk.END, values=(u["user_id"], u["name"], u["email"], u["role"])
            )

    def add_user(self, user_id=None):
        win = tk.Toplevel(self)
        win.title("Edit User" if user_id else "Add User")
        win.geometry("300x350")
        win.configure(bg=COLORS["bg_default"])

        tk.Label(
            win, text="Name", bg=COLORS["bg_default"], fg=COLORS["text"], font=FONT_BODY
        ).pack(pady=2)
        e_name = tk.Entry(win, width=FORM_INPUT_WIDTH)
        e_name.pack(fill="x", padx=10)
        style_entry(e_name)

        tk.Label(
            win,
            text="Email",
            bg=COLORS["bg_default"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(pady=2)
        e_email = tk.Entry(win, width=FORM_INPUT_WIDTH)
        e_email.pack(fill="x", padx=10)
        style_entry(e_email)

        tk.Label(
            win,
            text="Password",
            bg=COLORS["bg_default"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(pady=2)
        e_pass = tk.Entry(win, width=FORM_INPUT_WIDTH)
        e_pass.pack(fill="x", padx=10)
        style_entry(e_pass)

        tk.Label(
            win, text="Role", bg=COLORS["bg_default"], fg=COLORS["text"], font=FONT_BODY
        ).pack(pady=2)
        e_role = ttk.Combobox(
            win, values=["Student", "Instructor", "Admin"], state="readonly"
        )
        e_role.pack()
        e_role.current(0)

        if user_id:
            u = db.fetch_one("SELECT * FROM users WHERE user_id=%s", (user_id,))
            if u:
                e_name.insert(0, u["name"])
                e_email.insert(0, u["email"])
                e_pass.insert(0, u["password"])
                e_role.set(u["role"])

        def save():
            name = e_name.get()
            email = e_email.get()
            pwd = e_pass.get()
            role = e_role.get()

            if not name or not email or not pwd:
                messagebox.showerror("Error", "All fields required")
                return

            try:
                if user_id:
                    db.execute_query(
                        "UPDATE users SET name=%s, email=%s, password=%s, role=%s WHERE user_id=%s",
                        (name, email, pwd, role, user_id),
                    )
                else:
                    db.execute_query(
                        "INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)",
                        (name, email, pwd, role),
                    )
                win.destroy()
                self.load_users()
            except Exception as e:
                messagebox.showerror("Error", str(e))

        create_button(win, text="Save", command=save, variant="success", width=12).pack(
            pady=15
        )

    def user_context_menu(self, event):
        item = self.tree_users.identify_row(event.y)
        if item:
            self.tree_users.selection_set(item)
            self.u_menu.post(event.x_root, event.y_root)

    def edit_user(self):
        sel = self.tree_users.selection()
        if sel:
            uid = self.tree_users.item(sel[0])["values"][0]
            self.add_user(uid)

    def delete_user(self):
        sel = self.tree_users.selection()
        if sel:
            uid = self.tree_users.item(sel[0])["values"][0]
            if messagebox.askyesno("Confirm", "Delete User?"):
                db.execute_query("DELETE FROM users WHERE user_id=%s", (uid,))
                self.load_users()

    def load_courses(self):
        for i in self.tree_courses.get_children():
            self.tree_courses.delete(i)
        query = """
            SELECT c.course_id, c.course_name, u.name as instructor_name 
            FROM courses c 
            LEFT JOIN users u ON c.instructor_id = u.user_id
        """
        courses = db.fetch_all(query)
        for c in courses:
            self.tree_courses.insert(
                "",
                tk.END,
                values=(
                    c["course_id"],
                    c["course_name"],
                    c["instructor_name"] or "None",
                ),
            )

    def add_course(self, course_id=None):
        win = tk.Toplevel(self)
        win.title("Edit Course" if course_id else "Add Course")
        win.geometry("300x250")
        win.configure(bg=COLORS["bg_default"])

        tk.Label(
            win,
            text="Course Name",
            bg=COLORS["bg_default"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(pady=5)
        e_name = tk.Entry(win, width=FORM_INPUT_WIDTH)
        e_name.pack(fill="x", padx=10)
        style_entry(e_name)

        tk.Label(
            win,
            text="Instructor",
            bg=COLORS["bg_default"],
            fg=COLORS["text"],
            font=FONT_BODY,
        ).pack(pady=5)
        instructors = db.fetch_all(
            "SELECT user_id, name FROM users WHERE role='Instructor'"
        )
        inst_map = {i["name"]: i["user_id"] for i in instructors}
        inst_names = list(inst_map.keys())
        e_inst = ttk.Combobox(
            win, values=inst_names, state="readonly", width=FORM_COMBO_WIDTH
        )
        e_inst.pack()

        if course_id:
            c = db.fetch_one("SELECT * FROM courses WHERE course_id=%s", (course_id,))
            if c:
                e_name.insert(0, c["course_name"])
                # Find instructor name
                for name, iid in inst_map.items():
                    if iid == c["instructor_id"]:
                        e_inst.set(name)
                        break

        def save():
            name = e_name.get()
            inst_name = e_inst.get()
            inst_id = inst_map.get(inst_name)

            if not name:
                messagebox.showerror("Error", "Name required")
                return

            try:
                if course_id:
                    db.execute_query(
                        "UPDATE courses SET course_name=%s, instructor_id=%s WHERE course_id=%s",
                        (name, inst_id, course_id),
                    )
                else:
                    db.execute_query(
                        "INSERT INTO courses (course_name, instructor_id) VALUES (%s, %s)",
                        (name, inst_id),
                    )
                win.destroy()
                self.load_courses()
            except Exception as e:
                messagebox.showerror("Error", str(e))

        create_button(win, text="Save", command=save, variant="primary", width=12).pack(
            pady=20
        )

    def course_context_menu(self, event):
        item = self.tree_courses.identify_row(event.y)
        if item:
            self.tree_courses.selection_set(item)
            self.c_menu.post(event.x_root, event.y_root)

    def edit_course(self):
        sel = self.tree_courses.selection()
        if sel:
            cid = self.tree_courses.item(sel[0])["values"][0]
            self.add_course(cid)

    def delete_course(self):
        sel = self.tree_courses.selection()
        if sel:
            cid = self.tree_courses.item(sel[0])["values"][0]
            if messagebox.askyesno(
                "Confirm", "Delete Course? All deadlines will be deleted."
            ):
                db.execute_query("DELETE FROM courses WHERE course_id=%s", (cid,))
                self.load_courses()

    def manage_deadlines(self):
        sel = self.tree_courses.selection()
        if sel:
            cid = self.tree_courses.item(sel[0])["values"][0]
            self.open_deadline_manager(cid)

    def open_deadline_manager(self, course_id):
        win = tk.Toplevel(self)
        win.title("Manage Deadlines")
        win.geometry("800x600")
        win.configure(bg=COLORS["bg_default"])

        # Toolbar
        toolbar = tk.Frame(win, pady=10, bg=COLORS["bg_default"])
        toolbar.pack(fill="x", padx=10)

        def load_d():
            for i in tree.get_children():
                tree.delete(i)
            deadlines = db.fetch_all(
                "SELECT * FROM deadlines WHERE course_id=%s ORDER BY due_date",
                (course_id,),
            )
            for d in deadlines:
                tree.insert(
                    "",
                    tk.END,
                    values=(d["deadline_id"], d["title"], d["type"], d["due_date"]),
                )

        def add_d(d_id=None):
            # Reuse logic? For now, simple inline
            d_win = tk.Toplevel(win)
            d_win.title("Edit/Add Deadline")
            d_win.geometry("400x450")
            d_win.configure(bg=COLORS["bg_default"])

            tk.Label(
                d_win,
                text="Title",
                bg=COLORS["bg_default"],
                fg=COLORS["text"],
                font=FONT_BODY,
            ).pack(pady=5)
            e_t = tk.Entry(d_win, width=FORM_INPUT_WIDTH)
            e_t.pack(fill="x")
            style_entry(e_t)

            tk.Label(
                d_win,
                text="Description",
                bg=COLORS["bg_default"],
                fg=COLORS["text"],
                font=FONT_BODY,
            ).pack(pady=5)
            e_desc = tk.Text(d_win, height=3, width=40)
            e_desc.pack()
            style_text(e_desc)

            tk.Label(
                d_win,
                text="Type",
                bg=COLORS["bg_default"],
                fg=COLORS["text"],
                font=FONT_BODY,
            ).pack(pady=5)
            e_tp = ttk.Combobox(
                d_win, values=["Assignment", "Exam", "Project"], state="readonly"
            )
            e_tp.pack()
            e_tp.current(0)

            tk.Label(
                d_win,
                text="Date",
                bg=COLORS["bg_default"],
                fg=COLORS["text"],
                font=FONT_BODY,
            ).pack(pady=5)
            e_dt = DateEntry(
                d_win,
                width=12,
                background="darkblue",
                foreground="white",
                borderwidth=2,
            )
            e_dt.pack()
            style_dateentry(e_dt)

            tk.Label(
                d_win,
                text="Due Time (HH:MM 24h)",
                bg=COLORS["bg_default"],
                fg=COLORS["text"],
                font=FONT_BODY,
            ).pack(pady=5)
            e_time = tk.Entry(d_win, width=FORM_INPUT_WIDTH)
            e_time.insert(0, "23:59")
            e_time.pack(fill="x")
            style_entry(e_time)

            if d_id:
                dd = db.fetch_one(
                    "SELECT * FROM deadlines WHERE deadline_id=%s", (d_id,)
                )
                e_t.insert(0, dd["title"])
                e_desc.insert("1.0", dd["description"])
                e_tp.set(dd["type"])
                if isinstance(dd["due_date"], datetime):
                    e_dt.set_date(dd["due_date"].date())
                    e_time.delete(0, tk.END)
                    e_time.insert(0, dd["due_date"].strftime("%H:%M"))

            def save_d():
                title = e_t.get()
                desc = e_desc.get("1.0", tk.END).strip()
                d_type = e_tp.get()
                date_str = e_dt.get_date().strftime("%Y-%m-%d")
                time_str = e_time.get()
                full_date = f"{date_str} {time_str}:00"

                if not title:
                    messagebox.showerror("Error", "Title required")
                    return

                try:
                    if d_id:
                        db.execute_query(
                            "UPDATE deadlines SET title=%s, description=%s, type=%s, due_date=%s WHERE deadline_id=%s",
                            (title, desc, d_type, full_date, d_id),
                        )
                    else:
                        db.execute_query(
                            "INSERT INTO deadlines (course_id, title, description, type, due_date) VALUES (%s, %s, %s, %s, %s)",
                            (course_id, title, desc, d_type, full_date),
                        )
                    d_win.destroy()
                    load_d()
                except Exception as e:
                    messagebox.showerror("Error", str(e))

            create_button(
                d_win, text="Save", command=save_d, variant="primary", width=12
            ).pack(pady=20)

        create_button(
            toolbar, text="Add Deadline", command=add_d, variant="primary"
        ).pack(side=tk.LEFT, padx=10)

        tree = ttk.Treeview(
            win, columns=("ID", "Title", "Type", "Date"), show="headings"
        )
        for c in ("ID", "Title", "Type", "Date"):
            tree.heading(c, text=c)
        tree.pack(fill="both", expand=True)

        # Context menu for deadlines in admin manager
        d_menu = tk.Menu(win, tearoff=0)

        def edit_d_ctx():
            sel = tree.selection()
            if sel:
                add_d(tree.item(sel[0])["values"][0])

        def del_d_ctx():
            sel = tree.selection()
            if sel:
                if messagebox.askyesno("Confirm", "Delete Deadline?"):
                    db.execute_query(
                        "DELETE FROM deadlines WHERE deadline_id=%s",
                        (tree.item(sel[0])["values"][0],),
                    )
                    load_d()

        d_menu.add_command(label="Edit", command=edit_d_ctx)
        d_menu.add_command(label="Delete", command=del_d_ctx)

        def show_d_menu(event):
            item = tree.identify_row(event.y)
            if item:
                tree.selection_set(item)
                d_menu.post(event.x_root, event.y_root)

        tree.bind("<Button-3>", show_d_menu)

        load_d()


# --- Main Application ---
class DeadLinerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("DeadLiner - Academic Planner")
        self.geometry("1024x768")
        setup_styles(self)

        self.current_user = None
        self.show_login()

        # Start notification thread
        self.stop_thread = False
        self.notif_thread = threading.Thread(target=self.notification_check)
        self.notif_thread.daemon = True
        self.notif_thread.start()

    def show_login(self):
        for widget in self.winfo_children():
            widget.destroy()
        LoginFrame(self, self.on_login_success).pack(fill="both", expand=True)

    def on_login_success(self, user):
        self.current_user = user
        for widget in self.winfo_children():
            widget.destroy()

        if user["role"] == "Instructor":
            InstructorDashboard(self, user, self.logout).pack(fill="both", expand=True)
        elif user["role"] == "Admin":
            AdminDashboard(self, user, self.logout).pack(fill="both", expand=True)
        else:
            StudentDashboard(self, user, self.logout).pack(fill="both", expand=True)

    def logout(self):
        self.current_user = None
        self.show_login()

    def notification_check(self):
        # Checks every minute for deadlines within 24 hours
        while not self.stop_thread:
            if self.current_user and self.current_user["role"] == "Student":
                # Check for upcoming deadlines
                now = datetime.now()
                tomorrow = now + timedelta(days=1)

                query = """
                    SELECT d.title, d.due_date 
                    FROM deadlines d
                    WHERE d.due_date BETWEEN %s AND %s
                """
                tasks = db.fetch_all(query, (now, tomorrow))

                if tasks:
                    notification.notify(
                        title="Upcoming Deadlines!",
                        message=f"You have {len(tasks)} deadlines due in the next 24h.",
                        timeout=10,
                    )
            time.sleep(60)  # Check every minute

    def on_close(self):
        self.stop_thread = True
        self.destroy()


if __name__ == "__main__":
    app = DeadLinerApp()
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    app.mainloop()
