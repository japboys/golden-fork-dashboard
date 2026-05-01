# ============================================================
# MIS 380 - Team Project: Section 8
# Golden Fork Bistro - Restaurant Financial Management System
# Flask Web Dashboard  (2-page structure with charts)
# ============================================================

from flask import Flask, render_template, request
import sqlite3
import json
import os

app = Flask(__name__)

# Path to the SQLite database file
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'golden_fork.db')


# ── Helper functions ────────────────────────────────────────

def run_query(sql):
    """Execute a SQL query and return (column_names, rows)."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(sql)
    columns = [d[0] for d in cursor.description]
    rows = cursor.fetchall()
    conn.close()
    return columns, rows


def scalar_query(sql):
    """Execute a SQL query and return a single scalar value."""
    conn = sqlite3.connect(DB_PATH)
    result = conn.execute(sql).fetchone()[0]
    conn.close()
    return result or 0


# ── Report definitions ───────────────────────────────────────
# Each report has:
#   table_sql  : SQL shown in the results table
#   chart_sql  : SQL that produces (label, value) pairs for the chart
#   chart_type : 'bar', 'pie', or 'doughnut'
#   chart_title: title displayed above the chart
#   chart_color: main bar color (None for multi-color pie/doughnut)

REPORTS = {
    "Report 1: Vendor Payment Summary": {
        "table_sql": """
            SELECT v.VendorName, SUM(p.PaymentAmount) AS TotalPaid
            FROM Vendor v
            JOIN VendorInvoice vi ON v.VendorID = vi.VendorID
            JOIN Payment p ON vi.VendorInvoiceID = p.VendorInvoiceID
            GROUP BY v.VendorName
        """,
        "chart_sql": """
            SELECT v.VendorName, SUM(p.PaymentAmount)
            FROM Vendor v
            JOIN VendorInvoice vi ON v.VendorID = vi.VendorID
            JOIN Payment p ON vi.VendorInvoiceID = p.VendorInvoiceID
            GROUP BY v.VendorName
        """,
        "chart_type":  "bar",
        "chart_title": "Total Amount Paid per Vendor ($)",
        "chart_color": "#c9a84c",
    },
    "Report 2: Average Vendor Invoice Amount": {
        "table_sql": """
            SELECT v.VendorName, ROUND(AVG(vi.InvoiceAmount), 2) AS AvgInvoiceAmount
            FROM Vendor v
            JOIN VendorInvoice vi ON v.VendorID = vi.VendorID
            GROUP BY v.VendorName
        """,
        "chart_sql": """
            SELECT v.VendorName, ROUND(AVG(vi.InvoiceAmount), 2)
            FROM Vendor v
            JOIN VendorInvoice vi ON v.VendorID = vi.VendorID
            GROUP BY v.VendorName
        """,
        "chart_type":  "bar",
        "chart_title": "Average Invoice Amount per Vendor ($)",
        "chart_color": "#5b8dd9",
    },
    "Report 3: Purchase Order Report": {
        "table_sql": """
            SELECT po.PurchaseOrderID, v.VendorName, i.ItemName,
                   po.Quantity, po.OrderStatus
            FROM PurchaseOrder po
            JOIN Vendor v ON po.VendorID = v.VendorID
            JOIN Item i   ON po.ItemID   = i.ItemID
        """,
        # Chart groups orders by status (Pending / Received / Cancelled)
        "chart_sql": """
            SELECT OrderStatus, COUNT(*) AS Count
            FROM PurchaseOrder
            GROUP BY OrderStatus
        """,
        "chart_type":  "pie",
        "chart_title": "Purchase Orders by Status",
        "chart_color": None,
    },
    "Report 4: Employee and Department Report": {
        "table_sql": """
            SELECT e.EmployeeID, e.FirstName, e.LastName, d.DepartmentName
            FROM Employee e
            JOIN Department d ON e.DepartmentID = d.DepartmentID
        """,
        # Chart shows how many employees are in each department
        "chart_sql": """
            SELECT d.DepartmentName, COUNT(e.EmployeeID) AS EmployeeCount
            FROM Department d
            JOIN Employee e ON d.DepartmentID = e.DepartmentID
            GROUP BY d.DepartmentName
            ORDER BY EmployeeCount DESC
        """,
        "chart_type":  "bar",
        "chart_title": "Number of Employees per Department",
        "chart_color": "#4caf7d",
    },
    "Report 5: Payroll Report for Operational Departments": {
        "table_sql": """
            SELECT p.PayrollID, e.FirstName, e.LastName,
                   d.DepartmentName, p.GrossPay, p.NetPay
            FROM Payroll p
            JOIN Employee e ON p.EmployeeID = e.EmployeeID
            JOIN Department d ON e.DepartmentID = d.DepartmentID
            WHERE d.DepartmentName = 'Kitchen'
               OR d.DepartmentName = 'Bakery'
               OR d.DepartmentName = 'Catering'
        """,
        # Chart shows gross pay per employee
        "chart_sql": """
            SELECT e.FirstName || ' ' || e.LastName AS EmployeeName, p.GrossPay
            FROM Payroll p
            JOIN Employee e ON p.EmployeeID = e.EmployeeID
            JOIN Department d ON e.DepartmentID = d.DepartmentID
            WHERE d.DepartmentName = 'Kitchen'
               OR d.DepartmentName = 'Bakery'
               OR d.DepartmentName = 'Catering'
        """,
        "chart_type":  "bar",
        "chart_title": "Gross Pay by Employee – Operational Departments ($)",
        "chart_color": "#e57373",
    },
    "Report 6: Payment Method Report (Card and Cash)": {
        "table_sql": """
            SELECT PaymentID, PaymentDate, PaymentAmount, PaymentMethod
            FROM Payment
            WHERE PaymentMethod = 'Card'
               OR PaymentMethod = 'Cash'
        """,
        # Chart shows count per payment method
        "chart_sql": """
            SELECT PaymentMethod, COUNT(*) AS Count
            FROM Payment
            WHERE PaymentMethod = 'Card' OR PaymentMethod = 'Cash'
            GROUP BY PaymentMethod
        """,
        "chart_type":  "doughnut",
        "chart_title": "Payment Breakdown: Card vs Cash",
        "chart_color": None,
    },

    # ── Reports 7–10 (added for Section 8 expansion) ────────────

    "Report 7: Customer Purchase Activity": {
        # Section 6 Query 15 – customers who have made at least one purchase
        # Uses EXISTS subquery to confirm a matching SalesTransaction exists
        "table_sql": """
            SELECT c.CustomerID, c.CustomerFirstName, c.CustomerLastName, c.Email
            FROM Customer c
            WHERE EXISTS (
                SELECT ci.CustomerInvoiceID
                FROM CustomerInvoice ci
                JOIN SalesTransaction st
                  ON ci.CustomerInvoiceID = st.CustomerInvoiceID
                WHERE ci.CustomerID = c.CustomerID
            )
        """,
        # Chart: total invoice amount per active customer
        "chart_sql": """
            SELECT c.CustomerFirstName || ' ' || c.CustomerLastName,
                   SUM(ci.TotalAmount)
            FROM Customer c
            JOIN CustomerInvoice ci ON c.CustomerID = ci.CustomerID
            GROUP BY c.CustomerID
        """,
        "chart_type":  "bar",
        "chart_title": "Total Invoice Amount per Customer ($)",
        "chart_color": "#ab7cd4",
    },

    "Report 8: Department Sales Summary": {
        # Connects SalesTransaction → Employee → Department
        # to show which departments are generating the most total sales
        "table_sql": """
            SELECT d.DepartmentName, SUM(st.TransactionAmount) AS TotalSales
            FROM SalesTransaction st
            JOIN Employee e ON st.EmployeeID = e.EmployeeID
            JOIN Department d ON e.DepartmentID = d.DepartmentID
            GROUP BY d.DepartmentName
        """,
        # Chart: total sales amount per department
        "chart_sql": """
            SELECT d.DepartmentName, SUM(st.TransactionAmount)
            FROM SalesTransaction st
            JOIN Employee e ON st.EmployeeID = e.EmployeeID
            JOIN Department d ON e.DepartmentID = d.DepartmentID
            GROUP BY d.DepartmentName
        """,
        "chart_type":  "bar",
        "chart_title": "Total Sales by Department ($)",
        "chart_color": "#5b8dd9",
    },

    "Report 9: Revenue, Cost, Payroll, and Profit Summary": {
        # Special report: does NOT use a single table_sql.
        # Instead, three separate scalar queries retrieve each financial total.
        # Estimated Profit is then calculated in Python (not in SQL):
        #   Profit = Revenue - Vendor Cost - Payroll
        "special": "profit_summary",

        # Revenue: total sales amount from all transactions
        "revenue_sql": "SELECT SUM(TransactionAmount) FROM SalesTransaction",

        # Cost: total amount billed by vendors across all invoices
        "cost_sql":    "SELECT SUM(InvoiceAmount) FROM VendorInvoice",

        # Payroll: total net pay disbursed to all employees
        "payroll_sql": "SELECT SUM(NetPay) FROM Payroll",
    },

    "Report 10: Item Order Quantity Summary": {
        # Connects PurchaseOrder → Item to show total quantity ordered per item
        # Helps managers identify which items are ordered most frequently
        "table_sql": """
            SELECT i.ItemName, SUM(po.Quantity) AS TotalOrdered
            FROM PurchaseOrder po
            JOIN Item i ON po.ItemID = i.ItemID
            GROUP BY i.ItemName
        """,
        # Chart: total quantity ordered per item
        "chart_sql": """
            SELECT i.ItemName, SUM(po.Quantity)
            FROM PurchaseOrder po
            JOIN Item i ON po.ItemID = i.ItemID
            GROUP BY i.ItemName
        """,
        "chart_type":  "bar",
        "chart_title": "Total Quantity Ordered per Item",
        "chart_color": "#c9a84c",
    },
}


# ── Route: Page 1 – Overview Dashboard ──────────────────────

@app.route('/')
def index():
    # ── KPI cards ──────────────────────────────────────────
    kpis = {
        "employees":     scalar_query("SELECT COUNT(*) FROM Employee"),
        "vendors":       scalar_query("SELECT COUNT(*) FROM Vendor"),
        "total_paid":    round(scalar_query(
                             "SELECT COALESCE(SUM(PaymentAmount),0) FROM Payment"), 2),
        "pending_orders": scalar_query(
                             "SELECT COUNT(*) FROM PurchaseOrder WHERE OrderStatus='Pending'"),
    }

    # ── Chart 1: Vendor payments (bar) ─────────────────────
    _, rows = run_query("""
        SELECT v.VendorName, ROUND(SUM(p.PaymentAmount), 2)
        FROM Vendor v
        JOIN VendorInvoice vi ON v.VendorID = vi.VendorID
        JOIN Payment p ON vi.VendorInvoiceID = p.VendorInvoiceID
        GROUP BY v.VendorName
    """)
    vendor_chart = {"labels": [r[0] for r in rows], "values": [r[1] for r in rows]}

    # ── Chart 2: Payment methods (doughnut) ────────────────
    _, rows = run_query(
        "SELECT PaymentMethod, COUNT(*) FROM Payment GROUP BY PaymentMethod"
    )
    method_chart = {"labels": [r[0] for r in rows], "values": [r[1] for r in rows]}

    # ── Chart 3: Employees by department (horizontal bar) ──
    _, rows = run_query("""
        SELECT d.DepartmentName, COUNT(e.EmployeeID)
        FROM Department d
        JOIN Employee e ON d.DepartmentID = e.DepartmentID
        GROUP BY d.DepartmentName
        ORDER BY COUNT(e.EmployeeID) DESC
    """)
    dept_chart = {"labels": [r[0] for r in rows], "values": [r[1] for r in rows]}

    # ── Chart 4: Purchase order status (pie) ───────────────
    _, rows = run_query(
        "SELECT OrderStatus, COUNT(*) FROM PurchaseOrder GROUP BY OrderStatus"
    )
    po_chart = {"labels": [r[0] for r in rows], "values": [r[1] for r in rows]}

    return render_template("index.html",
        reports=list(REPORTS.keys()),
        kpis=kpis,
        vendor_chart=json.dumps(vendor_chart),
        method_chart=json.dumps(method_chart),
        dept_chart=json.dumps(dept_chart),
        po_chart=json.dumps(po_chart),
    )


# ── Route: Page 2 – Report Results ──────────────────────────

@app.route("/result", methods=["POST"])
def result():
    report_name = request.form.get("report")

    if report_name not in REPORTS:
        return "Invalid report selection.", 400

    report = REPORTS[report_name]

    # ── Special case: Revenue / Cost / Payroll / Profit Summary ──
    if report.get("special") == "profit_summary":

        # Step 1: Retrieve each financial total from the database
        revenue = round(scalar_query(report["revenue_sql"]), 2)
        cost    = round(scalar_query(report["cost_sql"]),    2)
        payroll = round(scalar_query(report["payroll_sql"]), 2)

        # Step 2: Calculate Estimated Profit in Python
        #         Profit = Revenue - Vendor Cost - Payroll
        profit = round(revenue - cost - payroll, 2)

        # Step 3: Build a summary table (Metric | Amount)
        columns = ["Metric", "Amount ($)"]
        rows = [
            ("Total Revenue",     f"{revenue:,.2f}"),
            ("Total Vendor Cost", f"{cost:,.2f}"),
            ("Total Payroll",     f"{payroll:,.2f}"),
            ("Estimated Profit",  f"{profit:,.2f}"),
        ]

        # Step 4: Bar chart comparing the three input values
        # (Profit is shown separately as a KPI highlight, not in the chart)
        chart_data = {
            "labels": ["Revenue", "Vendor Cost", "Payroll"],
            "values": [revenue, cost, payroll],
            "type":   "bar",
            "title":  "Revenue vs Vendor Cost vs Payroll ($)",
            "color":  None,   # None triggers multi-color bars in result.html
        }

        # Step 5: Pass profit_data so result.html can display the KPI highlight
        profit_data = {
            "revenue": revenue,
            "cost":    cost,
            "payroll": payroll,
            "profit":  profit,
        }

        return render_template("result.html",
            report_name=report_name,
            columns=columns,
            rows=rows,
            chart_data=json.dumps(chart_data),
            profit_data=profit_data,
        )

    # ── Standard reports (1–8, 10) ────────────────────────────────

    # Run the table query
    columns, rows = run_query(report["table_sql"])

    # Run the chart query
    _, chart_rows = run_query(report["chart_sql"])

    chart_data = {
        "labels": [str(r[0]) for r in chart_rows],
        "values": [float(r[1]) if r[1] is not None else 0 for r in chart_rows],
        "type":   report["chart_type"],
        "title":  report["chart_title"],
        "color":  report["chart_color"],
    }

    return render_template("result.html",
        report_name=report_name,
        columns=columns,
        rows=rows,
        chart_data=json.dumps(chart_data),
        profit_data=None,
    )


if __name__ == "__main__":
    app.run(debug=False)
