import ast
import json
import operator
import os
from datetime import datetime, timedelta
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.core.window import Window

Window.clearcolor = (0.08, 0.09, 0.11, 1)

DATA_FILE = "expenses_v2.json"

BUCKET_RATIOS = {
    "Daily": 0.50,
    "EduCation": 0.10,
    "InveStment": 0.10,
    "EmeRgency": 0.10,
    "EnjoY": 0.10,
    "Charity": 0.05,
    "Reserve": 0.05,
}

# Main screen now displays only the 6 primary virtual envelope buttons
MAIN_BUCKETS = [
    {"label": "Daily Pool (50%)", "bucket": "Daily", "is_daily_master": True, "color": (0.18, 0.50, 0.82, 1)},
    {"label": "EduCation", "bucket": "EduCation", "is_daily_master": False, "color": (0.13, 0.60, 0.45, 1)},
    {"label": "InveStment", "bucket": "InveStment", "is_daily_master": False, "color": (0.11, 0.64, 0.38, 1)},
    {"label": "EmeRgency", "bucket": "EmeRgency", "is_daily_master": False, "color": (0.75, 0.32, 0.25, 1)},
    {"label": "EnjoY", "bucket": "EnjoY", "is_daily_master": False, "color": (0.76, 0.45, 0.24, 1)},
    {"label": "Charity", "bucket": "Charity", "is_daily_master": False, "color": (0.68, 0.50, 0.18, 1)},
]

# 9 sub-categories inside the Daily Pool (50%) popup
DAILY_SUB_CATEGORIES = [
    {"label": "Breakfast", "subs": ["HQ", "Boody", "Canteen"], "color": (0.18, 0.48, 0.78, 1)},
    {"label": "Lunch", "subs": ["HQ", "Boody", "Canteen"], "color": (0.16, 0.54, 0.82, 1)},
    {"label": "Dinner", "subs": ["HQ", "Boody", "Canteen"], "color": (0.20, 0.44, 0.74, 1)},
    {"label": "Hygine", "subs": None, "color": (0.24, 0.42, 0.68, 1)},
    {"label": "TraVel", "subs": None, "color": (0.28, 0.40, 0.66, 1)},
    {"label": "koko/phone", "subs": None, "color": (0.34, 0.38, 0.65, 1)},
    {"label": "RelOad", "subs": None, "color": (0.38, 0.36, 0.62, 1)},
    {"label": "HouSe", "subs": None, "color": (0.44, 0.35, 0.60, 1)},
    {"label": "SistEr", "subs": None, "color": (0.48, 0.34, 0.58, 1)},
]

WARNING_RED = (0.88, 0.14, 0.18, 1)
INCOME_SOURCES = ["Salary", "Allowance", "Freelance", "Other"]

SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


def eval_math_amount(expr_str):
    expr_str = str(expr_str).strip().replace(",", "").replace("×", "*").replace("÷", "/")
    if not expr_str:
        return None
    try:
        node = ast.parse(expr_str, mode="eval").body

        def _eval(n):
            if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
                return float(n.value)
            if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
                return -_eval(n.operand)
            if isinstance(n, ast.BinOp) and type(n.op) in SAFE_OPS:
                right = _eval(n.right)
                if isinstance(n.op, ast.Div) and right == 0:
                    raise ZeroDivisionError
                return SAFE_OPS[type(n.op)](_eval(n.left), right)
            raise ValueError("Invalid expression")

        val = _eval(node)
        return round(val, 2) if val > 0 else None
    except Exception:
        return None


class ExpenseTrackerApp(App):
    def build(self):
        self.title = "Virtual Envelope Expense Tracker"
        self.current_date = datetime.now().strftime("%Y-%m-%d")
        self.active_filter = "Daily"
        self.data = self.load_data()
        self.bucket_buttons = {}

        self.root_layout = BoxLayout(orientation="vertical", padding=10, spacing=8)

        # 1. Top Balance & Filtered Spend Card
        top_card = BoxLayout(orientation="vertical", size_hint_y=0.20, padding=[8, 6], spacing=3)
        self.balance_label = Label(
            text="Total Balance: Rs. 0",
            font_size="20sp",
            bold=True,
            color=(0.2, 0.9, 0.5, 1),
        )
        self.filtered_spend_label = Label(
            text="Today: Rs. 0 / Limit: Rs. 1500",
            font_size="14sp",
            color=(0.9, 0.9, 0.9, 1),
        )
        self.date_status_label = Label(
            text=f"{self.current_date} | View: {self.active_filter}",
            font_size="11sp",
            color=(0.65, 0.70, 0.75, 1),
        )
        top_card.add_widget(self.balance_label)
        top_card.add_widget(self.filtered_spend_label)
        top_card.add_widget(self.date_status_label)
        self.root_layout.add_widget(top_card)

        # 2. Filter Bar (Daily | Weekly | Monthly)
        filter_bar = BoxLayout(size_hint_y=0.07, spacing=6)
        self.filter_buttons = {}
        for f_name in ["Daily", "Weekly", "Monthly"]:
            btn = Button(
                text=f_name,
                font_size="13sp",
                bold=True,
                background_normal="",
                background_color=(0.25, 0.55, 0.9, 1) if f_name == self.active_filter else (0.2, 0.22, 0.26, 1),
            )
            btn.bind(on_press=lambda _, name=f_name: self.set_filter(name))
            self.filter_buttons[f_name] = btn
            filter_bar.add_widget(btn)
        self.root_layout.add_widget(filter_bar)

        # 3. Calculator-Ready Amount Input Row + Income Button
        input_row = BoxLayout(size_hint_y=0.09, spacing=6)
        self.amount_input = TextInput(
            hint_text="Amount or math (e.g. 250+120)",
            input_type="number",
            multiline=False,
            font_size="16sp",
            padding=[10, 10],
            size_hint_x=0.68,
        )
        add_income_btn = Button(
            text="+ Income",
            font_size="14sp",
            bold=True,
            size_hint_x=0.32,
            background_normal="",
            background_color=(0.15, 0.68, 0.40, 1),
        )
        add_income_btn.bind(on_press=self.open_income_source_popup)
        input_row.add_widget(self.amount_input)
        input_row.add_widget(add_income_btn)
        self.root_layout.add_widget(input_row)

        # 4. Compact 2x3 Grid for the 6 Virtual Envelope Buckets
        bucket_grid = GridLayout(cols=2, spacing=8, size_hint_y=0.55)
        for b_cfg in MAIN_BUCKETS:
            btn = Button(
                text=b_cfg["label"],
                markup=True,
                halign="center",
                valign="middle",
                font_size="13sp",
                background_normal="",
                background_color=b_cfg["color"],
            )
            btn.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0] - 10, val[1] - 8)))
            btn.bind(on_press=lambda _, cfg=b_cfg: self.handle_bucket_tap(cfg))
            self.bucket_buttons[b_cfg["bucket"]] = (btn, b_cfg)
            bucket_grid.add_widget(btn)
        self.root_layout.add_widget(bucket_grid)

        # 5. Bottom Utility Bar (Summary, Buckets/In, Limit, Undo)
        bottom_bar = BoxLayout(size_hint_y=0.09, spacing=6)
        utils = [
            ("Summary", (0.25, 0.30, 0.38, 1), self.show_summary_popup),
            ("Buckets/In", (0.15, 0.48, 0.38, 1), self.show_income_and_buckets_popup),
            ("Limit", (0.25, 0.30, 0.38, 1), self.show_limit_popup),
            ("Undo", (0.75, 0.25, 0.25, 1), self.undo_last_transaction),
        ]
        for label_txt, col, handler in utils:
            b = Button(
                text=label_txt,
                font_size="12sp",
                bold=True,
                background_normal="",
                background_color=col,
            )
            b.bind(on_press=handler)
            bottom_bar.add_widget(b)
        self.root_layout.add_widget(bottom_bar)

        self.update_dashboard()
        return self.root_layout

    # ---------------- DATA & VIRTUAL ENVELOPE ENGINE ---------------- #
    def load_data(self):
        default_buckets = {k: 0.0 for k in BUCKET_RATIOS}
        default_data = {
            "daily_limit": 1500.0,
            "buckets": default_buckets,
            "incomes": [],
            "expenses": [],
        }
        if not os.path.exists(DATA_FILE):
            return default_data
        try:
            with open(DATA_FILE, "r") as f:
                loaded = json.load(f)
            loaded.setdefault("daily_limit", 1500.0)
            loaded.setdefault("incomes", [])
            loaded.setdefault("expenses", [])
            buckets = loaded.setdefault("buckets", {})
            for k in BUCKET_RATIOS:
                buckets.setdefault(k, 0.0)
            return loaded
        except Exception:
            return default_data

    def save_data(self):
        with open(DATA_FILE, "w") as f:
            json.dump(self.data, f, indent=2)

    def on_resume(self):
        today = datetime.now().strftime("%Y-%m-%d")
        if today != self.current_date:
            self.current_date = today
            self.update_dashboard()

    def set_filter(self, filter_name):
        self.active_filter = filter_name
        for name, btn in self.filter_buttons.items():
            btn.background_color = (0.25, 0.55, 0.9, 1) if name == filter_name else (0.2, 0.22, 0.26, 1)
        self.update_dashboard()

    # ---------------- INCOME ALLOCATION ---------------- #
    def open_income_source_popup(self, instance):
        amt = eval_math_amount(self.amount_input.text)
        if amt is None:
            return

        box = BoxLayout(orientation="vertical", padding=10, spacing=8)
        preview = (
            f"[b]Add Income: Rs. {amt:,.0f}[/b]\n"
            f"[size=12sp]Daily +Rs.{amt*0.50:,.0f} (50%) | Edu/Inv/Emg/Enj +Rs.{amt*0.10:,.0f} ea | Charity +Rs.{amt*0.05:,.0f}[/size]"
        )
        lbl = Label(text=preview, markup=True, size_hint_y=0.25, halign="center")
        lbl.bind(width=lambda inst, val: setattr(inst, "text_size", (val - 10, None)))
        box.add_widget(lbl)

        preset_grid = GridLayout(cols=2, spacing=6, size_hint_y=0.35)
        popup = Popup(title="Select Income Source", content=box, size_hint=(0.90, 0.58))

        def commit_income(source_tag):
            clean_tag = source_tag.strip() if source_tag.strip() else "General"
            allocations = {}
            for b_name, ratio in BUCKET_RATIOS.items():
                add_val = round(amt * ratio, 2)
                self.data["buckets"][b_name] = round(self.data["buckets"].get(b_name, 0.0) + add_val, 2)
                allocations[b_name] = add_val

            self.data["incomes"].append({
                "amount": amt,
                "source": clean_tag,
                "allocations": allocations,
                "date": datetime.now().strftime("%Y-%m-%d"),
                "time": datetime.now().strftime("%H:%M"),
            })
            self.amount_input.text = ""
            self.save_data()
            self.update_dashboard()
            popup.dismiss()

        for src in INCOME_SOURCES:
            btn = Button(
                text=src,
                font_size="14sp",
                bold=True,
                background_normal="",
                background_color=(0.15, 0.62, 0.42, 1),
            )
            btn.bind(on_press=lambda _, s=src: commit_income(s))
            preset_grid.add_widget(btn)
        box.add_widget(preset_grid)

        custom_input = TextInput(hint_text="Optional custom source note", multiline=False, font_size="14sp", size_hint_y=0.20)
        box.add_widget(custom_input)

        action_row = BoxLayout(size_hint_y=0.20, spacing=6)
        save_btn = Button(text="Save Custom", font_size="13sp", bold=True, background_normal="", background_color=(0.25, 0.55, 0.85, 1))
        save_btn.bind(on_press=lambda _: commit_income(custom_input.text))
        cancel_btn = Button(text="Cancel", font_size="13sp", size_hint_x=0.45, background_normal="", background_color=(0.45, 0.25, 0.25, 1))
        cancel_btn.bind(on_press=popup.dismiss)
        action_row.add_widget(save_btn)
        action_row.add_widget(cancel_btn)
        box.add_widget(action_row)

        popup.open()

    # ---------------- BUCKET & DAILY SUB-CATEGORY HANDLING ---------------- #
    def handle_bucket_tap(self, bucket_cfg):
        amt = eval_math_amount(self.amount_input.text)
        if amt is None:
            return

        if bucket_cfg["is_daily_master"]:
            self.open_daily_pool_popup(amt)
        else:
            self.record_expense(bucket_cfg["label"], bucket_cfg["bucket"], amt)

    def open_daily_pool_popup(self, amt):
        daily_bal = self.data["buckets"].get("Daily", 0.0)
        box = BoxLayout(orientation="vertical", padding=10, spacing=8)
        header = Label(
            text=f"[b]Spend Rs. {amt:,.0f} from Daily Pool[/b]\n[size=12sp](Available Daily Pool: Rs. {daily_bal:,.0f})[/size]",
            markup=True,
            size_hint_y=0.18,
            halign="center",
        )
        box.add_widget(header)

        grid = GridLayout(cols=3, spacing=6, size_hint_y=0.68)
        popup = Popup(title="Daily Pool Categories", content=box, size_hint=(0.92, 0.65))

        for sub_cat in DAILY_SUB_CATEGORIES:
            btn = Button(
                text=sub_cat["label"],
                font_size="12sp",
                bold=True,
                background_normal="",
                background_color=sub_cat["color"],
            )
            btn.bind(on_press=lambda _, sc=sub_cat: (popup.dismiss(), self.handle_daily_sub_tap(sc, amt)))
            grid.add_widget(btn)
        box.add_widget(grid)

        cancel_btn = Button(text="Cancel", size_hint_y=0.14, background_normal="", background_color=(0.45, 0.25, 0.25, 1))
        cancel_btn.bind(on_press=popup.dismiss)
        box.add_widget(cancel_btn)
        popup.open()

    def handle_daily_sub_tap(self, sub_cat, amt):
        if sub_cat["subs"]:
            box = BoxLayout(orientation="vertical", padding=10, spacing=8)
            box.add_widget(Label(text=f"{sub_cat['label']}: Rs. {amt:,.0f}\nSelect location:", size_hint_y=0.35, halign="center"))
            btn_row = BoxLayout(spacing=8, size_hint_y=0.40)
            popup = Popup(title=f"{sub_cat['label']} Location", content=box, size_hint=(0.85, 0.36))

            for loc in sub_cat["subs"]:
                b = Button(text=loc, font_size="14sp", bold=True, background_normal="", background_color=sub_cat["color"])
                b.bind(on_press=lambda _, l=loc: (self.record_expense(f"{sub_cat['label']} ({l})", "Daily", amt), popup.dismiss()))
                btn_row.add_widget(b)

            cancel_b = Button(text="Cancel", size_hint_y=0.25, background_normal="", background_color=(0.4, 0.25, 0.25, 1))
            cancel_b.bind(on_press=popup.dismiss)
            box.add_widget(btn_row)
            box.add_widget(cancel_b)
            popup.open()
        else:
            self.record_expense(sub_cat["label"], "Daily", amt)

    def record_expense(self, full_category_name, bucket_name, amt):
        self.data["buckets"][bucket_name] = round(self.data["buckets"].get(bucket_name, 0.0) - amt, 2)
        self.data["expenses"].append({
            "category": full_category_name,
            "bucket": bucket_name,
            "amount": amt,
            "date": datetime.now().strftime("%Y-%m-%d"),
            "time": datetime.now().strftime("%H:%M"),
        })
        self.amount_input.text = ""
        self.save_data()
        self.update_dashboard()

    def undo_last_transaction(self, instance):
        last_exp = self.data["expenses"][-1] if self.data["expenses"] else None
        last_inc = self.data["incomes"][-1] if self.data["incomes"] else None
        if not last_exp and not last_inc:
            return

        exp_ts = f"{last_exp['date']} {last_exp.get('time', '00:00')}" if last_exp else ""
        inc_ts = f"{last_inc['date']} {last_inc.get('time', '00:00')}" if last_inc else ""

        if inc_ts >= exp_ts and last_inc:
            removed = self.data["incomes"].pop()
            allocs = removed.get("allocations", {})
            for b_name, val in allocs.items():
                self.data["buckets"][b_name] = round(self.data["buckets"].get(b_name, 0.0) - val, 2)
        elif last_exp:
            removed = self.data["expenses"].pop()
            b_name = removed.get("bucket", "Daily")
            self.data["buckets"][b_name] = round(self.data["buckets"].get(b_name, 0.0) + removed["amount"], 2)

        self.save_data()
        self.update_dashboard()

    # ---------------- DASHBOARD & FILTERING ---------------- #
    def get_filtered_expenses(self, filter_mode=None):
        mode = filter_mode or self.active_filter
        now = datetime.now()
        today_str = now.strftime("%Y-%m-%d")
        filtered = []
        for item in self.data["expenses"]:
            d_str = item.get("date", today_str)
            try:
                dt = datetime.strptime(d_str, "%Y-%m-%d")
            except ValueError:
                continue
            if mode == "Daily" and d_str == today_str:
                filtered.append(item)
            elif mode == "Weekly":
                start_week = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
                if dt >= start_week:
                    filtered.append(item)
            elif mode == "Monthly" and dt.year == now.year and dt.month == now.month:
                filtered.append(item)
        return filtered

    def update_dashboard(self):
        self.current_date = datetime.now().strftime("%Y-%m-%d")
        buckets = self.data["buckets"]
        total_balance = sum(buckets.values())

        self.balance_label.text = f"Total Balance: Rs. {total_balance:,.0f}"
        self.balance_label.color = (0.20, 0.90, 0.50, 1) if total_balance >= 0 else WARNING_RED

        today_str = self.current_date
        today_total = sum(e["amount"] for e in self.data["expenses"] if e.get("date") == today_str)
        filtered_total = sum(e["amount"] for e in self.get_filtered_expenses())
        limit = self.data["daily_limit"]

        if self.active_filter == "Daily":
            self.filtered_spend_label.text = f"Today's Spend: Rs. {today_total:,.0f} / Limit: Rs. {limit:,.0f}"
        else:
            self.filtered_spend_label.text = f"{self.active_filter} Spend: Rs. {filtered_total:,.0f} (Today: Rs. {today_total:,.0f})"

        ratio = today_total / limit if limit > 0 else 1
        if ratio < 0.75:
            self.filtered_spend_label.color = (0.40, 0.90, 0.60, 1)
        elif ratio <= 1.0:
            self.filtered_spend_label.color = (1.0, 0.65, 0.20, 1)
        else:
            self.filtered_spend_label.color = WARNING_RED

        # Update each of the 6 bucket buttons + turn RED automatically if overspent (< 0)
        for b_name, (btn, cfg) in self.bucket_buttons.items():
            b_bal = buckets.get(b_name, 0.0)
            is_over = b_bal < 0
            btn.background_color = WARNING_RED if is_over else cfg["color"]
            status_tag = "OVER LIMIT! " if is_over else ""
            btn.text = f"[b]{cfg['label']}[/b]\n[size=13sp]{status_tag}Rs. {b_bal:,.0f}[/size]"

        self.date_status_label.text = f"{self.current_date} | View: {self.active_filter} | Reserve (5%): Rs. {buckets.get('Reserve', 0.0):,.0f}"

    # ---------------- FIXED SUMMARY POPUP ---------------- #
    def show_summary_popup(self, instance):
        main_box = BoxLayout(orientation="vertical", padding=10, spacing=8)

        tab_row = BoxLayout(size_hint_y=0.11, spacing=6)
        header_lbl = Label(text="", markup=True, font_size="14sp", size_hint_y=0.14, halign="center", valign="middle")

        scroll = ScrollView(size_hint_y=0.62)
        list_box = BoxLayout(orientation="vertical", spacing=6, size_hint_y=None)
        list_box.bind(minimum_height=list_box.setter("height"))
        scroll.add_widget(list_box)

        tab_btns = {}

        def render_report(period):
            for p_name, b in tab_btns.items():
                b.background_color = (0.25, 0.55, 0.9, 1) if p_name == period else (0.2, 0.22, 0.26, 1)

            items = self.get_filtered_expenses(period)
            total_spent = sum(e["amount"] for e in items)
            header_lbl.text = f"[b]{period.upper()} SPEND REPORT[/b]\nTotal Spent: [b][color=ff6666]Rs. {total_spent:,.0f}[/color][/b] ({len(items)} entries)"

            list_box.clear_widgets()
            if not items:
                list_box.add_widget(Label(text=f"No expenses recorded for {period}.", size_hint_y=None, height=40, font_size="13sp"))
                return

            cat_totals = {}
            for e in items:
                c = e["category"]
                cat_totals[c] = cat_totals.get(c, 0.0) + e["amount"]

            for cat, amt in sorted(cat_totals.items(), key=lambda x: x[1], reverse=True):
                pct = (amt / total_spent * 100) if total_spent > 0 else 0
                row = BoxLayout(size_hint_y=None, height=34, padding=[6, 2])
                lbl = Label(
                    text=f"• [b]{cat}[/b]: Rs. {amt:,.0f} ({pct:.1f}%)",
                    markup=True,
                    font_size="13sp",
                    halign="left",
                    valign="middle",
                )
                lbl.bind(width=lambda inst, val: setattr(inst, "text_size", (val - 10, None)))
                row.add_widget(lbl)
                list_box.add_widget(row)

        for p_name in ["Daily", "Weekly", "Monthly"]:
            tb = Button(text=p_name, font_size="12sp", bold=True, background_normal="")
            tb.bind(on_press=lambda _, p=p_name: render_report(p))
            tab_btns[p_name] = tb
            tab_row.add_widget(tb)

        main_box.add_widget(tab_row)
        main_box.add_widget(header_lbl)
        main_box.add_widget(scroll)

        close_btn = Button(text="Close", size_hint_y=0.13, background_normal="", background_color=(0.3, 0.35, 0.45, 1))
        popup = Popup(title="Expense Summary", content=main_box, size_hint=(0.92, 0.80))
        close_btn.bind(on_press=popup.dismiss)
        main_box.add_widget(close_btn)

        render_report(self.active_filter)
        popup.open()

    # ---------------- VIRTUAL BUCKETS & INCOME LOG POPUP ---------------- #
    def show_income_and_buckets_popup(self, instance):
        buckets = self.data["buckets"]
        now = datetime.now()
        m_inc = sum(i["amount"] for i in self.data["incomes"] if i.get("date", "").startswith(now.strftime("%Y-%m")))
        m_exp = sum(e["amount"] for e in self.data["expenses"] if e.get("date", "").startswith(now.strftime("%Y-%m")))

        lines = [
            "[b]=== VIRTUAL ENVELOPE BALANCES ===[/b]",
            f"• Daily Pool (50%):   [b]Rs. {buckets.get('Daily', 0):,.0f}[/b]",
            f"• EduCation (10%):    [b]Rs. {buckets.get('EduCation', 0):,.0f}[/b]",
            f"• InveStment (10%):   [b]Rs. {buckets.get('InveStment', 0):,.0f}[/b]",
            f"• EmeRgency (10%):    [b]Rs. {buckets.get('EmeRgency', 0):,.0f}[/b]",
            f"• EnjoY (10%):        [b]Rs. {buckets.get('EnjoY', 0):,.0f}[/b]",
            f"• Charity (5%):       [b]Rs. {buckets.get('Charity', 0):,.0f}[/b]",
            f"• Reserve (5%):       [b]Rs. {buckets.get('Reserve', 0):,.0f}[/b]",
            "--------------------------------------",
            f"This Month In: Rs. {m_inc:,.0f} | Out: Rs. {m_exp:,.0f}",
            "--------------------------------------",
            "[b]Income History:[/b]",
        ]

        main_box = BoxLayout(orientation="vertical", padding=10, spacing=8)
        top_lbl = Label(text="\n".join(lines), markup=True, font_size="13sp", size_hint_y=0.52, halign="left", valign="top")
        top_lbl.bind(width=lambda inst, val: setattr(inst, "text_size", (val - 10, None)))
        main_box.add_widget(top_lbl)

        scroll = ScrollView(size_hint_y=0.36)
        entries_box = BoxLayout(orientation="vertical", spacing=5, size_hint_y=None)
        entries_box.bind(minimum_height=entries_box.setter("height"))

        popup = Popup(title="Virtual Buckets & Income Log", content=main_box, size_hint=(0.92, 0.85))

        def del_income(idx):
            if 0 <= idx < len(self.data["incomes"]):
                removed = self.data["incomes"].pop(idx)
                for b_name, val in removed.get("allocations", {}).items():
                    self.data["buckets"][b_name] = round(self.data["buckets"].get(b_name, 0.0) - val, 2)
                self.save_data()
                self.update_dashboard()
                popup.dismiss()
                self.show_income_and_buckets_popup(None)

        if not self.data["incomes"]:
            entries_box.add_widget(Label(text="No income recorded yet.", size_hint_y=None, height=35, font_size="12sp"))
        else:
            for idx in range(len(self.data["incomes"]) - 1, -1, -1):
                item = self.data["incomes"][idx]
                row = BoxLayout(size_hint_y=None, height=38, spacing=6)
                lbl = Label(
                    text=f"[b][{item.get('source', 'General')}][/b] +Rs.{item['amount']:,.0f} ({item.get('date', '')})",
                    markup=True,
                    font_size="12sp",
                    halign="left",
                    valign="middle",
                    size_hint_x=0.80,
                )
                lbl.bind(width=lambda inst, val: setattr(inst, "text_size", (val - 6, None)))
                d_btn = Button(text="Del", font_size="11sp", size_hint_x=0.20, background_normal="", background_color=(0.75, 0.25, 0.25, 1))
                d_btn.bind(on_press=lambda _, i=idx: del_income(i))
                row.add_widget(lbl)
                row.add_widget(d_btn)
                entries_box.add_widget(row)

        scroll.add_widget(entries_box)
        main_box.add_widget(scroll)

        close_btn = Button(text="Close", size_hint_y=0.12, background_normal="", background_color=(0.3, 0.35, 0.45, 1))
        close_btn.bind(on_press=popup.dismiss)
        main_box.add_widget(close_btn)
        popup.open()

    # ---------------- FIXED SET DAILY EXPENSE LIMIT POPUP ---------------- #
    def show_limit_popup(self, instance):
        box = BoxLayout(orientation="vertical", padding=12, spacing=10)
        lbl = Label(
            text=f"Current Daily Limit: Rs. {self.data.get('daily_limit', 1500):,.0f}\nEnter new limit (Rs.):",
            size_hint_y=0.32,
            halign="center",
        )
        inp = TextInput(
            text="",
            hint_text=str(int(self.data.get("daily_limit", 1500))),
            input_filter="float",
            multiline=False,
            font_size="18sp",
            size_hint_y=0.34,
        )
        btn_row = BoxLayout(size_hint_y=0.34, spacing=8)
        save_btn = Button(text="Save Limit", font_size="14sp", bold=True, background_normal="", background_color=(0.20, 0.70, 0.40, 1))
        cancel_btn = Button(text="Cancel", font_size="14sp", background_normal="", background_color=(0.45, 0.25, 0.25, 1))

        btn_row.add_widget(save_btn)
        btn_row.add_widget(cancel_btn)
        box.add_widget(lbl)
        box.add_widget(inp)
        box.add_widget(btn_row)

        popup = Popup(title="Set Daily Expense Limit", content=box, size_hint=(0.88, 0.44))

        def save_lim(*args):
            raw_val = inp.text.strip()
            if not raw_val:
                return
            try:
                val = float(raw_val)
                if val > 0:
                    self.data["daily_limit"] = round(val, 2)
                    self.save_data()
                    self.update_dashboard()
                    popup.dismiss()
            except ValueError:
                pass

        save_btn.bind(on_release=save_lim)
        inp.bind(on_text_validate=save_lim)
        cancel_btn.bind(on_release=popup.dismiss)
        popup.open()


if __name__ == "__main__":
    ExpenseTrackerApp().run()