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

from frappe.utils import flt, nowdate, nowtime, random_string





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
# ======= START  Description: Enable Negative Stock for a Selected Warehouse Only During Material Transfer Stock Entries ==============



# ===============================================================
# ===============================================================
# ======= SECTION 1: Enable Negative Stock for a Selected Warehouse Only ====================
# ===============================================================
# ===============================================================





# ===============================================================
# SECTION 1: Global Flags and Settings
# ===============================================================

def get_negative_stock_settings():
    """Get negative stock settings from configuration"""
    try:
        settings = frappe.get_single("configuration_for_payment_entry")
        return {
            "is_enabled": settings.enable_negative_stock_for_a_selected_warehouse_check,
            "allowed_warehouse": settings.enable_negative_stock_for_a_selected_warehouse_link
        }
    except Exception:
        return {"is_enabled": False, "allowed_warehouse": None}


def should_skip_negative_stock_validation(warehouse=None):
    """Check if negative stock validation should be skipped"""
    # Check all possible flags
    if frappe.flags.get('allow_negative_stock'):
        return True
    if frappe.flags.get('allow_negative_batch_stock'):
        return True
    if frappe.flags.get('skip_negative_stock_check'):
        return True
    if frappe.flags.get('ignore_batch_validation'):
        return True

    if warehouse:
        settings = get_negative_stock_settings()
        if settings["is_enabled"] and warehouse == settings["allowed_warehouse"]:
            return True

    return False


def set_all_negative_stock_flags():
    """Set all flags to allow negative stock"""
    frappe.flags.allow_negative_stock = True
    frappe.flags.allow_negative_batch_stock = True
    frappe.flags.skip_negative_stock_check = True
    frappe.flags.ignore_batch_validation = True
    frappe.flags.dont_raise_serial_no_not_exists = True
    frappe.flags.ignore_serial_batch_bundle_validation = True


# ===============================================================
# SECTION 2: Comprehensive Monkey Patches
# ===============================================================

_patches_applied = False


def apply_negative_batch_stock_patches():
    """Apply ALL necessary monkey patches"""
    global _patches_applied

    if _patches_applied:
        return

    # ===== Patch 1: SerialandBatchBundle =====
    try:
        from erpnext.stock.doctype.serial_and_batch_bundle.serial_and_batch_bundle import SerialandBatchBundle

        # Store original methods
        original_methods = {
            'validate_serial_and_batch_inventory': getattr(SerialandBatchBundle, 'validate_serial_and_batch_inventory',
                                                           None),
            'validate_batch_inventory': getattr(SerialandBatchBundle, 'validate_batch_inventory', None),
            'check_future_negative_batch': getattr(SerialandBatchBundle, 'check_future_negative_batch', None),
            'validate_negative_stock': getattr(SerialandBatchBundle, 'validate_negative_stock', None),
            'validate_available_qty': getattr(SerialandBatchBundle, 'validate_available_qty', None),
        }

        for method_name, original in original_methods.items():
            if original:
                setattr(SerialandBatchBundle, f'_original_{method_name}', original)

        # Patch methods
        def patched_validate_serial_and_batch_inventory(self):
            if should_skip_negative_stock_validation(getattr(self, 'warehouse', None)):
                return
            if hasattr(self, '_original_validate_serial_and_batch_inventory'):
                return self._original_validate_serial_and_batch_inventory()

        def patched_validate_batch_inventory(self):
            if should_skip_negative_stock_validation(getattr(self, 'warehouse', None)):
                return
            if hasattr(self, '_original_validate_batch_inventory'):
                return self._original_validate_batch_inventory()

        def patched_check_future_negative_batch(self, *args, **kwargs):
            if should_skip_negative_stock_validation(getattr(self, 'warehouse', None)):
                return
            if hasattr(self, '_original_check_future_negative_batch'):
                return self._original_check_future_negative_batch(*args, **kwargs)

        def patched_validate_negative_stock(self, *args, **kwargs):
            if should_skip_negative_stock_validation(getattr(self, 'warehouse', None)):
                return
            if hasattr(self, '_original_validate_negative_stock'):
                return self._original_validate_negative_stock(*args, **kwargs)

        def patched_validate_available_qty(self, *args, **kwargs):
            if should_skip_negative_stock_validation(getattr(self, 'warehouse', None)):
                return
            if hasattr(self, '_original_validate_available_qty'):
                return self._original_validate_available_qty(*args, **kwargs)

        SerialandBatchBundle.validate_serial_and_batch_inventory = patched_validate_serial_and_batch_inventory
        SerialandBatchBundle.validate_batch_inventory = patched_validate_batch_inventory
        SerialandBatchBundle.check_future_negative_batch = patched_check_future_negative_batch
        SerialandBatchBundle.validate_negative_stock = patched_validate_negative_stock
        SerialandBatchBundle.validate_available_qty = patched_validate_available_qty

    except Exception as e:
        frappe.log_error(f"Error patching SerialandBatchBundle: {e}", "Negative Stock Patch")

    # ===== Patch 2: Stock Ledger =====
    try:
        from erpnext.stock import stock_ledger as sl

        if hasattr(sl, 'validate_negative_qty_in_future_sle'):
            sl._original_validate_negative_qty_in_future_sle = sl.validate_negative_qty_in_future_sle

            def patched_validate_negative(*args, **kwargs):
                if should_skip_negative_stock_validation():
                    return
                return sl._original_validate_negative_qty_in_future_sle(*args, **kwargs)

            sl.validate_negative_qty_in_future_sle = patched_validate_negative

        # Patch the NegativeBatchError class
        if hasattr(sl, 'NegativeStockError'):
            sl._original_NegativeStockError = sl.NegativeStockError

    except Exception as e:
        frappe.log_error(f"Error patching stock_ledger: {e}", "Negative Stock Patch")

    # ===== Patch 3: update_entries_after class =====
    try:
        from erpnext.stock.stock_ledger import update_entries_after

        if hasattr(update_entries_after, 'validate_negative_qty_in_future_sle'):
            original = update_entries_after.validate_negative_qty_in_future_sle
            update_entries_after._original_validate = original

            def patched_class_validate(self, *args, **kwargs):
                if should_skip_negative_stock_validation(getattr(self, 'warehouse', None)):
                    return
                return self._original_validate(*args, **kwargs)

            update_entries_after.validate_negative_qty_in_future_sle = patched_class_validate

        if hasattr(update_entries_after, 'raise_exceptions'):
            original_raise = update_entries_after.raise_exceptions
            update_entries_after._original_raise_exceptions = original_raise

            def patched_raise_exceptions(self):
                if should_skip_negative_stock_validation(getattr(self, 'warehouse', None)):
                    return
                return self._original_raise_exceptions()

            update_entries_after.raise_exceptions = patched_raise_exceptions

    except Exception as e:
        frappe.log_error(f"Error patching update_entries_after: {e}", "Negative Stock Patch")

    # ===== Patch 4: Batch module =====
    try:
        from erpnext.stock.doctype.batch import batch as batch_module

        if hasattr(batch_module, 'validate_batch_qty'):
            batch_module._original_validate_batch_qty = batch_module.validate_batch_qty

            def patched_validate_batch_qty(*args, **kwargs):
                if should_skip_negative_stock_validation():
                    return True
                return batch_module._original_validate_batch_qty(*args, **kwargs)

            batch_module.validate_batch_qty = patched_validate_batch_qty

    except Exception as e:
        pass

    # ===== Patch 5: Frappe throw for specific message =====
    try:
        original_throw = frappe.throw

        def patched_throw(msg, *args, **kwargs):
            if should_skip_negative_stock_validation():
                # Check if this is a negative stock error
                msg_str = str(msg) if msg else ""
                if any(x in msg_str for x in ['negative stock', 'Negative Stock', 'has negative stock']):
                    frappe.log_error(f"Suppressed negative stock error: {msg}", "Negative Stock Suppressed")
                    return
            return original_throw(msg, *args, **kwargs)

        if not hasattr(frappe, '_original_throw'):
            frappe._original_throw = original_throw
            frappe.throw = patched_throw

    except Exception as e:
        pass

    _patches_applied = True
    frappe.log_error("All negative stock patches applied successfully", "Negative Stock Patch")


# ===============================================================
# SECTION 3: Stock Entry Hooks
# ===============================================================

def is_negative_stock_allowed_for_doc(doc):
    """Check if negative stock is allowed for this Stock Entry"""
    if doc.stock_entry_type != "Material Transfer":
        return False

    settings = get_negative_stock_settings()
    if not settings["is_enabled"]:
        return False

    allowed_warehouse = settings["allowed_warehouse"]
    if not allowed_warehouse:
        return False

    for item in doc.items:
        source_warehouse = item.s_warehouse or doc.from_warehouse
        if source_warehouse == allowed_warehouse:
            return True

    return False


def before_validate_stock_entry(doc, method):
    """Hook before validation - set flags early"""
    if is_negative_stock_allowed_for_doc(doc):
        set_all_negative_stock_flags()
        apply_negative_batch_stock_patches()
        doc.flags.allow_negative_stock = True
        doc.flags.ignore_validate = True


def validate_and_allow_negative_stock(doc, method):
    """Allow negative stock for Material Transfer from specific warehouse"""
    if is_negative_stock_allowed_for_doc(doc):
        set_all_negative_stock_flags()
        apply_negative_batch_stock_patches()

        doc.flags.allow_negative_stock = True
        doc.flags.allow_negative_batch_stock = True
        doc.flags.ignore_validate = True

        # Set on each item
        for item in doc.items:
            if item.serial_and_batch_bundle:
                try:
                    bundle = frappe.get_doc("Serial and Batch Bundle", item.serial_and_batch_bundle)
                    bundle.flags.allow_negative_stock = True
                    bundle.flags.ignore_validate = True
                except Exception:
                    pass

        settings = get_negative_stock_settings()
        frappe.msgprint(
            _("⚠️ تحذير: سيتم السماح بالمخزون السالب من مخزن <b>{0}</b>").format(settings["allowed_warehouse"]),
            alert=True,
            indicator="orange"
        )


def skip_serial_batch_for_negative_stock(doc, method):
    """Skip Serial/Batch validation for negative stock"""
    if is_negative_stock_allowed_for_doc(doc):
        set_all_negative_stock_flags()

        for item in doc.items:
            if item.serial_and_batch_bundle:
                update_bundle_flags(item.serial_and_batch_bundle)


def update_bundle_flags(bundle_name):
    """Update Serial and Batch Bundle to skip validation"""
    try:
        if frappe.db.exists("Serial and Batch Bundle", bundle_name):
            frappe.db.set_value(
                "Serial and Batch Bundle",
                bundle_name,
                {
                    "flags": json.dumps({
                        "allow_negative_stock": True,
                        "ignore_validate": True
                    })
                },
                update_modified=False
            )
    except Exception as e:
        frappe.log_error(f"Error updating bundle flags: {e}")


def create_dummy_batch_for_negative_stock(doc, method):
    """Create Batch for negative stock items"""
    if not is_negative_stock_allowed_for_doc(doc):
        return

    set_all_negative_stock_flags()
    apply_negative_batch_stock_patches()


# ===============================================================
# SECTION 4: Serial and Batch Bundle Hook
# ===============================================================

def allow_negative_batch_in_bundle(doc, method):
    """Hook for Serial and Batch Bundle - allow negative stock"""
    if should_skip_negative_stock_validation(doc.warehouse):
        doc.flags.ignore_validate = True
        doc.flags.skip_batch_qty_validation = True
        doc.flags.allow_negative_stock = True
        doc.flags.ignore_permissions = True

        # Skip all validation methods
        doc.validate_serial_and_batch_inventory = lambda: None
        doc.validate_batch_inventory = lambda: None
        doc.check_future_negative_batch = lambda *args, **kwargs: None
        doc.validate_negative_stock = lambda *args, **kwargs: None
        doc.validate_available_qty = lambda *args, **kwargs: None

        return


def before_validate_serial_batch_bundle(doc, method):
    """Before validate hook for Serial and Batch Bundle"""
    if should_skip_negative_stock_validation(doc.warehouse):
        set_all_negative_stock_flags()
        apply_negative_batch_stock_patches()

        # Override validation methods on this instance
        doc.validate_serial_and_batch_inventory = lambda: None
        doc.validate_batch_inventory = lambda: None
        doc.check_future_negative_batch = lambda *args, **kwargs: None
        doc.validate_negative_stock = lambda *args, **kwargs: None


def before_insert_serial_batch_bundle(doc, method):
    """Before insert hook for Serial and Batch Bundle"""
    if should_skip_negative_stock_validation(doc.warehouse):
        set_all_negative_stock_flags()
        doc.flags.ignore_validate = True


# ===============================================================
# SECTION 6: Auto Create Batch and Bundle for Negative Stock
# ===============================================================

def get_or_create_batch_for_negative_stock(item_code, warehouse):
    """Get existing batch or create new one for negative stock transfer"""

    # First, try to find any existing batch for this item (even with zero qty)
    existing_batch = frappe.db.sql("""
        SELECT b.name, b.batch_id
        FROM `tabBatch` b
        WHERE b.item = %s 
        AND b.disabled = 0
        AND (b.expiry_date IS NULL OR b.expiry_date >= CURDATE())
        ORDER BY b.creation DESC
        LIMIT 1
    """, item_code, as_dict=True)

    if existing_batch:
        return existing_batch[0].name

    # Create new batch
    try:
        batch_id = f"NEG-{item_code[:20]}-{frappe.generate_hash(length=6)}"

        batch_doc = frappe.get_doc({
            "doctype": "Batch",
            "batch_id": batch_id,
            "item": item_code,
            "manufacturing_date": nowdate(),
            "batch_qty": 0  # Will be negative after transfer
        })

        batch_doc.flags.ignore_permissions = True
        batch_doc.flags.ignore_validate = True
        batch_doc.insert(ignore_permissions=True)
        frappe.db.commit()

        frappe.msgprint(
            _("تم إنشاء Batch جديد: <b>{0}</b> للصنف {1}").format(batch_id, item_code),
            alert=True,
            indicator="blue"
        )

        return batch_doc.name

    except Exception as e:
        frappe.log_error(f"Error creating batch for {item_code}: {e}", "Negative Stock Batch Creation")
        return None


def create_serial_batch_bundle_for_negative_stock(item_code, warehouse, qty, batch_no, voucher_type, voucher_no):
    """Create Serial and Batch Bundle for negative stock transfer"""
    try:
        set_all_negative_stock_flags()

        # Check if bundle already exists for this voucher
        existing_bundle = frappe.db.get_value(
            "Serial and Batch Bundle",
            {
                "voucher_type": voucher_type,
                "voucher_no": voucher_no,
                "item_code": item_code,
                "warehouse": warehouse,
                "docstatus": ["!=", 2]
            },
            "name"
        )

        if existing_bundle:
            return existing_bundle

        bundle = frappe.new_doc("Serial and Batch Bundle")
        bundle.item_code = item_code
        bundle.warehouse = warehouse
        bundle.type_of_transaction = "Outward"
        bundle.voucher_type = voucher_type
        bundle.voucher_no = voucher_no
        bundle.posting_date = nowdate()
        bundle.posting_time = nowtime()
        bundle.has_batch_no = 1
        bundle.has_serial_no = 0

        # Add batch entry with negative qty
        bundle.append("entries", {
            "batch_no": batch_no,
            "qty": flt(qty) * -1,  # Negative for outward
            "warehouse": warehouse
        })

        # Set all flags to skip validation
        bundle.flags.ignore_permissions = True
        bundle.flags.ignore_validate = True
        bundle.flags.skip_batch_qty_validation = True
        bundle.flags.allow_negative_stock = True
        bundle.flags.allow_negative_batch_stock = True

        # Override validation methods
        bundle.validate_serial_and_batch_inventory = lambda: None
        bundle.validate_batch_inventory = lambda: None
        bundle.check_future_negative_batch = lambda *args, **kwargs: None
        bundle.validate_negative_stock = lambda *args, **kwargs: None
        bundle.validate_available_qty = lambda *args, **kwargs: None

        bundle.insert(ignore_permissions=True)
        frappe.db.commit()

        return bundle.name

    except Exception as e:
        frappe.log_error(f"Error creating bundle for {item_code}: {e}", "Negative Stock Bundle Creation")
        return None


def create_inward_bundle_for_target_warehouse(item_code, warehouse, qty, batch_no, voucher_type, voucher_no):
    """Create Serial and Batch Bundle for target warehouse (inward)"""
    try:
        set_all_negative_stock_flags()

        bundle = frappe.new_doc("Serial and Batch Bundle")
        bundle.item_code = item_code
        bundle.warehouse = warehouse
        bundle.type_of_transaction = "Inward"
        bundle.voucher_type = voucher_type
        bundle.voucher_no = voucher_no
        bundle.posting_date = nowdate()
        bundle.posting_time = nowtime()
        bundle.has_batch_no = 1
        bundle.has_serial_no = 0

        bundle.append("entries", {
            "batch_no": batch_no,
            "qty": flt(qty),  # Positive for inward
            "warehouse": warehouse
        })

        bundle.flags.ignore_permissions = True
        bundle.flags.ignore_validate = True
        bundle.flags.allow_negative_stock = True

        bundle.insert(ignore_permissions=True)
        frappe.db.commit()

        return bundle.name

    except Exception as e:
        frappe.log_error(f"Error creating inward bundle: {e}", "Negative Stock Bundle Creation")
        return None


def prepare_batch_items_for_negative_stock(doc, method):
    """Prepare batch items before validation - create batches and bundles"""
    if not is_negative_stock_allowed_for_doc(doc):
        return

    set_all_negative_stock_flags()
    apply_negative_batch_stock_patches()

    settings = get_negative_stock_settings()
    allowed_warehouse = settings["allowed_warehouse"]

    for item in doc.items:
        source_warehouse = item.s_warehouse or doc.from_warehouse
        target_warehouse = item.t_warehouse or doc.to_warehouse

        # Only process items from allowed warehouse
        if source_warehouse != allowed_warehouse:
            continue

        try:
            item_doc = frappe.get_cached_doc("Item", item.item_code)

            # Check if item requires batch
            if item_doc.has_batch_no:
                # Skip if bundle already exists
                if item.serial_and_batch_bundle:
                    continue

                # Get or create batch
                batch_no = get_or_create_batch_for_negative_stock(item.item_code, source_warehouse)

                if batch_no:
                    # Create outward bundle for source warehouse
                    outward_bundle = create_serial_batch_bundle_for_negative_stock(
                        item_code=item.item_code,
                        warehouse=source_warehouse,
                        qty=item.qty,
                        batch_no=batch_no,
                        voucher_type="Stock Entry",
                        voucher_no=doc.name or "Draft"
                    )

                    if outward_bundle:
                        item.serial_and_batch_bundle = outward_bundle
                        item.batch_no = batch_no

                        frappe.msgprint(
                            _("تم إنشاء Bundle للصنف {0} مع Batch {1}").format(item.item_code, batch_no),
                            alert=True,
                            indicator="green"
                        )

        except Exception as e:
            frappe.log_error(f"Error preparing batch for item {item.item_code}: {e}")


def auto_create_bundles_on_save(doc, method):
    """Auto create bundles when saving stock entry"""
    if not is_negative_stock_allowed_for_doc(doc):
        return

    set_all_negative_stock_flags()

    settings = get_negative_stock_settings()
    allowed_warehouse = settings["allowed_warehouse"]

    items_updated = False

    for item in doc.items:
        source_warehouse = item.s_warehouse or doc.from_warehouse

        if source_warehouse != allowed_warehouse:
            continue

        try:
            item_doc = frappe.get_cached_doc("Item", item.item_code)

            if item_doc.has_batch_no and not item.serial_and_batch_bundle:
                batch_no = get_or_create_batch_for_negative_stock(item.item_code, source_warehouse)

                if batch_no:
                    bundle_name = create_serial_batch_bundle_for_negative_stock(
                        item_code=item.item_code,
                        warehouse=source_warehouse,
                        qty=item.qty,
                        batch_no=batch_no,
                        voucher_type="Stock Entry",
                        voucher_no=doc.name
                    )

                    if bundle_name:
                        frappe.db.set_value(
                            "Stock Entry Detail",
                            item.name,
                            "serial_and_batch_bundle",
                            bundle_name,
                            update_modified=False
                        )
                        items_updated = True

        except Exception as e:
            frappe.log_error(f"Error in auto_create_bundles: {e}")

    if items_updated:
        frappe.db.commit()


# ===============================================================
# Update the create_dummy_batch_for_negative_stock function
# ===============================================================

def create_dummy_batch_for_negative_stock(doc, method):
    """Create Batch and Bundle for negative stock items before submit"""
    if not is_negative_stock_allowed_for_doc(doc):
        return

    set_all_negative_stock_flags()
    apply_negative_batch_stock_patches()

    settings = get_negative_stock_settings()
    allowed_warehouse = settings["allowed_warehouse"]

    for item in doc.items:
        source_warehouse = item.s_warehouse or doc.from_warehouse

        if source_warehouse != allowed_warehouse:
            continue

        try:
            item_doc = frappe.get_cached_doc("Item", item.item_code)

            if item_doc.has_batch_no:
                if not item.serial_and_batch_bundle:
                    # Get or create batch
                    batch_no = get_or_create_batch_for_negative_stock(item.item_code, source_warehouse)

                    if batch_no:
                        # Create bundle
                        bundle_name = create_serial_batch_bundle_for_negative_stock(
                            item_code=item.item_code,
                            warehouse=source_warehouse,
                            qty=item.qty,
                            batch_no=batch_no,
                            voucher_type="Stock Entry",
                            voucher_no=doc.name
                        )

                        if bundle_name:
                            item.serial_and_batch_bundle = bundle_name
                            item.db_update()

        except Exception as e:
            frappe.log_error(f"Error creating batch for {item.item_code}: {e}")

    frappe.db.commit()

# ===============================================================
# SECTION 5: API Functions
# ===============================================================

@frappe.whitelist()
def check_negative_stock_permission(from_warehouse, stock_entry_type):
    """API to check if negative stock is allowed"""
    if stock_entry_type != "Material Transfer":
        return {
            "allowed": False,
            "message": "المخزون السالب مسموح فقط في Material Transfer"
        }

    settings = get_negative_stock_settings()

    if not settings["is_enabled"]:
        return {
            "allowed": False,
            "message": "إعداد المخزون السالب غير مفعل"
        }

    allowed_warehouse = settings["allowed_warehouse"]

    if from_warehouse == allowed_warehouse:
        return {
            "allowed": True,
            "message": f"مسموح بالمخزون السالب من مخزن {allowed_warehouse}",
            "allowed_warehouse": allowed_warehouse
        }
    else:
        return {
            "allowed": False,
            "message": f"المخزون السالب مسموح فقط من مخزن {allowed_warehouse}",
            "allowed_warehouse": allowed_warehouse
        }


@frappe.whitelist()
def get_allowed_negative_stock_warehouse():
    """Get allowed warehouse for negative stock"""
    settings = get_negative_stock_settings()
    return {
        "is_enabled": settings["is_enabled"],
        "allowed_warehouse": settings["allowed_warehouse"] if settings["is_enabled"] else None
    }


@frappe.whitelist()
def check_item_stock_availability(item_code, warehouse, required_qty):
    """Check item stock availability"""
    actual_qty = frappe.db.get_value(
        "Bin",
        {"item_code": item_code, "warehouse": warehouse},
        "actual_qty"
    ) or 0

    required_qty = flt(required_qty)
    actual_qty = flt(actual_qty)

    is_negative = required_qty > actual_qty
    shortage = required_qty - actual_qty if is_negative else 0

    return {
        "item_code": item_code,
        "warehouse": warehouse,
        "actual_qty": actual_qty,
        "required_qty": required_qty,
        "is_negative": is_negative,
        "shortage": shortage
    }


@frappe.whitelist()
def force_submit_stock_entry(docname):
    """Force submit a stock entry with negative stock"""
    try:
        set_all_negative_stock_flags()
        apply_negative_batch_stock_patches()

        # Temporarily enable in Stock Settings
        frappe.db.set_single_value("Stock Settings", "allow_negative_stock", 1)

        doc = frappe.get_doc("Stock Entry", docname)
        doc.flags.allow_negative_stock = True
        doc.flags.ignore_validate = True

        # Override validation on items
        for item in doc.items:
            if item.serial_and_batch_bundle:
                try:
                    bundle = frappe.get_doc("Serial and Batch Bundle", item.serial_and_batch_bundle)
                    bundle.flags.ignore_validate = True
                    bundle.validate_serial_and_batch_inventory = lambda: None
                    bundle.validate_batch_inventory = lambda: None
                except Exception:
                    pass

        doc.submit()

        # Reset
        frappe.db.set_single_value("Stock Settings", "allow_negative_stock", 0)

        return {"success": True, "message": "تم الإرسال بنجاح"}

    except Exception as e:
        frappe.db.set_single_value("Stock Settings", "allow_negative_stock", 0)
        return {"success": False, "message": str(e)}


# Apply patches on module load
apply_negative_batch_stock_patches()


@frappe.whitelist()
def prepare_bundles_before_submit(docname):
    """Prepare bundles for items before submit"""
    try:
        set_all_negative_stock_flags()
        apply_negative_batch_stock_patches()

        doc = frappe.get_doc("Stock Entry", docname)

        if not is_negative_stock_allowed_for_doc(doc):
            return {"success": False, "message": "Not a valid negative stock transfer"}

        settings = get_negative_stock_settings()
        allowed_warehouse = settings["allowed_warehouse"]

        bundles_created = 0

        for item in doc.items:
            source_warehouse = item.s_warehouse or doc.from_warehouse

            if source_warehouse != allowed_warehouse:
                continue

            if item.serial_and_batch_bundle:
                continue

            try:
                item_doc = frappe.get_cached_doc("Item", item.item_code)

                if item_doc.has_batch_no:
                    batch_no = get_or_create_batch_for_negative_stock(item.item_code, source_warehouse)

                    if batch_no:
                        bundle_name = create_serial_batch_bundle_for_negative_stock(
                            item_code=item.item_code,
                            warehouse=source_warehouse,
                            qty=item.qty,
                            batch_no=batch_no,
                            voucher_type="Stock Entry",
                            voucher_no=doc.name
                        )

                        if bundle_name:
                            frappe.db.set_value(
                                "Stock Entry Detail",
                                item.name,
                                "serial_and_batch_bundle",
                                bundle_name,
                                update_modified=False
                            )
                            bundles_created += 1

            except Exception as e:
                frappe.log_error(f"Error preparing bundle for {item.item_code}: {e}")

        if bundles_created > 0:
            frappe.db.commit()
            return {
                "success": True,
                "message": f"Created {bundles_created} bundles",
                "count": bundles_created
            }

        return {"success": True, "message": "No bundles needed"}

    except Exception as e:
        frappe.log_error(f"Error in prepare_bundles_before_submit: {e}")
        return {"success": False, "message": str(e)}



# ===============================================================
# ===============================================================
# ======= SECTION 2: Fix Basic Rate in Material Transfer ====================
# ===============================================================
# ===============================================================




def get_fix_rate_settings():
    settings = frappe.get_single("configuration_for_payment_entry")
    return {
        "is_enabled": getattr(settings, 'enable_fix_basic_rate_in_material_transfer', 0)
    }


@frappe.whitelist()
def get_fix_rate_status():
    settings = get_fix_rate_settings()
    return settings


@frappe.whitelist()
def apply_saved_rates(docname, rates_json):
    """
     Stock Entry
     JavaScript
    """
    settings = get_fix_rate_settings()
    if not settings["is_enabled"]:
        return {"success": False, "message": "الميزة غير مفعلة"}

    try:
        rates = json.loads(rates_json) if isinstance(rates_json, str) else rates_json
    except:
        return {"success": False, "message": "خطأ في البيانات"}

    if not rates:
        return {"success": False, "message": "لا توجد أسعار للتطبيق"}

    doc = frappe.get_doc("Stock Entry", docname)

    if doc.docstatus != 0:
        return {"success": False, "message": "لا يمكن تعديل مستند مرسل"}

    updated_count = 0

    for item in doc.items:
        item_key = item.name

        rate_data = None

        if item_key in rates:
            rate_data = rates[item_key]
        else:
            for key, data in rates.items():
                if data.get('item_code') == item.item_code and data.get('idx') == item.idx:
                    rate_data = data
                    break

        if rate_data and flt(rate_data.get('basic_rate', 0)) > 0:
            new_rate = flt(rate_data['basic_rate'])
            new_amount = flt(item.qty) * new_rate

            frappe.db.set_value(
                'Stock Entry Detail',
                item.name,
                {
                    'basic_rate': new_rate,
                    'amount': new_amount,
                    'valuation_rate': new_rate
                },
                update_modified=False
            )
            updated_count += 1

    if updated_count > 0:
        update_stock_entry_totals(docname)
        frappe.db.commit()

        return {
            "success": True,
            "message": f"تم تحديث {updated_count} صنف",
            "updated_count": updated_count
        }

    return {"success": False, "message": "لم يتم تحديث أي صنف"}


@frappe.whitelist()
def update_single_item_rate(docname, item_name, rate):
    """
    """
    settings = get_fix_rate_settings()
    if not settings["is_enabled"]:
        return {"success": False, "message": "الميزة غير مفعلة"}

    rate = flt(rate)
    if rate <= 0:
        return {"success": False, "message": "السعر يجب أن يكون أكبر من صفر"}

    doc = frappe.get_doc("Stock Entry", docname)

    if doc.docstatus != 0:
        return {"success": False, "message": "لا يمكن تعديل مستند مرسل"}

    item_found = False
    for item in doc.items:
        if item.name == item_name:
            frappe.db.set_value(
                'Stock Entry Detail',
                item.name,
                {
                    'basic_rate': rate,
                    'amount': flt(item.qty) * rate,
                    'valuation_rate': rate
                },
                update_modified=False
            )
            item_found = True
            break

    if item_found:
        update_stock_entry_totals(docname)
        frappe.db.commit()
        return {"success": True, "message": "تم تحديث السعر"}

    return {"success": False, "message": "الصنف غير موجود"}


def update_stock_entry_totals(docname):
    """
     Stock Entry
    """
    total_outgoing = frappe.db.sql("""
        SELECT COALESCE(SUM(amount), 0)
        FROM `tabStock Entry Detail` 
        WHERE parent = %s AND s_warehouse IS NOT NULL AND s_warehouse != ''
    """, docname)[0][0] or 0

    total_incoming = frappe.db.sql("""
        SELECT COALESCE(SUM(amount), 0)
        FROM `tabStock Entry Detail` 
        WHERE parent = %s AND t_warehouse IS NOT NULL AND t_warehouse != ''
    """, docname)[0][0] or 0

    frappe.db.set_value('Stock Entry', docname, {
        'total_outgoing_value': flt(total_outgoing),
        'total_incoming_value': flt(total_incoming),
        'value_difference': flt(total_incoming) - flt(total_outgoing)
    }, update_modified=False)







# ======= END  Description: Enable Negative Stock for a Selected Warehouse Only During Material Transfer Stock Entries  ==============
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


