# Copyright (c) 2024, Mahmoud Khattab
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe import _

from frappe.utils import nowdate


import json
from frappe.utils import flt

from frappe.exceptions import ValidationError


from erpnext.accounts.party import get_party_account
from erpnext.accounts.utils import get_account_currency






@frappe.whitelist()
def create_print_msg(doc, method=None):
    frappe.msgprint(str("Payment Entry Test 001 has been created."), alert=True)
    # doc.reload()

    # sales_invoice = doc
    #
    # if sales_invoice.mode_of_payment_a_001 == "نقداً":
    #     mode_of_payment_doc = frappe.get_value("Company", sales_invoice.company, "default_cash_account")
    #     mode_of_payment_doc_C = frappe.db.get_single_value(
    #         "payment_entry_test_0002",
    #         "default_cash_account_payment_a_001"
    #     )
    #
    #     frappe.msgprint(str(mode_of_payment_doc))
    #     frappe.msgprint(str(mode_of_payment_doc_C))


@frappe.whitelist()
def create_payment_entry_from_sales_invoice(doc, method=None):
    """
        create payment entry from sales invoice

        """

    try:
        # if isinstance(doc, str):
        #     sales_invoice = frappe.get_doc("Sales Invoice", doc)

        sales_invoice = doc

        # frappe.msgprint(str(sales_invoice))

        if not sales_invoice.mode_of_payment_a_001:
            pass
        else:
            # Create Payment Entry
            payment_entry = frappe.new_doc("Payment Entry")
            payment_entry.payment_type = "Receive"
            payment_entry.party_type = "Customer"
            payment_entry.party = sales_invoice.customer
            payment_entry.posting_date = nowdate()
            payment_entry.company = sales_invoice.company
            payment_entry.mode_of_payment = sales_invoice.mode_of_payment_a_001
            payment_entry.paid_amount = sales_invoice.outstanding_amount
            payment_entry.received_amount = sales_invoice.outstanding_amount
            payment_entry.reference_no = sales_invoice.name
            payment_entry.reference_date = sales_invoice.posting_date

            if sales_invoice.currency != sales_invoice.company_currency:
                exchange_rate = frappe.get_value('Currency Exchange', {
                    'from_currency': sales_invoice.currency,
                    'to_currency': sales_invoice.company_currency,
                    'transaction_date': sales_invoice.posting_date
                }, 'exchange_rate')

                if not exchange_rate:
                    frappe.throw(
                        f"Exchange rate not found for {sales_invoice.currency} to {sales_invoice.company_currency}.")

                payment_entry.target_exchange_rate = exchange_rate
            else:
                payment_entry.target_exchange_rate = 1

            bank_account = frappe.get_value("Company", doc.company,
                                            "default_receivable_account")

            if not bank_account:
                frappe.throw("Bank Account is not set for the company.")

            if sales_invoice.mode_of_payment_a_001 == "نقداً":
                # mode_of_payment_doc = frappe.get_value("Company", sales_invoice.company, "default_cash_account")

                mode_of_payment_doc = frappe.db.get_single_value(
                    "payment_entry_test_0002",
                    "default_cash_account_payment_a_001"
                )

            else:
                # mode_of_payment_doc = frappe.get_doc('Mode of Payment Account',
                #                                      {'parent': sales_invoice.mode_of_payment_a_001})

                mode_of_payment_doc = frappe.db.get_single_value(
                    "payment_entry_test_0002",
                    "default_visa_account_payment_a_001"
                )

            payment_entry.paid_to = mode_of_payment_doc
            payment_entry.paid_to_account_currency = sales_invoice.company_currency


            # Add the reference to the Sales Invoice
            payment_entry.append("references", {
                "reference_doctype": "Sales Invoice",
                "reference_name": sales_invoice,
                "total_amount": sales_invoice.grand_total,
                "outstanding_amount": sales_invoice.outstanding_amount,
                "allocated_amount": sales_invoice.outstanding_amount
            })

            # Save and Submit the Payment Entry
            payment_entry.insert(ignore_permissions=True)
            payment_entry.submit()

            # Link the Payment Entry
            if "payments" in sales_invoice.meta.get_table_fields():
                sales_invoice.append("payments", {
                    "payment_entry": payment_entry.name,
                    "amount": sales_invoice.outstanding_amount
                })
                sales_invoice.save()

            frappe.msgprint(
                f"Payment Entry {payment_entry.name} has been created and linked to Sales Invoice {sales_invoice}.",
                alert=True
            )

            return payment_entry.name

            sales_invoice.reload()

    except Exception as e:
        frappe.log_error(message=frappe.get_traceback(), title="Payment Entry Creation Error")
        frappe.throw(f"Error creating Payment Entry: {str(e)}")








#  ==============================================================




# -------- START Purchase Receipt Doctype that opens a dialog to add batch numbers manually or via CSV  ---------



@frappe.whitelist()
def save_batch_details(batch_details, item_code, warehouse, purchase_receipt):
    import json

    batch_details = json.loads(batch_details)
    purchase_receipt_doc = frappe.get_doc("Purchase Receipt", purchase_receipt)

    # item_qty = next((item.qty for item in purchase_receipt_doc.items if item.item_code == item_code), None)
    item_qty = next((item.stock_qty for item in purchase_receipt_doc.items if item.item_code == item_code), None)
    if item_qty is None:
        frappe.throw(f"Item {item_code} not found in the Purchase Receipt.")

    total_batch_qty = sum([float(detail.get("quantity", 0)) for detail in batch_details])
    if total_batch_qty != item_qty:
        frappe.throw(f"Total batch quantity ({total_batch_qty}) does not match item quantity ({item_qty}) for item {item_code} in Purchase Receipt {purchase_receipt}.")

    for detail in batch_details:
        batch_no = detail.get("batch_no")
        quantity = detail.get("quantity")

        if batch_no and quantity:
            if not frappe.db.exists("Batch", batch_no):
                batch = frappe.get_doc({
                    "doctype": "Batch",
                    "batch_id": batch_no,
                    "item": item_code,
                    "warehouse": warehouse
                })
                batch.insert()
            else:
                batch = frappe.get_doc("Batch", batch_no)

            batch.batch_qty = (batch.batch_qty or 0) + float(quantity)
            batch.save()

    bundle_doc = frappe.get_doc({
        "doctype": "Serial and Batch Bundle",
        "item_code": item_code,
        "warehouse": warehouse,
        "type_of_transaction": "Inward",
        "voucher_type": "Purchase Receipt",
        "voucher_no": purchase_receipt,
        "entries": []
    })

    for detail in batch_details:
        batch_no = detail.get("batch_no")
        quantity = detail.get("quantity")
        if batch_no and quantity:
            bundle_doc.append("entries", {
                "batch_no": batch_no,
                "qty": quantity
            })

    bundle_doc.title = f"{item_code} - {purchase_receipt}"

    bundle_total_qty = sum([entry.get("qty", 0) for entry in bundle_doc.entries])
    if bundle_total_qty != item_qty:
        frappe.throw(f"Total quantity in the bundle ({bundle_total_qty}) does not match the item quantity ({item_qty}) in the Purchase Receipt.")

    bundle_doc.insert(ignore_permissions=True)

    for item in purchase_receipt_doc.items:
        if item.item_code == item_code:
            item.serial_and_batch_bundle = bundle_doc.name

    purchase_receipt_doc.save()
    frappe.db.commit()
    return "Success"






# -------- END Purchase Receipt Doctype that opens a dialog to add batch numbers manually or via CSV  ---------



# ===============================================================


# ===============================================================


# -------- START Check if the "is_return" field is True Update the expense account field for each item  ---------



@frappe.whitelist()
def update_expense_account_on_return_purchase(doc, method):
    if doc.is_return:
        for item in doc.items:
            item.expense_account = frappe.db.get_single_value(
                "payment_entry_test_0002",
                "expense_account_on_return_purchase_a_001"
            )


@frappe.whitelist()
def update_expense_account_on_return_sales(doc, method):
    if doc.is_return:
        for item in doc.items:
            item.income_account = frappe.db.get_single_value(
                "payment_entry_test_0002",
                "income_account_on_return_sales_a_001"
            )



# -------- END Check if the "is_return" field is True Update the expense account field for each item  ---------


# ===============================================================




# ===============================================================


# -------- START Select Sales transactions account on Sales Invoice ---------



@frappe.whitelist()
def select_sales_transactions_account_on_sales_invoice(doc, method=None):
    # ======== START IF Condition Check  =============
    # if doc.data_check_sales_transactions_a_001 == 1:

    data_check_sales_transactions_a_001_check_detail = frappe.get_all(
        "Sales Invoice",
        filters={"name": doc.name},
        fields=["data_check_sales_transactions_a_001", ],
    )
    # data_check_sales_transactions_a_001_check_info = data_check_sales_transactions_a_001_check_detail[0].get('data_check_sales_transactions_a_001')



    if data_check_sales_transactions_a_001_check_detail:
        data_check_sales_transactions_a_001_check_info = data_check_sales_transactions_a_001_check_detail[0].get('data_check_sales_transactions_a_001')

        if data_check_sales_transactions_a_001_check_info == 1:
            # frappe.msgprint(str(data_check_sales_transactions_a_001_check_info))

            # for item in doc.items:
            #     item.expense_account = frappe.db.get_single_value(
            #         "payment_entry_test_0002",
            #         "expense_account_on_return_purchase_a_001"
            #     )

            # "options": "\nمبيعات نقدية\nمبيعات - آجل\nمبيعات التصدير",

            if doc.select_sales_transactions_a_001 == "مبيعات نقدية":
                for item in doc.items:
                    item.income_account = frappe.db.get_single_value(
                        "payment_entry_test_0002",
                        "cash_sales_a_001"
                    )
                frappe.msgprint("مبيعات نقدية", alert=True)
                # create_payment_entry_from_sales_invoice_duplicate_3_cash_only(doc)
                frappe.msgprint("تم إنشاء الدفع النقدى", alert=True)
            elif doc.select_sales_transactions_a_001 == "مبيعات - آجل":
                for item in doc.items:
                    item.income_account = frappe.db.get_single_value(
                        "payment_entry_test_0002",
                        "credit_sales_a_001"
                    )
                frappe.msgprint("مبيعات - آجل", alert=True)
            elif doc.select_sales_transactions_a_001 == "مبيعات التصدير":
                for item in doc.items:
                    item.income_account = frappe.db.get_single_value(
                        "payment_entry_test_0002",
                        "export_sales_a_001"
                    )
                frappe.msgprint("مبيعات التصدير", alert=True)
            else:
                frappe.msgprint("مبيعات", alert=True)



    else:
        frappe.msgprint(f"No Sales Invoice found with name {doc.name}.", alert=True)




# -------- END Select Sales transactions account on Sales Invoice  ---------


# ===============================================================
# ===============================================================















# ===============================================================
# ===============================================================
# ======= START Create payment entry from Sales Invoice Duplicate_2 ==============

@frappe.whitelist()
def create_payment_entry_from_sales_invoice_duplicate_2(doc, method=None):
    """
        create payment entry from sales invoice

        """

    try:
        # if isinstance(doc, str):
        #     sales_invoice = frappe.get_doc("Sales Invoice", doc)

        sales_invoice = doc

        # frappe.msgprint(str(sales_invoice))

        if not sales_invoice.mode_of_payment_a_001:
            pass
        else:
            # Create Payment Entry
            payment_entry = frappe.new_doc("Payment Entry")
            payment_entry.payment_type = "Receive"
            payment_entry.party_type = "Customer"
            payment_entry.party = sales_invoice.customer
            payment_entry.posting_date = nowdate()
            payment_entry.company = sales_invoice.company
            payment_entry.mode_of_payment = sales_invoice.mode_of_payment_a_001
            payment_entry.paid_amount = sales_invoice.outstanding_amount
            payment_entry.received_amount = sales_invoice.outstanding_amount
            payment_entry.reference_no = sales_invoice.name
            payment_entry.reference_date = sales_invoice.posting_date

            if sales_invoice.currency != sales_invoice.company_currency:
                exchange_rate = frappe.get_value('Currency Exchange', {
                    'from_currency': sales_invoice.currency,
                    'to_currency': sales_invoice.company_currency,
                    'transaction_date': sales_invoice.posting_date
                }, 'exchange_rate')

                if not exchange_rate:
                    frappe.throw(
                        f"Exchange rate not found for {sales_invoice.currency} to {sales_invoice.company_currency}.")

                payment_entry.target_exchange_rate = exchange_rate
            else:
                payment_entry.target_exchange_rate = 1

            bank_account = frappe.get_value("Company", doc.company,
                                            "default_receivable_account")

            if not bank_account:
                frappe.throw("Bank Account is not set for the company.")

            if sales_invoice.mode_of_payment_a_001 == "نقداً":
                # mode_of_payment_doc = frappe.get_value("Company", sales_invoice.company, "default_cash_account")

                mode_of_payment_doc = frappe.db.get_single_value(
                    "payment_entry_test_0002",
                    "default_cash_account_payment_a_001"
                )

            else:
                # mode_of_payment_doc = frappe.get_doc('Mode of Payment Account',
                #                                      {'parent': sales_invoice.mode_of_payment_a_001})

                mode_of_payment_doc = frappe.db.get_single_value(
                    "payment_entry_test_0002",
                    "default_visa_account_payment_a_001"
                )

            payment_entry.paid_to = mode_of_payment_doc
            payment_entry.paid_to_account_currency = sales_invoice.company_currency


            # Add the reference to the Sales Invoice
            payment_entry.append("references", {
                "reference_doctype": "Sales Invoice",
                "reference_name": sales_invoice,
                "total_amount": sales_invoice.grand_total,
                "outstanding_amount": sales_invoice.outstanding_amount,
                "allocated_amount": sales_invoice.outstanding_amount
            })

            # Save and Submit the Payment Entry
            payment_entry.insert(ignore_permissions=True)
            payment_entry.submit()

            # Link the Payment Entry
            if "payments" in sales_invoice.meta.get_table_fields():
                sales_invoice.append("payments", {
                    "payment_entry": payment_entry.name,
                    "amount": sales_invoice.outstanding_amount
                })
                sales_invoice.save()

            frappe.msgprint(
                f"Payment Entry {payment_entry.name} has been created and linked to Sales Invoice {sales_invoice}.",
                alert=True
            )

            return payment_entry.name

            sales_invoice.reload()

    except Exception as e:
        frappe.log_error(message=frappe.get_traceback(), title="Payment Entry Creation Error")
        frappe.throw(f"Error creating Payment Entry: {str(e)}")







# ======= END Create payment entry from Sales Invoice Duplicate_2 ==============
#  ==============================================================









# ===============================================================
# ===============================================================
# ======= START Create payment entry from Sales Invoice Duplicate_3 Cash Only ==============






@frappe.whitelist()
def create_payment_entry_from_sales_invoice_duplicate_3_cash_only(doc, method=None):
    """
        create payment entry from sales invoice Duplicate_3 Cash Only

    """
    try:
        # if isinstance(doc, str):
        #     sales_invoice = frappe.get_doc("Sales Invoice", doc)

        sales_invoice = doc

        # frappe.msgprint(str(sales_invoice))

        if sales_invoice.is_return:
            return

        # # ========================
        # if isinstance(doc, str):
        #     sales_invoice = frappe.get_doc("Sales Invoice", doc)
        # else:
        #     sales_invoice = doc
        # # ========================

        # --- 1) Check Party Link: if exists,
        customer = getattr(sales_invoice, "customer", None)
        if customer and frappe.db.exists("Party Link", {"secondary_party": customer}):
            # frappe.msgprint(
            #     f"Customer {customer} is registered in Party Link. Ignoring sales transaction update.",
            #     alert=True
            # )

            try:
                frappe.db.set_value("Sales Invoice", sales_invoice.name, "ignore_fetch_sales_transaction", 1)
            except Exception:
                frappe.log_error(f"Unable to set ignore_fetch_sales_transaction for {sales_invoice.name}")
            return None
        


        if doc.select_sales_transactions_a_001 == "مبيعات نقدية":

            # Fetch "branch_link_mode_of_payment_a_002" from the Sales Invoice
            fetch_detail_branch_link_mode_of_payment_a_002 = frappe.get_value(
                "Sales Invoice",
                sales_invoice.name,
                "branch_link_mode_of_payment_a_002"
            )

            if not fetch_detail_branch_link_mode_of_payment_a_002:
                frappe.msgprint(
                    "Branch link mode of payment not found in Sales Invoice.",
                    alert=True
                )
                return

            # # Fetch the matching Mode of Payment record
            mode_of_payment_data = frappe.get_all(
                "Mode of Payment",
                filters={"branch_link_mode_of_payment_a_001": fetch_detail_branch_link_mode_of_payment_a_002},
                fields=["name", "type", "branch_link_mode_of_payment_a_001"]
            )

            if mode_of_payment_data:
                mode_of_payment_name = mode_of_payment_data[0].get('name')

            # Each row in the child table is accessible as an object with its fields
            mode_of_payment_data_b = frappe.get_doc("Mode of Payment", mode_of_payment_name)

            # Access the child table 'accounts'
            if mode_of_payment_data_b.accounts:
                for account in mode_of_payment_data_b.accounts:
                    default_account = account.default_account
                    # frappe.msgprint(f"Account: {default_account}")
            else:
                frappe.msgprint("No accounts linked to this Mode of Payment.")

            # frappe.msgprint(str(fetch_detail_branch_link_mode_of_payment_a_002))
            # frappe.msgprint(str(mode_of_payment_data))
            # # frappe.msgprint(str(mode_of_payment_data_b))
            # frappe.msgprint(str(mode_of_payment_name))




            if not sales_invoice.data_check_sales_transactions_a_001:
                pass
            else:
                # frappe.msgprint(str(mode_of_payment_name))
                # frappe.msgprint(str(default_account))
                # # frappe.msgprint(str(mode_of_payment_name))
                # # # Create Payment Entry
                payment_entry = frappe.new_doc("Payment Entry")
                payment_entry.payment_type = "Receive"
                payment_entry.party_type = "Customer"
                payment_entry.party = sales_invoice.customer
                payment_entry.posting_date = nowdate()
                payment_entry.company = sales_invoice.company
                # payment_entry.mode_of_payment = sales_invoice.mode_of_payment_a_001
                # Assign mode_of_payment
                if mode_of_payment_name:
                    payment_entry.mode_of_payment = str(mode_of_payment_name)
                else:
                    frappe.throw("No matching Mode of Payment found. Cannot create Payment Entry.")
                payment_entry.paid_amount = sales_invoice.outstanding_amount
                payment_entry.received_amount = sales_invoice.outstanding_amount
                payment_entry.reference_no = sales_invoice.name
                payment_entry.reference_date = sales_invoice.posting_date

                if sales_invoice.currency != sales_invoice.company_currency:
                    exchange_rate = frappe.get_value('Currency Exchange', {
                        'from_currency': sales_invoice.currency,
                        'to_currency': sales_invoice.company_currency,
                        'transaction_date': sales_invoice.posting_date
                    }, 'exchange_rate')

                    if not exchange_rate:
                        frappe.throw(
                            f"Exchange rate not found for {sales_invoice.currency} to {sales_invoice.company_currency}.")

                    payment_entry.target_exchange_rate = exchange_rate
                else:
                    payment_entry.target_exchange_rate = 1

                bank_account = frappe.get_value("Company", doc.company,
                                                "default_receivable_account")

                if not bank_account:
                    frappe.throw("Bank Account is not set for the company.")

                payment_entry.paid_to = default_account
                payment_entry.paid_to_account_currency = sales_invoice.company_currency


                # Add the reference to the Sales Invoice
                payment_entry.append("references", {
                    "reference_doctype": "Sales Invoice",
                    "reference_name": sales_invoice,
                    "total_amount": sales_invoice.grand_total,
                    "outstanding_amount": sales_invoice.outstanding_amount,
                    "allocated_amount": sales_invoice.outstanding_amount
                })

                # Save and Submit the Payment Entry
                payment_entry.insert(ignore_permissions=True)
                payment_entry.submit()

                # Link the Payment Entry
                if "payments" in sales_invoice.meta.get_table_fields():
                    sales_invoice.append("payments", {
                        "payment_entry": payment_entry.name,
                        "amount": sales_invoice.outstanding_amount
                    })
                    sales_invoice.save()

                frappe.msgprint(
                    f"Payment Entry {payment_entry.name} has been created and linked to Sales Invoice {sales_invoice}.",
                    alert=True
                )

                return payment_entry.name

                sales_invoice.reload()

    except Exception as e:
        frappe.log_error(message=frappe.get_traceback(), title="Error in fetch_branch_and_mode_of_payment")
        frappe.throw(f"Error creating Payment Entry: {str(e)}")




# # ========================================================
# # ========================================================
#
#
# # ========================================================
# # ========================================================


# ======= END Create payment entry from Sales Invoice Duplicate_3 Cash Only  ==============
#  ==============================================================











# ===============================================================
# ===============================================================


# -------- START Check if Select Account Purchase Invoice for table Items  ---------




@frappe.whitelist()
def select_account_purchase_invoice_for_table_items(doc, method=None):
    # ======== START IF Condition Check  =============
    # if doc.data_check_purchase_transactions_a_001 == 1:

    # Fetch 'data_check_purchase_transactions_a_001'
    data_check_purchase_transactions_a_001_check_detail = frappe.get_all(
        "Purchase Invoice",
        filters={"name": doc.name},
        fields=["data_check_purchase_transactions_a_001"],
    )

    if data_check_purchase_transactions_a_001_check_detail:
        data_check_purchase_transactions_a_001_check_info = data_check_purchase_transactions_a_001_check_detail[0].get(
            'data_check_purchase_transactions_a_001')

        if data_check_purchase_transactions_a_001_check_info == 1:
            for item in doc.items:
                item.expense_account = doc.select_account_purchase_invoice_for_table_items_a_001
                frappe.msgprint(
                    f"Expense Account {doc.select_account_purchase_invoice_for_table_items_a_001} has been assigned to table items",
                    alert=True
                )
    else:
        frappe.msgprint(f"No Purchase Invoice found with name {doc.name}.", alert=True)


# -------- END Check if Select Account Purchase Invoice for table Items  ---------


# ===============================================================
# ===============================================================











# ===============================================================
# ===============================================================


# -------- START Fetch the selectable options based on the value of data_check_purchase_transactions_a_001 in the Purchase Invoice ---------


@frappe.whitelist()
def get_all_child_table_values(doc, method=None):
    try:
        child_table_entries = frappe.get_all(
            "payment_entry_test_0003",
            fields=["select_a_account_purchase_invoice_for_child_table_items_a_001"]
        )

        data_values = [entry["select_a_account_purchase_invoice_for_child_table_items_a_001"] for entry in
                       child_table_entries if entry["select_a_account_purchase_invoice_for_child_table_items_a_001"]]

        # frappe.msgprint(f"Retrieved Values: {data_values}")

        return data_values
    except Exception as e:
        frappe.throw(f"Unexpected Error: {str(e)}")



# -------- END Fetch the selectable options based on the value of data_check_purchase_transactions_a_001 in the Purchase Invoice ---------


# ===============================================================
# ===============================================================









# ===============================================================
# ===============================================================


# -------- START AA Check if Select Account Purchase Invoice for table Items  ---------


@frappe.whitelist()
def select_account_purchase_invoice_for_table_items_aa(doc, method=None):
    # ======== START IF Condition Check  =============
    # if doc.data_check_purchase_transactions_a_001 == 1:

    # Fetch 'data_check_purchase_transactions_a_001'
    data_check_purchase_transactions_a_001_check_detail = frappe.get_all(
        "Purchase Invoice",
        filters={"name": doc.name},
        fields=["data_check_purchase_transactions_a_001"],
    )

    if data_check_purchase_transactions_a_001_check_detail:
        data_check_purchase_transactions_a_001_check_info = data_check_purchase_transactions_a_001_check_detail[0].get(
            'data_check_purchase_transactions_a_001')

        if data_check_purchase_transactions_a_001_check_info == 1:
            for item in doc.items:
                item.expense_account = doc.select_account_purchase_invoice_for_table_items_aa_001
                frappe.msgprint(
                    f"Expense Account {doc.select_account_purchase_invoice_for_table_items_aa_001} has been assigned to table items",
                    alert=True
                )
    else:
        frappe.msgprint(f"No Purchase Invoice found with name {doc.name}.", alert=True)


# -------- END AA Check if Select Account Purchase Invoice for table Items  ---------


# ===============================================================
# ===============================================================











# ===============================================================
# ===============================================================


# -------- START Check if Select Data Check Sales Return transactions  ---------




@frappe.whitelist()
def select_income_account_on_return_sales_for_table_items(doc, method=None):
    # ======== START IF Condition Check  =============
    # if doc.data_check_sales_transactions_a_001_aa == 1:

    # Fetch 'data_check_purchase_transactions_a_001'
    data_check_sales_transactions_a_001_aa_check_detail = frappe.get_all(
        "Sales Invoice",
        filters={"name": doc.name},
        fields=["data_check_sales_transactions_a_001_aa"],
    )

    if data_check_sales_transactions_a_001_aa_check_detail:
        data_check_sales_transactions_a_001_aa_check_info = data_check_sales_transactions_a_001_aa_check_detail[0].get(
            'data_check_sales_transactions_a_001_aa')

        if data_check_sales_transactions_a_001_aa_check_info == 1:
            for item in doc.items:
                item.income_account = doc.income_account_on_return_sales_a_001_aa
                frappe.msgprint(
                    f"Income Account {doc.income_account_on_return_sales_a_001_aa} has been assigned to table items",
                    alert=True
                )
    else:
        frappe.msgprint(f"No Sales Return found with name {doc.name}.", alert=True)


# -------- END Check if Select Data Check Sales Return transactions  ---------


# ===============================================================
# ===============================================================







# ===============================================================
# ===============================================================


# -------- START Check if Select Data Check Purchase Return transactions  ---------




@frappe.whitelist()
def select_expense_account_on_return_purchase_for_table_items(doc, method=None):
    # ======== START IF Condition Check  =============
    # if doc.data_check_purchase_transactions_a_001_aa == 1:

    # Fetch 'data_check_purchase_transactions_a_001_aa'
    data_check_purchase_transactions_a_001_aa_check_detail = frappe.get_all(
        "Purchase Invoice",
        filters={"name": doc.name},
        fields=["data_check_purchase_transactions_a_001_aa"],
    )

    if data_check_purchase_transactions_a_001_aa_check_detail:
        data_check_purchase_transactions_a_001_aa_check_info = data_check_purchase_transactions_a_001_aa_check_detail[0].get(
            'data_check_purchase_transactions_a_001_aa')

        if data_check_purchase_transactions_a_001_aa_check_info == 1:
            for item in doc.items:
                item.expense_account = doc.expense_account_on_return_purchase_a_001_aa
                frappe.msgprint(
                    f"Expense Account {doc.expense_account_on_return_purchase_a_001_aa} has been assigned to table items",
                    alert=True
                )
    else:
        frappe.msgprint(f"No Purchase Return found with name {doc.name}.", alert=True)


# -------- END Check if Select Data Check Purchase Return transactions  ---------


# ===============================================================
# ===============================================================









# ===============================================================
# ===============================================================


# -------- START Fetch stock details (warehouse, quantity available, reserved quantity) for the given item code.  ---------
# -------- START Fetch the last 3 invoices (invoice number, posting date, rate) for the given item code.  -----------------


@frappe.whitelist()
def get_item_stock_details(item_code):
    """
    Fetch stock details (warehouse, quantity available, reserved quantity) for the given item code.
    """
    stock_details = frappe.db.sql("""
        SELECT warehouse, actual_qty, reserved_qty
        FROM `tabBin`
        WHERE item_code = %s
    """, item_code, as_dict=True)
    return {"stock_details": stock_details}


@frappe.whitelist()
def get_last_invoices(item_code):
    """
    Fetch the last 3 invoices (invoice number, posting date, rate) for the given item code.
    """
    last_invoices = frappe.db.sql("""
        SELECT `tabSales Invoice`.name as invoice_no, `tabSales Invoice`.posting_date, `tabSales Invoice Item`.rate
        FROM `tabSales Invoice`
        INNER JOIN `tabSales Invoice Item` ON `tabSales Invoice Item`.parent = `tabSales Invoice`.name
        WHERE `tabSales Invoice Item`.item_code = %s
        ORDER BY `tabSales Invoice`.posting_date DESC
        LIMIT 3
    """, item_code, as_dict=True)
    return {"last_invoices": last_invoices}



# -------- END Fetch stock details (warehouse, quantity available, reserved quantity) for the given item code.  ---------
# -------- END Fetch the last 3 invoices (invoice number, posting date, rate) for the given item code.  -----------------


# ===============================================================
# ===============================================================







# ===============================================================
# ===============================================================
# ===============================================================






# # ===============================================================
# # ===============================================================


# # ===============================================================
# # ===============================================================





# ===============================================================
# ===============================================================
# ============= START  AA_ 001 ===============



# -------- START V_2 Fetch the selectable options based on the value of "Select Sales transactions for the sales invoice table a 01" ---------



@frappe.whitelist()
def get_select_child_table_values_sales_transactions(doc, method=None):
    try:
        if isinstance(doc, str):
            if frappe.db.exists("Sales Invoice", doc):
                doc = frappe.get_doc("Sales Invoice", doc)
            else:
                return []

        # If customer exists in Party Link
        if frappe.db.exists("Party Link", {"secondary_party": doc.customer}):
            # frappe.msgprint(
            #     f"Customer {doc.customer} is registered in Party Link. Ignoring sales transaction update.",
            #     alert=True
            # )

            frappe.db.set_value("Sales Invoice", doc.name, "ignore_fetch_sales_transaction", 1)
            return

        if not doc.data_check_sales_transactions_a_001_aa_method_1:
            child_table_entries = frappe.get_all(
                "Select Sales Transactions For Child table Branch",
                fields=["branch_a_001"]
            )
            data_values = [entry["branch_a_001"] for entry in child_table_entries if entry.get("branch_a_001")]

            if doc.branch_link_mode_of_payment_a_002 in data_values:
                frappe.db.set_value("Sales Invoice", doc.name, "data_check_sales_transactions_a_001", 1)
                frappe.db.set_value("Sales Invoice", doc.name, "select_sales_transactions_a_001", "مبيعات نقدية")
                frappe.msgprint(f"this Working {doc.name}.", alert=True)
            else:
                frappe.db.set_value("Sales Invoice", doc.name, "data_check_sales_transactions_a_001", 0)
                frappe.db.set_value("Sales Invoice", doc.name, "select_sales_transactions_a_001", "")
                frappe.msgprint(f"No found {doc.name}.", alert=True)

            frappe.db.set_value("Sales Invoice", doc.name, "data_check_sales_transactions_a_001_aa_method_1", 1)

    except Exception as e:
        frappe.throw(f"Unexpected Error: {str(e)}")




# -------- END V_2 Fetch the selectable options based on the value of "Select Sales transactions for the sales invoice table a 01" ---------


# ===============================================================
# ===============================================================



# ===============================================================
# ============     Automatic Session Defaults for Warehouse & Branch in Sales Invoice   ==========



import frappe

@frappe.whitelist()
def set_session_defaults(warehouse, branch):
    if not frappe.session.user:
        frappe.throw("User session not found!")

    frappe.defaults.set_user_default("warehouse", warehouse)
    frappe.defaults.set_user_default("branch", branch)
    frappe.db.commit()

    return {"message": "Session Defaults saved successfully!"}





#
# #  ==================================================

# =================  Modify =========================



# ====================== START V_3   ======================
# ----------------------------------------------------------






#  ==================================================
#  ======== V_3   Auto-Assign Naming Series for Sales Invoices Based on Branch and Sales Type  ========



def get_year_format(is_activated):
    """
    Return year format based on activation status.
    """
    return ".MM.-.YY.-" if is_activated else "YYYY-"



def is_factory_branch(branch: str) -> bool:
    """
    Any branch value that starts with 'مصنع' will be as a factory branch
    """
    branch = (branch or "").strip()
    return branch.startswith("مصنع")


def auto_assign_naming_series_for_sales_invoices(doc, method):
    is_activated = frappe.db.get_single_value(
        "rename_sales_invoices", "rename_sales_invoices_yyyy"
    )

    if is_activated:
        frappe.msgprint(
            "✅ Application is Activated. (2030) Rename Sales Invoices To YYYY ",
            alert=True,
        )
    else:
        frappe.msgprint(
            "❌ Application is NOT Activated. Rename Sales Invoices To YYYY",
            alert=True,
        )

    branch = doc.get("branch_link_mode_of_payment_a_002")
    transaction_type = doc.get("select_sales_transactions_a_001")
    is_return = doc.get("is_return")

    naming_series = get_naming_series(branch, transaction_type, is_return, is_activated)
    doc.naming_series = naming_series


def get_naming_series(branch, transaction_type, is_return, is_activated):
    year_format = get_year_format(is_activated)

    branch = (branch or "").strip()
    transaction_type = (transaction_type or "").strip()
    factory = is_factory_branch(branch)

    branch_prefixes = {
        "الكيلو ٨": "K8-CASH",
        "الكيلو ١٤": "K14-CASH",
        "الكيلو ١٤ ورشة": "WR-CASH",
        "المدينة المنورة": "MD",
        "مكه": "MK",
    }

    if factory:
        base_prefix = "MF"
    else:
        base_prefix = branch_prefixes.get(branch)

    if not base_prefix:
        return f"{'Return-' if is_return else ''}ACC-SINV-{year_format}"

    if is_return:
        base_prefix = f"Return-{base_prefix}"

        if branch in ["المدينة المنورة", "مكه"] or factory:
            if transaction_type == "مبيعات نقدية":
                return f"{base_prefix}-CASH-{year_format}.####"
            elif transaction_type == "مبيعات - آجل":
                return f"{base_prefix}-CREDIT-{year_format}.####"
            elif factory and transaction_type == "مبيعات التصدير":
                return f"{base_prefix}-EXPORT-{year_format}.####"
            else:
                return f"{base_prefix}-{year_format}.####"

        return f"{base_prefix}-{year_format}.####"

    if branch in ["المدينة المنورة", "مكه"]:
        if transaction_type == "مبيعات نقدية":
            return f"{base_prefix}-CASH-{year_format}.####"
        elif transaction_type == "مبيعات - آجل":
            return f"{base_prefix}-CREDIT-{year_format}.####"
        else:
            return f"{base_prefix}-{year_format}.####"

    if factory:
        if transaction_type == "مبيعات نقدية":
            return f"MF-CASH-{year_format}.####"
        elif transaction_type == "مبيعات - آجل":
            return f"MF-CREDIT-{year_format}.####"
        elif transaction_type == "مبيعات التصدير":
            return f"MF-EXPORT-{year_format}.####"
        else:
            return f"MF-CASH-{year_format}.####"

    return f"{base_prefix}-{year_format}.####"


@frappe.whitelist()
def validate_invoice(docname):
    doc = frappe.get_doc("Sales Invoice", docname)
    valid = True
    message = ""

    is_activated = frappe.db.get_single_value(
        "rename_sales_invoices", "rename_sales_invoices_yyyy"
    )

    expected_naming_series = compute_expected_naming_series(doc, is_activated)

    if not doc.naming_series or doc.naming_series != expected_naming_series:
        valid = False
        message = (
            f"اسم الفاتورة غير صحيح. النمط المتوقع هو: {expected_naming_series} "
            "برجاء حذف هذه الفاتورة وإنشاء فاتورة أخري والتأكد من الأختيارات"
        )

    branch = doc.get("branch_link_mode_of_payment_a_002")

    if is_factory_branch(branch):
        sales_transaction = (doc.get("select_sales_transactions_a_001") or "").strip()
        valid_transactions = ["مبيعات نقدية", "مبيعات - آجل", "مبيعات التصدير", ""]

        if sales_transaction not in valid_transactions:
            valid = False
            message = "حقل 'select_sales_transactions_a_001' ليس من الاختيارات الصحيحة لفروع المصانع"

    return {"valid": valid, "message": message}


def compute_expected_naming_series(doc, is_activated=None):
    if is_activated is None:
        is_activated = frappe.db.get_single_value(
            "rename_sales_invoices", "rename_sales_invoices_yyyy"
        )

    branch = doc.get("branch_link_mode_of_payment_a_002")
    transaction_type = doc.get("select_sales_transactions_a_001")
    is_return = doc.get("is_return")

    return get_naming_series(branch, transaction_type, is_return, is_activated)



# =======================================






# # ======== V_a_02 =========
#
#
# # OLD ::
# #
# # naming_series = "K8-.YYYY-.####"
# #
# # NEW ::
# #
# # naming_series = "Return-K8-.YYYY.-.####"
#
# # ===========================================================
# # ===========================================================
#
#
#
#
# # def build_naming_series(prefix, suffix, is_activated):
# #     """
# #     Helper function to build naming series with dynamic year format.
# #     """
# #     year_format = get_year_format(is_activated)
# #     return f"{prefix}-{year_format}.{suffix}"
#
#
# # --------------------------------------
#
#
#
# def get_year_format(is_activated):
#     """
#     Return year format based on activation status.
#     """
#     # # return ".YYYY.-" if is_activated else "YYYY-"
#     # return ".MM.-.YYYY.-" if is_activated else "YYYY-"
#     return ".MM.-.YY.-" if is_activated else "YYYY-"
#
#
#
#
# def auto_assign_naming_series_for_sales_invoices(doc, method):
#
#     is_activated = frappe.db.get_single_value("rename_sales_invoices", "rename_sales_invoices_yyyy")
#
#     if is_activated:
#         frappe.msgprint("✅ Application is Activated. (2028) Rename Sales Invoices To YYYY ", alert=True)
#     else:
#         frappe.msgprint("❌ Application is NOT Activated. Rename Sales Invoices To YYYY", alert=True)
#
#     branch = doc.get("branch_link_mode_of_payment_a_002")
#     transaction_type = doc.get("select_sales_transactions_a_001")
#     is_return = doc.get("is_return")
#
#     naming_series = get_naming_series(branch, transaction_type, is_return, is_activated)
#
#     doc.naming_series = naming_series
#
#
# def get_naming_series(branch, transaction_type, is_return, is_activated):
#     """
#     Centralized function to determine naming series based on parameters.
#     """
#     year_format = get_year_format(is_activated)
#
#     branch_prefixes = {
#         "الكيلو ٨": "K8-CASH",
#         "الكيلو ١٤": "K14-CASH",
#         "الكيلو ١٤ ورشة": "WR-CASH",
#         "المدينة المنورة": "MD",
#         "مكه": "MK",
#         "مصنع 1": "MF"
#     }
#
#     if is_return:
#         if branch in branch_prefixes:
#             base_prefix = f"Return-{branch_prefixes[branch]}"
#
#
#             if branch in ["المدينة المنورة", "مكه", "مصنع 1"]:
#                 if transaction_type == "مبيعات نقدية":
#                     return f"{base_prefix}-CASH-{year_format}.####"
#                 elif transaction_type == "مبيعات - آجل":
#                     return f"{base_prefix}-CREDIT-{year_format}.####"
#                 elif branch == "مصنع 1" and transaction_type == "مبيعات التصدير":
#                     return f"{base_prefix}-EXPORT-{year_format}.####"
#                 elif branch == "مصنع 1":
#                     return f"Return-MF-CASH-{year_format}.####"
#                 else:
#                     return f"{base_prefix}-{year_format}.####"
#             else:
#                 return f"{base_prefix}-{year_format}.####"
#         else:
#             return f"Return-ACC-SINV-{year_format}"
#
#
#     else:
#         if branch in branch_prefixes:
#             base_prefix = branch_prefixes[branch]
#
#             if branch in ["المدينة المنورة", "مكه"]:
#                 if transaction_type == "مبيعات نقدية":
#                     return f"{base_prefix}-CASH-{year_format}.####"
#                 elif transaction_type == "مبيعات - آجل":
#                     return f"{base_prefix}-CREDIT-{year_format}.####"
#                 else:
#                     return f"{base_prefix}-{year_format}.####"
#             elif branch == "مصنع 1":
#                 if transaction_type == "مبيعات نقدية":
#                     return f"MF-CASH-{year_format}.####"
#                 elif transaction_type == "مبيعات - آجل":
#                     return f"MF-CREDIT-{year_format}.####"
#                 elif transaction_type == "مبيعات التصدير":
#                     return f"MF-EXPORT-{year_format}.####"
#                 else:
#                     return f"MF-CASH-{year_format}.####"
#             else:
#                 return f"{base_prefix}-{year_format}.####"
#         else:
#             return f"ACC-SINV-{year_format}"
#
#
# @frappe.whitelist()
# def validate_invoice(docname):
#     """
#     Validate invoice naming series and transaction type.
#     """
#     doc = frappe.get_doc("Sales Invoice", docname)
#     valid = True
#     message = ""
#
#
#     is_activated = frappe.db.get_single_value("rename_sales_invoices", "rename_sales_invoices_yyyy")
#
#     expected_naming_series = compute_expected_naming_series(doc, is_activated)
#
#
#     if not doc.naming_series or doc.naming_series != expected_naming_series:
#         valid = False
#         message = f"اسم الفاتورة غير صحيح. النمط المتوقع هو: {expected_naming_series} برجاء حذف هذه الفاتورة وإنشاء فاتورة أخري والتأكد من الأختيارات"
#
#
#     if doc.get("branch_link_mode_of_payment_a_002") == "مصنع 1":
#         sales_transaction = doc.get("select_sales_transactions_a_001", "").strip()
#         valid_transactions = ["مبيعات نقدية", "مبيعات - آجل", "مبيعات التصدير", ""]
#
#         if sales_transaction not in valid_transactions:
#             valid = False
#             message = "حقل 'select_sales_transactions_a_001' ليس من الاختيارات الصحيحة لفرع مصنع 1"
#
#     return {"valid": valid, "message": message}
#
#
# def compute_expected_naming_series(doc, is_activated=None):
#     """
#     Compute the expected naming series for validation.
#     """
#
#     if is_activated is None:
#         is_activated = frappe.db.get_single_value("rename_sales_invoices", "rename_sales_invoices_yyyy")
#
#     branch = doc.get("branch_link_mode_of_payment_a_002")
#     transaction_type = doc.get("select_sales_transactions_a_001")
#     is_return = doc.get("is_return")
#
#     return get_naming_series(branch, transaction_type, is_return, is_activated)
#
# # =======================================





# ======== V_a_01 =========
#
# def get_year_format(is_activated):
#     """
#     Return year format based on activation status.
#     """
#     # # return ".YYYY.-" if is_activated else "YYYY-"
#     # return ".MM.-.YYYY.-" if is_activated else "YYYY-"
#     return ".MM.-.YY.-" if is_activated else "YYYY-"
#
#
#
#
# def auto_assign_naming_series_for_sales_invoices(doc, method):
#
#     is_activated = frappe.db.get_single_value("rename_sales_invoices", "rename_sales_invoices_yyyy")
#
#     if is_activated:
#         frappe.msgprint("✅ Application is Activated. (2028) Rename Sales Invoices To YYYY ", alert=True)
#     else:
#         frappe.msgprint("❌ Application is NOT Activated. Rename Sales Invoices To YYYY", alert=True)
#
#     branch = doc.get("branch_link_mode_of_payment_a_002")
#     transaction_type = doc.get("select_sales_transactions_a_001")
#     is_return = doc.get("is_return")
#
#     naming_series = get_naming_series(branch, transaction_type, is_return, is_activated)
#
#     doc.naming_series = naming_series
#
#
# def get_naming_series(branch, transaction_type, is_return, is_activated):
#     """
#     Centralized function to determine naming series based on parameters.
#     """
#     year_format = get_year_format(is_activated)
#
#     branch_prefixes = {
#         "الكيلو ٨": "K8",
#         "الكيلو ١٤": "K14",
#         "الكيلو ١٤ ورشة": "WR",
#         "المدينة المنورة": "MD",
#         "مكه": "MK",
#         "مصنع 1": "MF"
#     }
#
#     if is_return:
#         if branch in branch_prefixes:
#             base_prefix = f"Return-{branch_prefixes[branch]}"
#
#
#             if branch in ["المدينة المنورة", "مكه", "مصنع 1"]:
#                 if transaction_type == "مبيعات نقدية":
#                     return f"{base_prefix}-CASH-{year_format}.####"
#                 elif transaction_type == "مبيعات - آجل":
#                     return f"{base_prefix}-CREDIT-{year_format}.####"
#                 elif branch == "مصنع 1" and transaction_type == "مبيعات التصدير":
#                     return f"{base_prefix}-EXPORT-{year_format}.####"
#                 elif branch == "مصنع 1":
#                     return f"Return-MF-CASH-{year_format}.####"
#                 else:
#                     return f"{base_prefix}-{year_format}.####"
#             else:
#                 return f"{base_prefix}-{year_format}.####"
#         else:
#             return f"Return-ACC-SINV-{year_format}"
#
#
#     else:
#         if branch in branch_prefixes:
#             base_prefix = branch_prefixes[branch]
#
#             if branch in ["المدينة المنورة", "مكه"]:
#                 if transaction_type == "مبيعات نقدية":
#                     return f"{base_prefix}-CASH-{year_format}.####"
#                 elif transaction_type == "مبيعات - آجل":
#                     return f"{base_prefix}-CREDIT-{year_format}.####"
#                 else:
#                     return f"{base_prefix}-{year_format}.####"
#             elif branch == "مصنع 1":
#                 if transaction_type == "مبيعات نقدية":
#                     return f"MF-CASH-{year_format}.####"
#                 elif transaction_type == "مبيعات - آجل":
#                     return f"MF-CREDIT-{year_format}.####"
#                 elif transaction_type == "مبيعات التصدير":
#                     return f"MF-EXPORT-{year_format}.####"
#                 else:
#                     return f"MF-CASH-{year_format}.####"
#             else:
#                 return f"{base_prefix}-{year_format}.####"
#         else:
#             return f"ACC-SINV-{year_format}"
#
#
# @frappe.whitelist()
# def validate_invoice(docname):
#     """
#     Validate invoice naming series and transaction type.
#     """
#     doc = frappe.get_doc("Sales Invoice", docname)
#     valid = True
#     message = ""
#
#
#     is_activated = frappe.db.get_single_value("rename_sales_invoices", "rename_sales_invoices_yyyy")
#
#     expected_naming_series = compute_expected_naming_series(doc, is_activated)
#
#
#     if not doc.naming_series or doc.naming_series != expected_naming_series:
#         valid = False
#         message = f"اسم الفاتورة غير صحيح. النمط المتوقع هو: {expected_naming_series} برجاء حذف هذه الفاتورة وإنشاء فاتورة أخري والتأكد من الأختيارات"
#
#
#     if doc.get("branch_link_mode_of_payment_a_002") == "مصنع 1":
#         sales_transaction = doc.get("select_sales_transactions_a_001", "").strip()
#         valid_transactions = ["مبيعات نقدية", "مبيعات - آجل", "مبيعات التصدير", ""]
#
#         if sales_transaction not in valid_transactions:
#             valid = False
#             message = "حقل 'select_sales_transactions_a_001' ليس من الاختيارات الصحيحة لفرع مصنع 1"
#
#     return {"valid": valid, "message": message}
#
#
# def compute_expected_naming_series(doc, is_activated=None):
#     """
#     Compute the expected naming series for validation.
#     """
#
#     if is_activated is None:
#         is_activated = frappe.db.get_single_value("rename_sales_invoices", "rename_sales_invoices_yyyy")
#
#     branch = doc.get("branch_link_mode_of_payment_a_002")
#     transaction_type = doc.get("select_sales_transactions_a_001")
#     is_return = doc.get("is_return")
#
#     return get_naming_series(branch, transaction_type, is_return, is_activated)
#





# ===========================================================
# ===========================================================
# ===========================================================
# ===========================================================




# ---------------------------------------------------------



# ===============================================================
# ===============================================================






# ===============================================================
# ===============================================================
# ============= START  AA_ 002 ===============



# -------- START V_1 [Is Return (Credit Note)] Fetch the selectable options based on the value of "" [Branch مصنع 1] ---------





@frappe.whitelist()
def select_sales_transactions_account_on_sales_invoice_is_return(doc, method=None):
    if doc.is_return:
        # ======================= مصنع 1 =======================
        if doc.branch_link_mode_of_payment_a_002 == "مصنع 1":
            if doc.select_sales_transactions_a_001 == "مبيعات نقدية":
                for item in doc.items:
                    item.income_account = frappe.db.get_single_value(
                        "payment_entry_test_0002", "return_cash_sales_a_001"
                    )
                frappe.msgprint("مرتجعات مبيعات نقدية", alert=True)

            elif doc.select_sales_transactions_a_001 == "مبيعات - آجل":
                for item in doc.items:
                    item.income_account = frappe.db.get_single_value(
                        "payment_entry_test_0002", "return_credit_sales_a_001"
                    )
                frappe.msgprint("مرتجعات مبيعات - آجل (مصنع 1)", alert=True)

            elif doc.select_sales_transactions_a_001 == "مبيعات التصدير":
                for item in doc.items:
                    item.income_account = frappe.db.get_single_value(
                        "payment_entry_test_0002", "return_export_sales_a_001"
                    )
                frappe.msgprint("مرتجعات مبيعات التصدير", alert=True)

            else:
                for item in doc.items:
                    item.income_account = frappe.db.get_single_value(
                        "payment_entry_test_0002", "income_account_on_return_sales_a_001"
                    )
                frappe.msgprint("مرتجعات مبيعات (مصنع 1)", alert=True)

        # ======================= المدينة المنورة أو مكة =======================
        elif doc.branch_link_mode_of_payment_a_002 in ["المدينة المنورة", "مكه"]:
            if doc.select_sales_transactions_a_001 == "مبيعات - آجل":
                for item in doc.items:
                    item.income_account = frappe.db.get_single_value(
                        "payment_entry_test_0002", "return_credit_sales_a_001"
                    )
                frappe.msgprint("مرتجعات مبيعات - آجل (المدينة أو مكة)", alert=True)

            elif doc.select_sales_transactions_a_001 == "مبيعات نقدية":
                for item in doc.items:
                    item.income_account = frappe.db.get_single_value(
                        "payment_entry_test_0002", "income_account_on_return_sales_a_001"
                    )
                frappe.msgprint("مرتجعات مبيعات نقدية (المدينة أو مكة)", alert=True)

            else:
                for item in doc.items:
                    item.income_account = frappe.db.get_single_value(
                        "payment_entry_test_0002", "income_account_on_return_sales_a_001"
                    )
                frappe.msgprint("مرتجعات مبيعات (المدينة أو مكة)", alert=True)

        # ======================= Other branch =======================
        else:
            for item in doc.items:
                item.income_account = frappe.db.get_single_value(
                    "payment_entry_test_0002", "income_account_on_return_sales_a_001"
                )
            frappe.msgprint("مرتجعات مبيعات", alert=True)
    else:
        frappe.msgprint(f"No Return Sales Invoice found with name {doc.name}.", alert=True)




#  ========= V_a_01 =================
#
#
# @frappe.whitelist()
# def select_sales_transactions_account_on_sales_invoice_is_return(doc, method=None):
#     if doc.is_return:
#         # ======================= مصنع 1 =======================
#         if doc.branch_link_mode_of_payment_a_002 == "مصنع 1":
#             if doc.select_sales_transactions_a_001 == "مبيعات نقدية":
#                 for item in doc.items:
#                     item.income_account = frappe.db.get_single_value(
#                         "payment_entry_test_0002", "return_cash_sales_a_001"
#                     )
#                 frappe.msgprint("مرتجعات مبيعات نقدية", alert=True)
#
#             elif doc.select_sales_transactions_a_001 == "مبيعات - آجل":
#                 for item in doc.items:
#                     item.income_account = frappe.db.get_single_value(
#                         "payment_entry_test_0002", "return_credit_sales_a_001"
#                     )
#                 frappe.msgprint("مرتجعات مبيعات - آجل (مصنع 1)", alert=True)
#
#             elif doc.select_sales_transactions_a_001 == "مبيعات التصدير":
#                 for item in doc.items:
#                     item.income_account = frappe.db.get_single_value(
#                         "payment_entry_test_0002", "return_export_sales_a_001"
#                     )
#                 frappe.msgprint("مرتجعات مبيعات التصدير", alert=True)
#
#             else:
#                 for item in doc.items:
#                     item.income_account = frappe.db.get_single_value(
#                         "payment_entry_test_0002", "income_account_on_return_sales_a_001"
#                     )
#                 frappe.msgprint("مرتجعات مبيعات (مصنع 1)", alert=True)
#
#         # ======================= المدينة المنورة أو مكة =======================
#         elif doc.branch_link_mode_of_payment_a_002 in ["المدينة المنورة", "مكه"]:
#             if doc.select_sales_transactions_a_001 == "مبيعات - آجل":
#                 for item in doc.items:
#                     item.income_account = frappe.db.get_single_value(
#                         "payment_entry_test_0002", "return_credit_sales_a_001"
#                     )
#                 frappe.msgprint("مرتجعات مبيعات - آجل (المدينة أو مكة)", alert=True)
#
#             elif doc.select_sales_transactions_a_001 == "مبيعات نقدية":
#                 for item in doc.items:
#                     item.income_account = frappe.db.get_single_value(
#                         "payment_entry_test_0002", "income_account_on_return_sales_a_001"
#                     )
#                 frappe.msgprint("مرتجعات مبيعات نقدية (المدينة أو مكة)", alert=True)
#
#             else:
#                 for item in doc.items:
#                     item.income_account = frappe.db.get_single_value(
#                         "payment_entry_test_0002", "income_account_on_return_sales_a_001"
#                     )
#                 frappe.msgprint("مرتجعات مبيعات (المدينة أو مكة)", alert=True)
#
#         # ======================= Other branch =======================
#         else:
#             for item in doc.items:
#                 item.income_account = frappe.db.get_single_value(
#                     "payment_entry_test_0002", "income_account_on_return_sales_a_001"
#                 )
#             frappe.msgprint("مرتجعات مبيعات", alert=True)
#     else:
#         frappe.msgprint(f"No Return Sales Invoice found with name {doc.name}.", alert=True)




# -------- END V_1 [Is Return (Credit Note)] Fetch the selectable options based on the value of "" [Branch مصنع 1] ---------


# ===============================================================
# ===============================================================




# ===============================================================
# ===============================================================


# ==========  START get Select Party Link  -  (Sales Invoice)  ==============



@frappe.whitelist()
def get_select_party_link(docname=None, method=None):
    """
    Checks if there is a Party Link with secondary_party == invoice.customer.
    If exists
    return {'party_link_exists': True}.
    """
    try:
        if not docname:
            return {"party_link_exists": False}

        if isinstance(docname, str):
            if frappe.db.exists("Sales Invoice", docname):
                doc = frappe.get_doc("Sales Invoice", docname)
            else:
                return {"party_link_exists": False}
        else:
            doc = docname

        customer = getattr(doc, "customer", None)
        if not customer:
            return {"party_link_exists": False}

        exists = frappe.db.exists("Party Link", {"secondary_party": customer})
        if exists:
            frappe.msgprint(_("Customer {0} is registered in Party Link. Ignoring sales transaction update.").format(customer), alert=True)

            # frappe.db.set_value("Sales Invoice", doc.name, "ignore_fetch_sales_transaction", 1)
            return {"party_link_exists": True}

        return {"party_link_exists": False}

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "get_select_party_link error")
        return {"party_link_exists": False}







# ==========  END get Select Party Link  -  (Sales Invoice)  ==============


# ===============================================================
# ===============================================================






# ===============================================================
# ===============================================================
# ======= START Batch Processing Branch Validation on Delivery Note Creation  ==============





@frappe.whitelist()
def validate_branch_in_batch_config(branch):
    """
     Batch Processing
    """
    if not branch:
        return False

    try:
        config = frappe.get_single("configuration_for_payment_entry")
        table_data = config.get("enable_table_batch_processing_data") or []

        for row in table_data:
            branch_value = row.get("enable_table_batch_processing_input")
            if branch_value and branch_value.strip() == branch.strip():
                frappe.logger().info(f"✅ Branch {branch} found in batch processing config")
                return True

        frappe.logger().warning(f"❌ Branch {branch} NOT found in batch processing config")
        return False

    except Exception as e:
        frappe.log_error(
            message=f"Error validating branch {branch}: {str(e)}\n{frappe.get_traceback()}",
            title="Branch Validation Error"
        )
        return False


def validate_delivery_note_branch(doc, method=None):
    is_enabled = frappe.db.get_single_value(
        "configuration_for_payment_entry",
        "configuration_to_enable_batch_processing"
    )

    if not is_enabled:
        doc.update_delivery_note_type_to_delivery_a_001 = 0
        return

    branch = doc.get("branch_link_mode_of_payment_dn_a_001")

    if not branch:
        doc.update_delivery_note_type_to_delivery_a_001 = 0
        frappe.throw(
            msg=_("Branch is required when Batch Processing is enabled."),
            title=_("Missing Branch")
        )

    is_valid = validate_branch_in_batch_config(branch)

    if not is_valid:
        doc.update_delivery_note_type_to_delivery_a_001 = 0
        frappe.throw(
            msg=_(
                "Branch <b>{0}</b> is not configured in Batch Processing settings. Please select a valid branch from the approved list.").format(
                frappe.bold(branch)
            ),
            title=_("Invalid Branch")
        )

    doc.update_delivery_note_type_to_delivery_a_001 = 1

    frappe.msgprint(
        msg=_("✅ Branch <b>{0}</b> validated successfully. Checkbox has been activated.").format(frappe.bold(branch)),
        indicator="green",
        alert=True
    )


@frappe.whitelist()
def get_valid_branches():
    try:
        config = frappe.get_single("configuration_for_payment_entry")
        table_data = config.get("enable_table_batch_processing_data") or []

        valid_branches = []
        for row in table_data:
            branch = row.get("enable_table_batch_processing_input")
            if branch:
                valid_branches.append(branch)

        return valid_branches

    except Exception as e:
        frappe.log_error(
            message=f"Error getting valid branches: {str(e)}",
            title="Get Valid Branches Error"
        )
        return []


@frappe.whitelist()
def check_and_update_checkbox(docname):
    try:
        doc = frappe.get_doc("Delivery Note", docname)

        is_enabled = frappe.db.get_single_value(
            "configuration_for_payment_entry",
            "configuration_to_enable_batch_processing"
        )

        if not is_enabled:
            doc.update_delivery_note_type_to_delivery_a_001 = 0
            doc.save(ignore_permissions=True)
            return {"status": "disabled", "checkbox": 0}

        branch = doc.get("branch_link_mode_of_payment_dn_a_001")

        if not branch:
            doc.update_delivery_note_type_to_delivery_a_001 = 0
            doc.save(ignore_permissions=True)
            return {"status": "no_branch", "checkbox": 0}

        is_valid = validate_branch_in_batch_config(branch)

        if is_valid:
            doc.update_delivery_note_type_to_delivery_a_001 = 1
            doc.save(ignore_permissions=True)
            return {"status": "valid", "checkbox": 1, "branch": branch}
        else:
            doc.update_delivery_note_type_to_delivery_a_001 = 0
            doc.save(ignore_permissions=True)
            return {"status": "invalid", "checkbox": 0, "branch": branch}

    except Exception as e:
        frappe.log_error(
            message=f"Error in check_and_update_checkbox: {str(e)}",
            title="Checkbox Update Error"
        )
        return {"status": "error", "message": str(e)}







# ======= END  Batch Processing Branch Validation on Delivery Note Creation ==============
# ===============================================================
# ===============================================================




# ===============================================================
# ===============================================================






# ===============================================================
# ===============================================================





# ===============================================================
# ===============================================================
# ======= START Sales Invoice Creation Restriction: Delivery Note Required  ==============




def validate_sales_invoice_creation(doc, method=None):
    """
    Validate that Sales Invoice can only be created from Delivery Note
    when configuration is enabled
    """
    is_enabled = frappe.db.get_single_value(
        "configuration_for_payment_entry",
        "generate_sales_invoice_only_from_delivery_note"
    )

    if not is_enabled:
        frappe.logger().info("Sales Invoice validation is disabled - allowing creation")
        return

    if not doc.is_new():
        return

    has_delivery_note = False

    if doc.items:
        for item in doc.items:
            if item.get("delivery_note"):
                has_delivery_note = True
                break

    if not has_delivery_note:
        return
        # frappe.throw(
        #     msg=_(
        #         "Sales Invoice can only be created from Delivery Note. "
        #         "This restriction is enabled in Configuration for Payment Entry. "
        #         "Please create a Delivery Note first, then generate Sales Invoice from it."
        #     ),
        #     title=_("Direct Sales Invoice Creation Not Allowed")
        # )

    frappe.logger().info(f"✅ Sales Invoice {doc.name} validated - created from Delivery Note")


@frappe.whitelist()
def check_sales_invoice_config():
    """
    Check if Sales Invoice can only be created from Delivery Note
    Returns the configuration status
    """
    try:
        is_enabled = frappe.db.get_single_value(
            "configuration_for_payment_entry",
            "generate_sales_invoice_only_from_delivery_note"
        )

        return {
            "enabled": bool(is_enabled),
            "message": "Sales Invoice must be created from Delivery Note" if is_enabled else "Direct creation allowed"
        }

    except Exception as e:
        frappe.log_error(
            message=f"Error checking Sales Invoice config: {str(e)}\n{frappe.get_traceback()}",
            title="Sales Invoice Config Check Error"
        )
        return {
            "enabled": False,
            "error": str(e)
        }


@frappe.whitelist()
def validate_sales_invoice_before_submit(docname):
    """
    Additional validation before submit
    """
    try:
        doc = frappe.get_doc("Sales Invoice", docname)

        is_enabled = frappe.db.get_single_value(
            "configuration_for_payment_entry",
            "generate_sales_invoice_only_from_delivery_note"
        )

        if not is_enabled:
            return {"status": "allowed", "message": "Validation disabled"}

        has_delivery_note = False
        delivery_notes = []

        for item in doc.items:
            if item.get("delivery_note"):
                has_delivery_note = True
                if item.delivery_note not in delivery_notes:
                    delivery_notes.append(item.delivery_note)

        if not has_delivery_note:
            return {
                "status": "blocked",
                "message": "Sales Invoice must be created from Delivery Note"
            }

        return {
            "status": "allowed",
            "delivery_notes": delivery_notes,
            "message": f"Created from Delivery Note(s): {', '.join(delivery_notes)}"
        }

    except Exception as e:
        frappe.log_error(
            message=f"Error validating Sales Invoice: {str(e)}",
            title="Sales Invoice Validation Error"
        )
        return {
            "status": "error",
            "message": str(e)
        }





# ======= END Sales Invoice Creation Restriction: Delivery Note Required  ==============
# ===============================================================
# ===============================================================




# ===============================================================
# ===============================================================



# ===============================================================
# ===============================================================







# ===============================================================
# ===============================================================





# ===============================================================
# ===============================================================
# ======= START Status (is_return): Create a payment entry from Sales Invoice 'Duplicate_4' – Cash Only ==============






@frappe.whitelist()
def create_payment_entry_from_sales_invoice_cash_is_return_duplicate_4_cash_only(doc, method=None):
    try:
        si = doc if not isinstance(doc, str) else frappe.get_doc("Sales Invoice", doc)

        if not si.is_return:
            return

        if si.select_sales_transactions_a_001 != "مبيعات نقدية":
            return

        if not si.outstanding_amount:
            return

        existing = frappe.get_all(
            "Payment Entry Reference",
            filters={"reference_doctype": "Sales Invoice", "reference_name": si.name},
            pluck="parent"
        )
        if existing:
            return existing[0]

        branch_mop_link = si.branch_link_mode_of_payment_a_002
        if not branch_mop_link:
            frappe.throw("Branch link mode of payment not found in Sales Invoice.")

        mop_name = frappe.get_value(
            "Mode of Payment",
            {"branch_link_mode_of_payment_a_001": branch_mop_link},
            "name"
        )
        if not mop_name:
            frappe.throw("No matching Mode of Payment found.")

        mop_doc = frappe.get_doc("Mode of Payment", mop_name)

        cash_account = None
        for row in (mop_doc.accounts or []):
            if row.company == si.company and row.default_account:
                cash_account = row.default_account
                break

        if not cash_account:
            frappe.throw(f"No default account found in Mode of Payment {mop_name} for company {si.company}.")

        party_account = get_party_account("Customer", si.customer, si.company)
        if not party_account:
            frappe.throw("Customer receivable (party account) not found.")

        amount = abs(si.outstanding_amount)

        pe = frappe.new_doc("Payment Entry")
        pe.company = si.company
        pe.posting_date = si.posting_date or nowdate()
        pe.mode_of_payment = mop_name
        pe.party_type = "Customer"
        pe.party = si.customer

        pe.payment_type = "Pay"
        pe.paid_from = cash_account
        pe.paid_to = party_account

        pe.party_account = party_account

        pe.paid_amount = amount
        pe.received_amount = amount

        pe.paid_from_account_currency = get_account_currency(cash_account)
        pe.paid_to_account_currency = get_account_currency(party_account)

        pe.append("references", {
            "reference_doctype": "Sales Invoice",
            "reference_name": si.name,
            "total_amount": si.grand_total,
            "outstanding_amount": si.outstanding_amount,
            "allocated_amount": si.outstanding_amount
        })

        pe.set_missing_values()
        pe.insert(ignore_permissions=True)
        pe.submit()

        return pe.name

    except Exception:
        frappe.log_error(frappe.get_traceback(), "create_payment_entry_from_sales_invoice_cash_is_return_duplicate_4_cash_only")
        raise






# ======= END  Status (is_return): Create a payment entry from Sales Invoice 'Duplicate_4' – Cash Only ==============
# ===============================================================
# ===============================================================






# ===============================================================
# ===============================================================
# ===============================================================






# ===============================================================
# ===============================================================








# ===============================================================
# ===============================================================
# ===============================================================











# ===============================================================
# ===============================================================




# ===============================================================
# ===============================================================
# ===============================================================













# =========  master_v_ =========


# ===============================================================
# ===============================================================
# ===============================================================
# ===============================================================


