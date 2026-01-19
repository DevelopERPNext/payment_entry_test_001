app_name = "payment_entry_test_001"
app_title = "Payment Entry Test 001"
app_publisher = "khattab@info.com"
app_description = "Payment Entry Test 001"
app_email = "khattab@info.com"
app_license = "mit"
# required_apps = []

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/payment_entry_test_001/css/payment_entry_test_001.css"
# app_include_js = "/assets/payment_entry_test_001/js/payment_entry_test_001.js"

# include js, css files in header of web template
# web_include_css = "/assets/payment_entry_test_001/css/payment_entry_test_001.css"
# web_include_js = "/assets/payment_entry_test_001/js/payment_entry_test_001.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "payment_entry_test_001/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "payment_entry_test_001/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "payment_entry_test_001.utils.jinja_methods",
# 	"filters": "payment_entry_test_001.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "payment_entry_test_001.install.before_install"
# after_install = "payment_entry_test_001.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "payment_entry_test_001.uninstall.before_uninstall"
# after_uninstall = "payment_entry_test_001.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "payment_entry_test_001.utils.before_app_install"
# after_app_install = "payment_entry_test_001.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "payment_entry_test_001.utils.before_app_uninstall"
# after_app_uninstall = "payment_entry_test_001.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "payment_entry_test_001.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"payment_entry_test_001.tasks.all"
# 	],
# 	"daily": [
# 		"payment_entry_test_001.tasks.daily"
# 	],
# 	"hourly": [
# 		"payment_entry_test_001.tasks.hourly"
# 	],
# 	"weekly": [
# 		"payment_entry_test_001.tasks.weekly"
# 	],
# 	"monthly": [
# 		"payment_entry_test_001.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "payment_entry_test_001.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "payment_entry_test_001.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "payment_entry_test_001.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["payment_entry_test_001.utils.before_request"]
# after_request = ["payment_entry_test_001.utils.after_request"]

# Job Events
# ----------
# before_job = ["payment_entry_test_001.utils.before_job"]
# after_job = ["payment_entry_test_001.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"payment_entry_test_001.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }




# ================================  Adding =====================================


app_include_css = "/assets/payment_entry_test_001/css/font_style.css"


# override_doctype_class = {
#     "Work Order": "payment_entry_test_001.overrides.work_order.CustomWorkOrder",
# }


override_doctype_class = {
    "Serial and Batch Bundle": "payment_entry_test_001.overrides.serial_batch_bundle.CustomSerialandBatchBundle"
}


doc_events = {
    "Sales Invoice": {
        # "validate": [
        "on_submit": [
            # "payment_entry_test_001.payment_entry_test_001.payment_entry_py.create_payment_entry_from_sales_invoice",
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.create_payment_entry_from_sales_invoice_duplicate_3_cash_only",
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.create_payment_entry_from_sales_invoice_cash_is_return_duplicate_4_cash_only",
            # "payment_entry_test_001.payment_entry_test_001.payment_entry_py.create_print_msg",
        ],
        "validate": [
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.update_expense_account_on_return_sales",
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.select_sales_transactions_account_on_sales_invoice",
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.select_income_account_on_return_sales_for_table_items",
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.select_sales_transactions_account_on_sales_invoice_is_return",
            # "payment_entry_test_001.payment_entry_test_001.payment_entry_py.create_print_msg",
        ],
        "before_insert": [
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.auto_assign_naming_series_for_sales_invoices",
        ],
        # "before_save": [
        #     "payment_entry_test_001.payment_entry_test_001.payment_entry_py.auto_assign_naming_series_for_sales_invoices",
        # ],
    },
    "Purchase Invoice": {
        "validate": [
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.update_expense_account_on_return_purchase",
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.select_account_purchase_invoice_for_table_items_aa",
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.select_expense_account_on_return_purchase_for_table_items",
            # "payment_entry_test_001.payment_entry_test_001.payment_entry_py.select_account_purchase_invoice_for_table_items",
            # "payment_entry_test_001.payment_entry_test_001.payment_entry_py.get_all_child_table_values",
        ],
    },
    # "payment_entry_test_0002": {
    #     "validate": [
    #         "payment_entry_test_001.payment_entry_test_001.payment_entry_py.get_all_child_table_values",
    #     ],
    # },
    "Stock Entry": {
        "before_validate": [
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.before_validate_stock_entry",
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.prepare_batch_items_for_negative_stock"
        ],
        "before_save": [
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.validate_and_allow_negative_stock",
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.auto_create_bundles_on_save"
        ],
        "validate": [
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.validate_and_allow_negative_stock",
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.skip_serial_batch_for_negative_stock"
        ],
        "before_submit": [
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.validate_and_allow_negative_stock",
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.skip_serial_batch_for_negative_stock",
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.create_dummy_batch_for_negative_stock"
        ],
        "on_submit": [
            "payment_entry_test_001.payment_entry_test_001.payment_entry_py.validate_and_allow_negative_stock"
        ]
    },
}


doctype_js = {
    # "Sales Invoice": "public/js/payment_entry_js.js",
    # "Sales Order": "public/js/payment_entry_js.js",
    "Sales Invoice": ["public/js/payment_entry_js.js", "public/js/branch_warehouse.js"],
    "Sales Order": ["public/js/payment_entry_js.js", "public/js/branch_warehouse.js"],
    "Purchase Receipt": "public/js/payment_entry_js.js",
    "Journal Entry": "public/js/payment_entry_js.js",
    "Mode of Payment": "public/js/payment_entry_js.js",
    "Purchase Invoice": "public/js/payment_entry_js.js",
    "Material Request": "public/js/payment_entry_js.js",
    "Quotation": "public/js/payment_entry_js.js",
    "Delivery Note": "public/js/payment_entry_js.js",
    "Stock Entry": "public/js/payment_entry_js.js",
}


doctype_list_js = {
    "Sales Invoice": "public/js/payment_entry_js.js",
}

# Payment Entry Test 001
# payment_entry_test_001

fixtures = [{"dt": "Custom Field", "filters": [["module", "=", "Payment Entry Test 001"]]}]