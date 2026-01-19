frappe.ui.form.on("Sales Invoice", {
    on_submit: function(frm) {
        if (frm.doc.mode_of_payment_a_001 === "نقداً" || frm.doc.mode_of_payment_a_001 === "فيزا") {
            frm.reload_doc();
        }
    }
});



// =========================================



frappe.ui.form.on("Sales Invoice", {
    on_submit: function(frm) {
        if (frm.doc.select_sales_transactions_a_001 === "مبيعات نقدية") {
            frm.reload_doc();
        }
    }
});



// =========================================




//frappe.ui.form.on("Sales Invoice", {
//    onload: function(frm) {
//        if (frm.doc.docstatus === 0) {
////        if (frm.doc.docstatus === 0 && frm.doc.stock_entry_type === 'Manufacture' && frm.doc.bom_check === 1) {
//            frm.add_custom_button(__('Payment Entry Test 001'), function() {
//                frappe.call({
//                    method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.create_print_msg",
//                    args: {
//                        "doc": frm.doc.name,
//                    },
//                    callback: function(response) {
//                        if (response.message) {
//                            frappe.show_alert({
//                                message: __(response.message),
//                                indicator: 'green'
//                            });
//                            frm.reload_doc();
//                            // frm.refresh();
//                        }
//                        frm.reload_doc();
//                    }
//                });
//            }).addClass('btn-warning').css({
//                'color': 'white',
//                'font-weight': 'bold',
//                'background-color': '#274472'
//            });
//        }
//    },
//});




// ==============================================
// ==============================================



// -------- START Purchase Receipt Doctype that opens a dialog to add batch numbers manually or via CSV  ---------


// -----------------------  A_002   ---------------------------


frappe.ui.form.on('Purchase Receipt', {
    onload: function (frm) {
        add_batch_button(frm);
    },
    refresh: function (frm) {
        add_batch_button(frm);
    }
});

function add_batch_button(frm) {
    if (frm.doc.docstatus === 1) return;

    frm.add_custom_button(__('Add Batch Nos'), () => {
        const items = frm.doc.items || [];
        if (items.length === 0) {
            frappe.msgprint(__('Please add items to the Purchase Receipt before adding batch numbers.'));
            return;
        }

        const dialog = new frappe.ui.Dialog({
            title: __('Add Batch Numbers'),
            fields: [
                {
                    label: __('Item Code'),
                    fieldname: 'item_code',
                    fieldtype: 'Select',
                    options: items.map(item => item.item_code),
                    reqd: 1,
                    onchange: function () {
                        const selected_item = items.find(item => item.item_code === dialog.get_value('item_code'));
                        if (selected_item) {
                            dialog.set_value('warehouse', selected_item.warehouse);
                        }
                    }
                },
                {
                    label: __('Warehouse'),
                    fieldname: 'warehouse',
                    fieldtype: 'Link',
                    options: 'Warehouse',
                    reqd: 1,
                    read_only: 1
                },
                {
                    fieldname: 'paste_area',
                    label: __('Paste Batch No and Quantity (tab or comma separated)'),
                    fieldtype: 'Code',
                    options: 'text',
                    description: __('Example: BN001[TAB]10 or BN001,10 on each line')
                },
                {
                    fieldtype: 'Button',
                    label: __('Convert to Table'),
                    fieldname: 'convert_btn',
                    click: function () {
                        const text = dialog.get_value('paste_area');
                        const lines = text.split('\n');
                        const entries = [];

                        for (const line of lines) {
                            const parts = line.includes('\t') ? line.split('\t') : line.split(',');
                            if (parts.length >= 2) {
                                const batch_no = parts[0].trim();
                                const quantity = parseFloat(parts[1].replace(',', '').trim());
                                if (batch_no && !isNaN(quantity)) {
                                    entries.push({ batch_no, quantity });
                                }
                            }
                        }

                        dialog.fields_dict.entries.df.data = entries;
                        dialog.fields_dict.entries.grid.refresh();
                    }
                },
                {
                    fieldtype: 'Table',
                    fieldname: 'entries',
                    label: __('Batch Details'),
                    fields: [
                        {
                            fieldname: 'batch_no',
                            label: __('Batch No'),
                            fieldtype: 'Data',
                            in_list_view: 1,
                            reqd: 1
                        },
                        {
                            fieldname: 'quantity',
                            label: __('Quantity'),
                            fieldtype: 'Float',
                            in_list_view: 1,
                            reqd: 1
                        }
                    ],
                    data: [],
                    cannot_add_rows: false
                }
            ],
            primary_action_label: __('Save'),
            primary_action(values) {
                if (!values.entries || values.entries.length === 0) {
                    frappe.msgprint(__('Please add at least one row to the Batch Details table.'));
                    return;
                }

                frappe.call({
                    method: 'payment_entry_test_001.payment_entry_test_001.payment_entry_py.save_batch_details',
                    args: {
                        batch_details: JSON.stringify(values.entries),
                        item_code: values.item_code,
                        warehouse: values.warehouse,
                        purchase_receipt: frm.doc.name
                    },
                    callback: function (r) {
                        if (r.message) {
                            frappe.show_alert({
                                message: __('Batch Details Saved'),
                                indicator: 'green'
                            });
                            dialog.hide();
                            frm.reload_doc();
                        }
                    }
                });
            }
        });

        dialog.show();
    }).addClass('btn-warning').css({
        'color': 'white',
        'font-weight': 'bold',
        'background-color': '#274472'
    });
}







// -----------------------  A_002   ---------------------------


//// -----------------------  A_001   ---------------------------
//
//// payment_entry_test_001.payment_entry_test_001.payment_entry_py.
//
////  dialog.get_primary_btn().hide();
//
//
//frappe.ui.form.on('Purchase Receipt', {
//    onload: function (frm) {
//        add_batch_button(frm);
//    },
//    refresh: function (frm) {
//        add_batch_button(frm);
//    }
//
//});
//
//function add_batch_button(frm) {
//
//    if (frm.doc.docstatus === 1) {
//        return;
//    }
//    frm.add_custom_button(__('Add Batch Nos'), () => {
//        const items = frm.doc.items || [];
//        if (items.length === 0) {
//            frappe.msgprint(__('Please add items to the Purchase Receipt before adding batch numbers.'));
//            return;
//        }
//
//        const dialog = new frappe.ui.Dialog({
//            title: __('Add Batch Numbers'),
//            fields: [
//                {
//                    label: __('Item Code'),
//                    fieldname: 'item_code',
//                    fieldtype: 'Select',
//                    options: items.map((item) => item.item_code),
//                    reqd: 1,
//                    onchange: function () {
//                        const selected_item_code = dialog.get_value('item_code');
//                        const selected_item = items.find((item) => item.item_code === selected_item_code);
//                        if (selected_item) {
//                            dialog.set_value('warehouse', selected_item.warehouse);
//                        }
//                    }
//                },
//                {
//                    label: __('Warehouse'),
//                    fieldname: 'warehouse',
//                    fieldtype: 'Link',
//                    options: 'Warehouse',
//                    reqd: 1,
//                    read_only: 1
//                },
//                {
//                    fieldtype: 'Table',
//                    fieldname: 'entries',
//                    label: __('Batch Details'),
//                    fields: [
//                        {
//                            fieldname: 'batch_no',
//                            label: __('Batch No'),
//                            fieldtype: 'Data',
//                            in_list_view: 1,
//                            reqd: 1
//                        },
//                        {
//                            fieldname: 'quantity',
//                            label: __('Quantity'),
//                            fieldtype: 'Float',
//                            in_list_view: 1,
//                            reqd: 1
//                        }
//                    ],
//                    data: [],
//                    cannot_add_rows: false
//                }
//            ],
//            primary_action_label: __('Save'),
//            primary_action(values) {
//                if (!values.entries || values.entries.length === 0) {
//                    frappe.msgprint(__('Please add at least one row to the Batch Details table.'));
//                    return;
//                }
//
//                frappe.call({
//                    method: 'payment_entry_test_001.payment_entry_test_001.payment_entry_py.save_batch_details',
//                    args: {
//                        batch_details: JSON.stringify(values.entries),
//                        item_code: values.item_code,
//                        warehouse: values.warehouse,
//                        purchase_receipt: frm.doc.name
//                    },
//                    callback: function (r) {
//                        if (r.message) {
////                                frappe.msgprint(__('Batch Details Saved'));
//
//                            frappe.show_alert({
//                                message: __('Batch Details Saved'),
//                                indicator: 'green'
//                            });
//                            dialog.hide();
//                            frm.reload_doc();
//                        }
//                    }
//                });
//            }
//        });
//
//        dialog.show();
//    }).addClass('btn-warning').css({
//        'color': 'white',
//        'font-weight': 'bold',
//        'background-color': '#274472'
//    });
//}
//
//
//
//// -----------------------  A_001   ---------------------------
//
//
//// -------------------------------------------



//frappe.ui.form.on('Purchase Receipt', {
//    refresh: function (frm) {
//        frm.add_custom_button(__('Add Batch Nos'), () => {
//            const items = frm.doc.items || [];
//            if (items.length === 0) {
//                frappe.msgprint(__('Please add items to the Purchase Receipt before adding batch numbers.'));
//                return;
//            }
//
//            const dialog = new frappe.ui.Dialog({
//                title: __('Add Batch Numbers'),
//                fields: [
//                    {
//                        label: __('Item Code'),
//                        fieldname: 'item_code',
//                        fieldtype: 'Select',
//                        options: items.map((item) => item.item_code),
//                        reqd: 1,
//                        onchange: function () {
//                            const selected_item_code = dialog.get_value('item_code');
//                            const selected_item = items.find((item) => item.item_code === selected_item_code);
//                            if (selected_item) {
//                                dialog.set_value('warehouse', selected_item.warehouse);
//                            }
//                        }
//                    },
//                    {
//                        label: __('Warehouse'),
//                        fieldname: 'warehouse',
//                        fieldtype: 'Link',
//                        options: 'Warehouse',
//                        reqd: 1,
//                        read_only: 1
//                    },
//                    {
//                        fieldtype: 'Table',
//                        fieldname: 'entries',
//                        label: __('Batch Details'),
//                        fields: [
//                            {
//                                fieldname: 'batch_no',
//                                label: __('Batch No'),
//                                fieldtype: 'Data',
//                                in_list_view: 1,
//                                reqd: 1
//                            },
//                            {
//                                fieldname: 'quantity',
//                                label: __('Quantity'),
//                                fieldtype: 'Float',
//                                in_list_view: 1,
//                                reqd: 1
//                            }
//                        ],
//                        data: [],
//                        cannot_add_rows: false
//                    }
//                ]
//            });
//
//            dialog.set_primary_action(__('Save'), function () {
//                const values = dialog.get_values();
//                if (!values.entries || values.entries.length === 0) {
//                    frappe.msgprint(__('Please add at least one row to the Batch Details table.'));
//                    return;
//                }
//
//                frappe.call({
//                    method: 'payment_entry_test_001.payment_entry_test_001.payment_entry_py.add_batches',
//                    args: {
//                        batch_details: JSON.stringify(values.entries),
//                        item_code: values.item_code,
//                        warehouse: values.warehouse,
//                        purchase_receipt: frm.doc.name
//                    },
//                    callback: function (r) {
//                        if (r.message) {
//                            frappe.show_alert({
//                                message: __('Batch Details Saved'),
//                                indicator: 'green'
//                            });
//                            dialog.get_primary_btn().hide();
//                        }
//                    }
//                });
//            });
//
//            dialog.footer.append(`
//                <button class="btn btn-secondary btn-sm add-serial-bundle-btn" style="margin-left: 10px;">
//                    ${__('Add Serial and Batch Bundle')}
//                </button>
//            `);
//
//            dialog.$wrapper.find('.add-serial-bundle-btn').on('click', function () {
//                const values = dialog.get_values();
//                frappe.call({
//                    method: 'payment_entry_test_001.payment_entry_test_001.payment_entry_py.create_serial_and_batch_bundle',
//                    args: {
//                        batch_details: JSON.stringify(values.entries),
//                        item_code: values.item_code,
//                        warehouse: values.warehouse,
//                        purchase_receipt: frm.doc.name
//                    },
//                    callback: function (res) {
//                        if (res.message) {
//                            frm.doc.items.forEach((item) => {
//                                if (item.item_code === values.item_code) {
//                                    item.serial_and_batch_bundle = res.message;
//                                }
//                            });
//                            frm.refresh_field('items');
//                            frappe.show_alert({
//                                message: __('Serial and Batch Bundle Created'),
//                                indicator: 'green'
//                            });
//                            dialog.hide();
//                            frm.reload_doc();
//                        }
//                    }
//                });
//            });
//
//            dialog.show();
//        }).addClass('btn-warning').css({
//            'color': 'white',
//            'font-weight': 'bold',
//            'background-color': '#274472'
//        });
//    }
//});

// -------------------------------------------


// -------- END Purchase Receipt Doctype that opens a dialog to add batch numbers manually or via CSV  ---------



// ==============================================
// ==============================================









// ==============================================
// ==============================================



// -------- START Define the naming series mapping based on voucher_type ---------



frappe.ui.form.on('Journal Entry', {
//    voucher_type: function(frm) {
    validate: function(frm) {
        let namingSeriesMapping = {
            "Journal Entry": "ACC-JV-.YYYY.-",
            "Inter Company Journal Entry": "ACC-ICJE-.YYYY.-",
            "Bank Entry": "ACC-BE-.YYYY.-",
            "Cash Entry": "ACC-CE-.YYYY.-",
            "Credit Card Entry": "ACC-CCE-.YYYY.-",
            "Debit Note": "ACC-DN-.YYYY.-",
            "Credit Note": "ACC-CN-.YYYY.-",
            "Contra Entry": "ACC-COE-.YYYY.-",
            "Excise Entry": "ACC-EE-.YYYY.-",
            "Write Off Entry": "ACC-WOE-.YYYY.-",
            "Opening Entry": "ACC-OE-.YYYY.-",
            "Depreciation Entry": "ACC-DE-.YYYY.-",
            "Exchange Rate Revaluation": "ACC-ERR-.YYYY.-",
            "Exchange Gain Or Loss": "ACC-EGL-.YYYY.-",
            "Deferred Revenue": "ACC-DR-.YYYY.-",
            "Deferred Expense": "ACC-DEE-.YYYY.-"
        };

        if (frm.doc.voucher_type && namingSeriesMapping[frm.doc.voucher_type]) {
            frm.set_value('naming_series', namingSeriesMapping[frm.doc.voucher_type]);
        } else {
            frm.set_value('naming_series', 'ACC-JV-.YYYY.-');
        }
    },


//    refresh: function(frm) {
//        if (frm.doc.voucher_type) {
//            frm.trigger('voucher_type');
//        }
//    }


});




// -------- END  Define the naming series mapping based on voucher_type  ---------


















// ==============================================
// ==============================================



// -------- START Fetch the default branch from Session Defaults On Doctype "Sales Invoice" ---------



frappe.ui.form.on('Sales Invoice', {
    onload: function(frm) {
        frappe.db.get_value('Sales Invoice', frm.doc.name, 'branch_link_mode_of_payment_a_002', (r) => {
            if (r && r.branch_link_mode_of_payment_a_002) {
                frm.set_value('branch_link_mode_of_payment_a_002', r.branch_link_mode_of_payment_a_002);
            } else {
                let default_branch = frappe.defaults.get_default('branch');
                if (default_branch) {
                    frm.set_value('branch_link_mode_of_payment_a_002', default_branch);
                }
            }
        });
    }
});





//frappe.ui.form.on('Sales Invoice', {
//    onload: function(frm) {
//        let default_branch = frappe.defaults.get_default('branch');
//        if (default_branch) {
//            frm.set_value('branch_link_mode_of_payment_a_002', default_branch);
//        }
//    }
//});



// -------- END Fetch the default branch from Session Defaults On Doctype "Sales Invoice" ---------




// ==============================================
// ==============================================












// ==============================================
// ==============================================



// -------- START Fetch the selectable options based on the value of data_check_purchase_transactions_a_001 in the Purchase Invoice ---------


frappe.ui.form.on('Purchase Invoice', {
    refresh: function (frm) {
        frappe.call({
            method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.get_all_child_table_values",
            args: {
                doc: frm.doc.name
            },
            callback: function (r) {
                if (r.message) {
                    let options = r.message.join("\n");

//                    frappe.msgprint("test -----------------");
//                    frappe.msgprint(options);

                        frm.set_query("select_account_purchase_invoice_for_table_items_aa_001", function () {
                        let options = frm.fields_dict.select_account_purchase_invoice_for_table_items_a_001.df.options;
                        if (options) {
                            return {
                                filters: {
                                    name: ["in", options.split("\n")]
                                }
                            };
                        }
                    });

                    frm.set_df_property(
                        "select_account_purchase_invoice_for_table_items_aa_001",
                        "options",
                        options
                    );

                    frm.refresh_field("select_account_purchase_invoice_for_table_items_aa_001");
                } else {
                    frappe.msgprint("No options returned from the server.");
                }
            }
        });
    }
});


// -------- END Fetch the selectable options based on the value of data_check_purchase_transactions_a_001 in the Purchase Invoice ---------




// ==============================================
// ==============================================








// =========================================


frappe.ui.form.on("Sales Invoice", {
    validate: function(frm) {
        if (frm.doc.is_return === 1) {
            frm.set_value('data_check_sales_transactions_a_001', 0);

            if (frm.doc.data_check_sales_transactions_a_001 === 1) {
                frm.reload_doc();
            }

        }
        else {

        }
    },
});


// =========================================





// =========================================


frappe.ui.form.on("Purchase Invoice", {
    validate: function(frm) {
        if (frm.doc.is_return === 1) {
            frm.set_value('data_check_purchase_transactions_a_001', 0);

            if (frm.doc.data_check_purchase_transactions_a_001 === 1) {
                frm.reload_doc();
            }

        }
        else {

        }
    },
});


// =========================================







// ==============================================
// ==============================================



// -------- START  Stock and Invoice Details Fetcher for Sales Invoice Item ---------

//method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.",


frappe.ui.form.on('Sales Invoice Item', {
    item_code: function(frm, cdt, cdn) {
        let row = locals[cdt][cdn];

        if (row.item_code) {
            frappe.call({
                method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.get_item_stock_details",
                args: {
                    item_code: row.item_code
                },
                callback: function(r) {
                    if (r.message) {
                        frm.clear_table('item_stock_details_test_0004_aa');

                        r.message.stock_details.forEach((stock) => {
                            if (stock.actual_qty !== 0 || stock.reserved_qty !== 0) {
                                let child = frm.add_child('item_stock_details_test_0004_aa');
                                frappe.model.set_value(child.doctype, child.name, 'warehouse', stock.warehouse);
                                frappe.model.set_value(child.doctype, child.name, 'quantity_available', stock.actual_qty);
                                frappe.model.set_value(child.doctype, child.name, 'reserved_quantity', stock.reserved_qty);
                            }
                        });

                        frm.refresh_field('item_stock_details_test_0004_aa');
                    }
                }
            });

            frappe.call({
                method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.get_last_invoices",
                args: {
                    item_code: row.item_code
                },
                callback: function(r) {
                    if (r.message) {
                        frm.clear_table('item_last_invoices_test_0005_aa');

                        r.message.last_invoices.forEach((invoice) => {
                            let child = frm.add_child('item_last_invoices_test_0005_aa');
                            frappe.model.set_value(child.doctype, child.name, 'invoice_number', invoice.invoice_no);
                            frappe.model.set_value(child.doctype, child.name, 'invoice_date', invoice.posting_date);
                            frappe.model.set_value(child.doctype, child.name, 'last_sold_price', invoice.rate);
                        });

                        frm.refresh_field('item_last_invoices_test_0005_aa');
                    }
                }
            });
        }
    }
});





// -------- END Stock and Invoice Details Fetcher for Sales Invoice Item ------------




// ==============================================
// ==============================================







// ==============================================
// ==============================================



// -------- START  Stock and Invoice Details Fetcher for Sales Order Item ---------


frappe.ui.form.on('Sales Order Item', {
    item_code: function(frm, cdt, cdn) {
        let row = locals[cdt][cdn];

        if (row.item_code) {
            frappe.call({
                method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.get_item_stock_details",
                args: {
                    item_code: row.item_code
                },
                callback: function(r) {
                    if (r.message) {
                        frm.clear_table('item_stock_details_test_0004_aa_so');

                        r.message.stock_details.forEach((stock) => {
                            if (stock.actual_qty !== 0 || stock.reserved_qty !== 0) {
                                let child = frm.add_child('item_stock_details_test_0004_aa_so');
                                frappe.model.set_value(child.doctype, child.name, 'warehouse', stock.warehouse);
                                frappe.model.set_value(child.doctype, child.name, 'quantity_available', stock.actual_qty);
                                frappe.model.set_value(child.doctype, child.name, 'reserved_quantity', stock.reserved_qty);
                            }
                        });

                        frm.refresh_field('item_stock_details_test_0004_aa_so');
                    }
                }
            });

            frappe.call({
                method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.get_last_invoices",
                args: {
                    item_code: row.item_code
                },
                callback: function(r) {
                    if (r.message) {
                        frm.clear_table('item_last_invoices_test_0005_aa_so');

                        r.message.last_invoices.forEach((invoice) => {
                            let child = frm.add_child('item_last_invoices_test_0005_aa_so');
                            frappe.model.set_value(child.doctype, child.name, 'invoice_number', invoice.invoice_no);
                            frappe.model.set_value(child.doctype, child.name, 'invoice_date', invoice.posting_date);
                            frappe.model.set_value(child.doctype, child.name, 'last_sold_price', invoice.rate);
                        });

                        frm.refresh_field('item_last_invoices_test_0005_aa_so');
                    }
                }
            });
        }
    }
});





// -------- END Stock and Invoice Details Fetcher for Sales Order Item ------------




// ==============================================
// ==============================================


// ==========  START Clear the child tables  - Sales Order ============

frappe.ui.form.on('Sales Order', {
    before_save: function(frm) {
        frm.clear_table('item_stock_details_test_0004_aa_so');
        frm.clear_table('item_last_invoices_test_0005_aa_so');

        frm.refresh_field('item_stock_details_test_0004_aa_so');
        frm.refresh_field('item_last_invoices_test_0005_aa_so');
    }
});

// ==========  END Clear the child tables  - Sales Order ==============




// ==========  START Clear the child tables  - Sales Invoice ============


frappe.ui.form.on('Sales Invoice', {
    before_save: function(frm) {
        frm.clear_table('item_stock_details_test_0004_aa');
        frm.clear_table('item_last_invoices_test_0005_aa');

        frm.refresh_field('item_stock_details_test_0004_aa');
        frm.refresh_field('item_last_invoices_test_0005_aa');
    }
});

// ==========  END Clear the child tables  - Sales Invoice ==============

//// ==============================================
//// ==============================================
//
//
//
//
//// -------- START Fetch the selectable options based on the value of "Select Sales transactions for the sales invoice table a 01" ---------
//
//
//frappe.ui.form.on('Sales Invoice', {
//    refresh: function (frm) {
//        if (frm.doc.docstatus === 0 && frm.doc.data_check_sales_transactions_a_001_aa_method_1 === 0) {
//            fetchAndSetValues(frm);
//
////            frm.add_custom_button(__('مبيعات نقدية'), function() {
////                fetchAndSetValues(frm);
////            }).addClass('btn-warning').css({
////                'color': 'white',
////                'font-weight': 'bold',
////                'background-color': '#274472'
////            });
//
//        }
//    },
//    onload: function (frm) {
//        if (frm.doc.docstatus === 0 && frm.doc.data_check_sales_transactions_a_001_aa_method_1 === 0) {
//            fetchAndSetValues(frm);
//
////            frm.add_custom_button(__('مبيعات نقدية'), function() {
////                fetchAndSetValues(frm);
////            }).addClass('btn-warning').css({
////                'color': 'white',
////                'font-weight': 'bold',
////                'background-color': '#274472'
////            });
//
//        }
//    },
//
//    validate: function (frm) {
//        if (frm.doc.docstatus === 0 && frm.doc.data_check_sales_transactions_a_001_aa_method_1 === 0) {
//            fetchAndSetValues(frm);
//        }
//    },
//
//
//});
//
//
//
//
//
//function fetchAndSetValues(frm) {
//    frappe.call({
//        method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.get_select_child_table_values_sales_transactions",
//        args: {
//            doc: frm.doc.name
//        },
//        callback: function (r) {
//            if (r.message) {
////                frappe.show_alert({
////                    message: __('Changes applied ...'),
////                    indicator: 'green'
////                });
//////                frm.refresh_fields();
//                frm.reload_doc();
//            } else {
////                frappe.msgprint(__('No changes detected or applied.'));
//
//                frappe.show_alert({
//                    message: __('Applied Based on {Select Sales transactions for the sales invoice table}! .......'),
//                    indicator: 'blue'
//                });
//                frm.reload_doc();
//            }
//        },
//        error: function () {
//            frappe.msgprint(__('An error occurred while fetching data.'));
//        }
//    });
//}
//
//
//
//
//// -------- END Fetch the selectable options based on the value of "Select Sales transactions for the sales invoice table a 01" ---------
//
//
//
//// ==============================================
//// ==============================================








// ==============================================
// ==============================================





// -------- START V_2 Fetch the selectable options based on the value of "Select Sales transactions for the sales invoice table a 01" ---------

//  Comment to get_select_child_table_values_sales_transactions from python

frappe.ui.form.on('Sales Invoice', {
    refresh: function (frm) {
        if (
            frm.doc.docstatus === 0 &&
            frm.doc.data_check_sales_transactions_a_001_aa_method_1 === 0 &&
            !frm.doc.ignore_fetch_sales_transaction
            && !frm.doc.is_return
        ) {
            fetchAndSetValues(frm);
        }
    },
    onload: function (frm) {
        if (
            frm.doc.docstatus === 0 &&
            frm.doc.data_check_sales_transactions_a_001_aa_method_1 === 0 &&
            !frm.doc.ignore_fetch_sales_transaction
            && !frm.doc.is_return
        ) {
            fetchAndSetValues(frm);
        }
    },
    validate: function (frm) {
        if (
            frm.doc.docstatus === 0 &&
            frm.doc.data_check_sales_transactions_a_001_aa_method_1 === 0 &&
            !frm.doc.ignore_fetch_sales_transaction
            && !frm.doc.is_return
        ) {
            fetchAndSetValues(frm);
        }
    },
});

function fetchAndSetValues(frm) {
    if (frm.doc.data_check_sales_transactions_a_001) {
        return;
    }
    frappe.call({
        method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.get_select_child_table_values_sales_transactions",
        args: {
            doc: frm.doc.name
        },
        callback: function (r) {
            if (r.message) {
//                frappe.show_alert({
//                    message: __('Changes applied ...'),
//                    indicator: 'green'
//                });
            } else {
//                frappe.show_alert({
//                    message: __('No changes detected or applied.'),
//                    indicator: 'blue'
//                });
            }
            frm.reload_doc();
        },
        error: function () {
            frappe.msgprint(__('An error occurred while fetching data.'));
        }
    });
}





// -------- END V_2 Fetch the selectable options based on the value of "Select Sales transactions for the sales invoice table a 01" ---------







// ==============================================
// ==============================================

// ================================================
// ========= Set custom_return_reason to "مرتجع" ============


//frappe.ui.form.on("Sales Invoice", {
//    is_return: function(frm) {
//        if (frm.doc.is_return) {
//            frm.set_value("custom_return_reason", "مرتجع");
////            frm.set_value("update_stock", 1);
//            frm.set_value("update_outstanding_for_self", 0);
//        } else {
//            frm.set_value("custom_return_reason", "");
//        }
//    },
//    before_save: function(frm) {
//        if (frm.doc.is_return) {
//            frm.set_value("custom_return_reason", "مرتجع");
////            frm.set_value("update_stock", 1);
//            frm.set_value("update_outstanding_for_self", 0);
//        }
//    }
//});



frappe.ui.form.on("Sales Invoice", {
    is_return: function(frm) {
        if (frm.doc.is_return) {
            if (frm.fields_dict.custom_return_reason) {
                frm.set_value("custom_return_reason", "مرتجع");
            }
            frm.set_value("update_outstanding_for_self", 0);
        } else {
            if (frm.fields_dict.custom_return_reason) {
                frm.set_value("custom_return_reason", "");
            }
        }
    },
    before_save: function(frm) {
        if (frm.doc.is_return) {
            if (frm.fields_dict.custom_return_reason) {
                frm.set_value("custom_return_reason", "مرتجع");
            }
            frm.set_value("update_outstanding_for_self", 0);
        }
    }
});





// ============== END  AA_ 001 ================
// ===============================================================
// ===============================================================


// ==============================================
// ==============================================

// ======== START custom button to the Sales Invoice form that appears only when the document meets your criteria "Is Return (Credit Note)" is “Yes”=========




frappe.ui.form.on("Sales Invoice", {
    refresh: function(frm) {
        if (frm.doc.__islocal) {
            setup_return_button(frm);
        } else {
            $(frm.wrapper).find("button[data-label='مرتجع']").remove();
        }
    }
});

function setup_return_button(frm) {
    if ($(frm.wrapper).find("button[data-label='مرتجع']").length) {
        return;
    }

    let btn = frm.add_custom_button(__("مرتجع"), function() {
        frappe.confirm(
            __("هل أنت متأكد من أنك تريد تحويل الفاتورة إلى مرتجع؟"),
            function() {
                frm.set_value("is_return", true);
                frm.set_value("update_billed_amount_in_delivery_note", true);

                frm.doc.items.forEach(function(item) {
                    item.qty = -Math.abs(item.qty);
                });

                frm.refresh_field("items");
                frappe.show_alert({
                    message: __("تم تحديث الفاتورة إلى مرتجع بنجاح!"),
                    indicator: 'blue'
                });
            }
        );
    });

    $(btn).css({
        "background-color": "#33b852",
        "color": "#fff",
        "border-radius": "12px",
        "padding": "6px 12px",
        "font-weight": "bold"
    });
}





// ====================================
//frappe.ui.form.on("Sales Invoice", {
//    onload: function(frm) {
//        frm.trigger("setup_return_button");
//    },
//    refresh: function(frm) {
//        frm.trigger("setup_return_button");
//    },
//    setup_return_button: function(frm) {
//          if (frm.doc.docstatus !== 0) {
//            if (frm.custom_buttons && frm.custom_buttons["مرتجع"]) {
//                frm.remove_custom_button("مرتجع");
//            }
//            return;
//        }
//
//        if (frm.custom_buttons && frm.custom_buttons["مرتجع"]) {
//            return;
//        }
//
//        let btn = frm.add_custom_button(__("مرتجع"), function() {
//            frappe.confirm(
//                __("هل أنت متأكد من أنك تريد تحويل الفاتورة إلى مرتجع؟"),
//                function() {
//                    frm.set_value("is_return", true);
//                    frm.set_value("update_billed_amount_in_delivery_note", true);
//
//                    frm.doc.items.forEach(function(item) {
//                        item.qty = -Math.abs(item.qty);
//                    });
//
//                    frm.refresh_field("items");
//                    frappe.show_alert({
//                        message: __("تم تحديث الفاتورة إلى مرتجع بنجاح!"),
//                        indicator: 'blue'
//                    });
//                }
//            );
//        });
//
//        $(btn).css({
//            "background-color": "#33b852",
//            "color": "#fff",
//            "border-radius": "12px",
//            "padding": "6px 12px",
//            "font-weight": "bold"
//        });
//    }
//});
// =====================================


//// ===================================
//frappe.ui.form.on("Sales Invoice", {
//    onload: function(frm) {
//        setup_return_button(frm);
//    },
//    refresh: function(frm) {
//        setup_return_button(frm);
//    }
//});
//
//function setup_return_button(frm) {
//
//    if (frm.doc.docstatus !== 0) {
//        return;
//    }
//
//    if (frm.custom_buttons && frm.custom_buttons["مرتجع"]) {
//        return;
//    }
//
//    let btn = frm.add_custom_button(__("مرتجع"), function() {
//        frappe.confirm(
//            __("هل أنت متأكد من أنك تريد تحويل الفاتورة إلى مرتجع؟"),
//            function() {
//                frm.set_value("is_return", true);
//                frm.set_value("update_billed_amount_in_delivery_note", true);
//
//                frm.doc.items.forEach(function(item) {
//                    item.qty = -Math.abs(item.qty);
//                });
//
//                frm.refresh_field("items");
//                frappe.show_alert({
//                    message: __("تم تحديث الفاتورة إلى مرتجع بنجاح!"),
//                    indicator: 'blue'
//                });
//            }
//        );
//    });
//
//    $(btn).css({
//        "background-color": "#33b852",
//        "color": "#fff",
//        "border-radius": "12px",
//        "padding": "6px 12px",
//        "font-weight": "bold"
//    });
//}
//// ========================



// ==============================
//function setup_return_button(frm) {
//    let btn = frm.add_custom_button(__("مرتجع"), function() {
////        frm.doc.is_return = true;
//
//        frm.set_value("is_return", true);
//        frm.set_value("update_billed_amount_in_delivery_note", true);
//
//        frm.doc.items.forEach(function(item) {
//            item.qty = -Math.abs(item.qty);
//        });
//        frm.refresh_field("items");
//    });
//
//    $(btn).css({
//        "background-color": "#33b852",
//        "color": "#fff",
//        "border-radius": "55px 4px",
//        "border-radius": "4px",
//        "padding": "6px 12px",
//        "font-weight": "bold"
//    });
//}
// ==========================


// ======== END custom button to the Sales Invoice form that appears only when the document meets your criteria "Is Return (Credit Note)" is “Yes”=========


// ==============================================
// ==============================================



// ==============================================
// ==============================================


//frappe.ui.form.on('Sales Invoice', {
//    before_submit: function(frm) {
//        frappe.call({
//            method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.validate_invoice",
//            args: {
//                docname: frm.doc.name
//            },
//            callback: function(r) {
//                if(r.message) {
//                    if(!r.message.valid) {
////                        frappe.msgprint(__(r.message.message));
//                        frappe.show_alert({
//                            message: __(__(r.message.message)),
//                            indicator: 'red'
//                        });
//                        frappe.validated = false;
//                    }
//                }
//            }
//        });
//    }
//});

frappe.ui.form.on('Sales Invoice', {
    before_submit: function(frm) {
        frappe.call({
            method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.validate_invoice",
            args: { docname: frm.doc.name },
            callback: function(r) {
                if (r.message) {
                    if (!r.message.valid) {
                        frappe.show_alert({
                            message: __(__(r.message.message)),
                            indicator: 'red'
                        });
                        frappe.validated = false;
                    }
                }
            }
        });
    }
});


// ==============================================
// ==============================================




// =============================================
// =============================================





// ==============================================
// ==============================================



// -------- START  Stock and Invoice Details Fetcher for Material Request Item ---------


frappe.ui.form.on('Material Request Item', {
    item_code: function(frm, cdt, cdn) {
        let row = locals[cdt][cdn];

        if (row.item_code) {
            frappe.call({
                method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.get_item_stock_details",
                args: {
                    item_code: row.item_code
                },
                callback: function(r) {
                    if (r.message) {
                        frm.clear_table('item_stock_details_test_0004_aa_mr');

                        r.message.stock_details.forEach((stock) => {
                            if (stock.actual_qty !== 0 || stock.reserved_qty !== 0) {
                                let child = frm.add_child('item_stock_details_test_0004_aa_mr');
                                frappe.model.set_value(child.doctype, child.name, 'warehouse', stock.warehouse);
                                frappe.model.set_value(child.doctype, child.name, 'quantity_available', stock.actual_qty);
                                frappe.model.set_value(child.doctype, child.name, 'reserved_quantity', stock.reserved_qty);
                            }
                        });

                        frm.refresh_field('item_stock_details_test_0004_aa_mr');
                    }
                }
            });

            frappe.call({
                method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.get_last_invoices",
                args: {
                    item_code: row.item_code
                },
                callback: function(r) {
                    if (r.message) {
                        frm.clear_table('item_last_invoices_test_0005_aa_mr');

                        r.message.last_invoices.forEach((invoice) => {
                            let child = frm.add_child('item_last_invoices_test_0005_aa_mr');
                            frappe.model.set_value(child.doctype, child.name, 'invoice_number', invoice.invoice_no);
                            frappe.model.set_value(child.doctype, child.name, 'invoice_date', invoice.posting_date);
                            frappe.model.set_value(child.doctype, child.name, 'last_sold_price', invoice.rate);
                        });

                        frm.refresh_field('item_last_invoices_test_0005_aa_mr');
                    }
                }
            });
        }
    }
});





// -------- END Stock and Invoice Details Fetcher for Material Request Item ------------




// ==============================================
// ==============================================


// ==========  START Clear the child tables  - Material Request ============

frappe.ui.form.on('Material Request', {
    before_save: function(frm) {
        frm.clear_table('item_stock_details_test_0004_aa_mr');
        frm.clear_table('item_last_invoices_test_0005_aa_mr');

        frm.refresh_field('item_stock_details_test_0004_aa_mr');
        frm.refresh_field('item_last_invoices_test_0005_aa_mr');
    }
});

// ==========  END Clear the child tables  - Material Request ==============






// ==========  START get Select Party Link  -  (Sales Invoice)  ==============



frappe.ui.form.on("Sales Invoice", {
    validate: function(frm) {
        const val = frm.doc.select_sales_transactions_a_001;
        if (val !== undefined) {
            frm.set_value("data_invoice_type_a_001_aa", val);
        }

        frappe.call({
            method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.get_select_party_link",
            args: {
                docname: frm.doc.name
            },
            callback: function(r) {
                if (!r || !r.message) {
                    return;
                }

                if (r.message.party_link_exists) {
                    frm.set_value("data_party_link_a_001_aa", "مسجل كعميل ومورد");
                } else {
                    frm.set_value("data_party_link_a_001_aa", "");
                }

                frm.refresh_field("data_party_link_a_001_aa");
            },
            error: function(err) {
                console.error("Error calling get_select_party_link:", err);
            }
        });
    }
});





// ==========  END get Select Party Link  -  (Sales Invoice)  ==============








// =============================================
// =============================================









// ==============================================
// ==============================================



// -------- START  Stock and Invoice Details Fetcher for Quotation Item ---------

//method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.",


frappe.ui.form.on('Quotation Item', {
    item_code: function(frm, cdt, cdn) {
        let row = locals[cdt][cdn];

        if (row.item_code) {
            frappe.call({
                method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.get_item_stock_details",
                args: {
                    item_code: row.item_code
                },
                callback: function(r) {
                    if (r.message) {
                        frm.clear_table('item_stock_details_test_0004_aa_quotation');

                        r.message.stock_details.forEach((stock) => {
                            if (stock.actual_qty !== 0 || stock.reserved_qty !== 0) {
                                let child = frm.add_child('item_stock_details_test_0004_aa_quotation');
                                frappe.model.set_value(child.doctype, child.name, 'warehouse', stock.warehouse);
                                frappe.model.set_value(child.doctype, child.name, 'quantity_available', stock.actual_qty);
                                frappe.model.set_value(child.doctype, child.name, 'reserved_quantity', stock.reserved_qty);
                            }
                        });

                        frm.refresh_field('item_stock_details_test_0004_aa_quotation');
                    }
                }
            });

            frappe.call({
                method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.get_last_invoices",
                args: {
                    item_code: row.item_code
                },
                callback: function(r) {
                    if (r.message) {
                        frm.clear_table('item_last_invoices_test_0005_aa_quotation');

                        r.message.last_invoices.forEach((invoice) => {
                            let child = frm.add_child('item_last_invoices_test_0005_aa_quotation');
                            frappe.model.set_value(child.doctype, child.name, 'invoice_number', invoice.invoice_no);
                            frappe.model.set_value(child.doctype, child.name, 'invoice_date', invoice.posting_date);
                            frappe.model.set_value(child.doctype, child.name, 'last_sold_price', invoice.rate);
                        });

                        frm.refresh_field('item_last_invoices_test_0005_aa_quotation');
                    }
                }
            });
        }
    }
});





// -------- END Stock and Invoice Details Fetcher for Quotation Item ------------


// ==============================================
// ==============================================


// ==========  START Clear the child tables  - Quotation ============

frappe.ui.form.on('Quotation', {
    before_save: function(frm) {
        frm.clear_table('item_stock_details_test_0004_aa_quotation');
        frm.clear_table('item_last_invoices_test_0005_aa_quotation');

        frm.refresh_field('item_stock_details_test_0004_aa_quotation');
        frm.refresh_field('item_last_invoices_test_0005_aa_quotation');
    }
});

// ==========  END Clear the child tables  - Sales Order ==============



// ==============================================
// ==============================================


// ==============================================
// ==============================================





// ==============================================
// ==============================================


// ==============================================
// ==============================================

// ==========  START Description: Automatically sets the 'Select Sales transactions' 'مبيعات - آجل' ============




frappe.ui.form.on('Sales Invoice', {
  onload: function(frm) {
    set_conditions(frm);
  },
  refresh: function(frm) {
    set_conditions(frm);
  },
  validate: function(frm) {
    set_conditions(frm);
  },
  branch_link_mode_of_payment_a_002: function(frm) {
    set_conditions(frm);
  }
});

function set_conditions(frm) {
  if (!frm.fields_dict) return;


  if (frm.doc.is_return) return;

  const branch = (frm.doc.branch_link_mode_of_payment_a_002 || '').toString();
  const factories = ['مصنع 1', 'مصنع 2', 'مصنع 3'];

  if (factories.some(f => branch.indexOf(f) !== -1)) {
    if (frm.doc.data_check_sales_transactions_a_001 != 1) {
      frm.set_value('data_check_sales_transactions_a_001', 1);
    }

    if (!frm.doc.select_sales_transactions_a_001) {
      frm.set_value('select_sales_transactions_a_001', 'مبيعات - آجل');
    }
  }
}




//  =========== V_01 OLD ==================

//frappe.ui.form.on('Sales Invoice', {
//  onload: function(frm) {
//    set_conditions(frm);
//  },
//  refresh: function(frm) {
//    set_conditions(frm);
//  },
//  validate: function(frm) {
//    set_conditions(frm);
//  },
//  branch_link_mode_of_payment_a_002: function(frm) {
//    set_conditions(frm);
//  }
//});
//
//function set_conditions(frm) {
//
//  if (!frm.fields_dict) return;
//
//  const branch = (frm.doc.branch_link_mode_of_payment_a_002 || '').toString();
//
//  if (branch.indexOf('مصنع 1') !== -1) {
//
//    if (frm.doc.data_check_sales_transactions_a_001 != 1) {
//      frm.set_value('data_check_sales_transactions_a_001', 1);
//    }
//
//    if (!frm.doc.select_sales_transactions_a_001) {
//      frm.set_value('select_sales_transactions_a_001', 'مبيعات - آجل');
//    }
//
//  }
//}






// ==========  END Description: Automatically sets the 'Select Sales transactions' 'مبيعات - آجل' ============

// ==============================================
// ==============================================


// ==============================================
// ==============================================
// ==========  START Description: Batch Processing Branch Validation on Delivery Note Creation  ============




frappe.ui.form.on("Delivery Note", {
    refresh(frm) {
        check_batch_processing_on_load(frm);
    },

    onload(frm) {
        check_batch_processing_on_load(frm);
    },

    branch_link_mode_of_payment_dn_a_001(frm) {
        validate_and_update_checkbox(frm);
    },

    before_save(frm) {
        return check_config_and_branch_before_save(frm);
    }
});

function check_batch_processing_on_load(frm) {
    frappe.call({
        method: "frappe.client.get_single_value",
        args: {
            doctype: "configuration_for_payment_entry",
            field: "configuration_to_enable_batch_processing"
        },
        callback: function (r) {
            let enabled = r.message;

            if (!enabled) {
                console.log("⚠️ Batch Processing is disabled");
                if (frm.doc.update_delivery_note_type_to_delivery_a_001 === 1) {
                    frm.set_value('update_delivery_note_type_to_delivery_a_001', 0);
                }
                return;
            }

            let branch = frm.doc.branch_link_mode_of_payment_dn_a_001;

            if (!branch && frm.doc.__islocal) {
                frappe.show_alert({
                    message: __("⚠️ Batch Processing is enabled. Please select a Branch."),
                    indicator: "orange"
                }, 7);

                frm.set_df_property('branch_link_mode_of_payment_dn_a_001', 'reqd', 1);
                if (frm.doc.update_delivery_note_type_to_delivery_a_001 === 1) {
                    frm.set_value('update_delivery_note_type_to_delivery_a_001', 0);
                }
            } else if (branch) {
                validate_and_update_checkbox(frm, true);
            }
        }
    });
}

function validate_and_update_checkbox(frm, silent = false) {
    let branch = frm.doc.branch_link_mode_of_payment_dn_a_001;

    if (!branch) {
        if (frm.doc.update_delivery_note_type_to_delivery_a_001 === 1) {
            frm.set_value('update_delivery_note_type_to_delivery_a_001', 0);
        }
        return;
    }

    frappe.call({
        method: "frappe.client.get_single_value",
        args: {
            doctype: "configuration_for_payment_entry",
            field: "configuration_to_enable_batch_processing"
        },
        callback: function (r) {
            let enabled = r.message;

            if (!enabled) {
                if (frm.doc.update_delivery_note_type_to_delivery_a_001 === 1) {
                    frm.set_value('update_delivery_note_type_to_delivery_a_001', 0);
                }
                return;
            }

            frappe.call({
                method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.validate_branch_in_batch_config",
                args: { branch: branch },
                callback: function (res) {
                    if (!res.message) {
                        if (!silent) {
                            frappe.show_alert({
                                message: __("❌ Branch <b>{0}</b> is not configured in Batch Processing settings.", [branch]),
                                indicator: "red"
                            }, 10);
                        }

                        if (frm.doc.update_delivery_note_type_to_delivery_a_001 === 1) {
                            frm.set_value('update_delivery_note_type_to_delivery_a_001', 0);
                        }
                    } else {
                        if (!silent) {
                            frappe.show_alert({
                                message: __("✅ Branch <b>{0}</b> is valid. Checkbox activated!", [branch]),
                                indicator: "green"
                            }, 3);
                        }

                        if (frm.doc.update_delivery_note_type_to_delivery_a_001 !== 1) {
                            frm.set_value('update_delivery_note_type_to_delivery_a_001', 1);
                        }
                    }
                }
            });
        }
    });
}

function check_config_and_branch_before_save(frm) {
    return new Promise((resolve, reject) => {
        frappe.call({
            method: "frappe.client.get_single_value",
            args: {
                doctype: "configuration_for_payment_entry",
                field: "configuration_to_enable_batch_processing"
            },
            callback: function (r) {
                let enabled = r.message;

                if (!enabled) {
                    console.log("⚠️ Batch Processing disabled - skipping validation");
                    resolve();
                    return;
                }

                let branch = frm.doc.branch_link_mode_of_payment_dn_a_001;

                if (!branch) {
                    frappe.msgprint({
                        title: __("Branch Required"),
                        indicator: "red",
                        message: __("Please select a Branch. Batch Processing is enabled and requires a valid branch.")
                    });
                    frappe.validated = false;
                    reject();
                    return;
                }

                frappe.call({
                    method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.validate_branch_in_batch_config",
                    args: { branch: branch },
                    async: false,
                    callback: function (res) {
                        if (!res.message) {
                            frappe.msgprint({
                                title: __("Invalid Branch"),
                                indicator: "red",
                                message: __("Branch <b>{0}</b> is not configured in Batch Processing settings. Please select a valid branch.", [branch])
                            });
                            frappe.validated = false;
                            reject();
                        } else {
                            if (frm.doc.update_delivery_note_type_to_delivery_a_001 !== 1) {
                                frm.set_value('update_delivery_note_type_to_delivery_a_001', 1);
                            }
                            resolve();
                        }
                    },
                    error: function() {
                        frappe.validated = false;
                        reject();
                    }
                });
            },
            error: function() {
                frappe.validated = false;
                reject();
            }
        });
    });
}





// ==========  END Description:  Batch Processing Branch Validation on Delivery Note Creation ============
// ==============================================
// ==============================================




// ==============================================
// ==============================================


// ==============================================
// ==============================================



// ==============================================
// ==============================================
// ==========  START Description: Sales Invoice Creation Restriction: Delivery Note Required  ============





frappe.ui.form.on("Sales Invoice", {
    refresh(frm) {
        check_sales_invoice_config_on_load(frm);
    },

    onload(frm) {
        check_sales_invoice_config_on_load(frm);
    },

    before_save(frm) {
        return validate_delivery_note_requirement(frm);
    },

//    before_submit(frm) {
//        return validate_delivery_note_before_submit(frm);
//    }

});




function check_sales_invoice_config_on_load(frm) {
    if (!frm.doc.__islocal) {
        return;
    }

    frappe.call({
        method: "frappe.client.get_single_value",
        args: {
            doctype: "configuration_for_payment_entry",
            field: "generate_sales_invoice_only_from_delivery_note"
        },
        callback: function (r) {
            let is_enabled = r.message;

            if (is_enabled) {
                let has_delivery_note = check_if_from_delivery_note(frm);

                if (!has_delivery_note) {
                    frappe.show_alert({
                        message: __("⚠️ Warning: Sales Invoice can only be created from Delivery Note. Please create from Delivery Note or this will be blocked on save."),
                        indicator: "red"
                    }, 10);

//                    frappe.msgprint({
//                        title: __("Sales Invoice Creation Restricted"),
//                        indicator: "red",
//                        message: __(
//                            "<b>Important:</b> Direct Sales Invoice creation is not allowed.<br><br>" +
//                            "Please follow these steps:<br>" +
//                            "1. Create a Delivery Note first<br>" +
//                            "2. Submit the Delivery Note<br>" +
//                            "3. Use 'Create > Sales Invoice' from the Delivery Note"
//                        )
//                    });

                }
            }
        }
    });
}



function check_if_from_delivery_note(frm) {
    if (!frm.doc.items || frm.doc.items.length === 0) {
        return false;
    }

    for (let item of frm.doc.items) {
        if (item.delivery_note) {
            return true;
        }
    }

    return false;
}



function validate_delivery_note_requirement(frm) {
    return new Promise((resolve, reject) => {
        if (!frm.doc.__islocal) {
            resolve();
            return;
        }

        frappe.call({
            method: "frappe.client.get_single_value",
            args: {
                doctype: "configuration_for_payment_entry",
                field: "generate_sales_invoice_only_from_delivery_note"
            },
            callback: function (r) {
                let is_enabled = r.message;

                if (!is_enabled) {
                    console.log("✅ Sales Invoice validation disabled - allowing save");
                    resolve();
                    return;
                }


                let has_delivery_note = check_if_from_delivery_note(frm);

                if (!has_delivery_note) {
//                    frappe.msgprint({
//                        title: __("Cannot Save Sales Invoice"),
//                        indicator: "red",
//                        message: __(
//                            "Sales Invoice can only be created from Delivery Note.<br><br>" +
//                            "<b>Required Steps:</b><br>" +
//                            "1. Create and submit a Delivery Note<br>" +
//                            "2. Open the Delivery Note<br>" +
//                            "3. Click 'Create' button and select 'Sales Invoice'<br><br>" +
//                            "This restriction is configured in 'Configuration for Payment Entry'."
//                        )
//                    });
                    frappe.validated = false;
                    reject();
                } else {
                    console.log("✅ Sales Invoice created from Delivery Note - allowing save");
                    resolve();
                }
            },
            error: function() {
                frappe.validated = false;
                reject();
            }
        });
    });
}


function validate_delivery_note_before_submit(frm) {
    return new Promise((resolve, reject) => {
        frappe.call({
            method: "frappe.client.get_single_value",
            args: {
                doctype: "configuration_for_payment_entry",
                field: "generate_sales_invoice_only_from_delivery_note"
            },
            callback: function (r) {
                let is_enabled = r.message;

                if (!is_enabled) {
                    resolve();
                    return;
                }

                let has_delivery_note = check_if_from_delivery_note(frm);

                if (!has_delivery_note) {
                    frappe.msgprint({
                        title: __("Cannot Submit Sales Invoice"),
                        indicator: "red",
                        message: __("This Sales Invoice was not created from a Delivery Note and cannot be submitted.")
                    });
                    frappe.validated = false;
                    reject();
                } else {
                    let delivery_notes = [];
                    frm.doc.items.forEach(item => {
                        if (item.delivery_note && !delivery_notes.includes(item.delivery_note)) {
                            delivery_notes.push(item.delivery_note);
                        }
                    });

                    frappe.show_alert({
                        message: __("✅ Sales Invoice validated - Created from Delivery Note: {0}", [delivery_notes.join(", ")]),
                        indicator: "green"
                    }, 3);

                    resolve();
                }
            },
            error: function() {
                frappe.validated = false;
                reject();
            }
        });
    });
}






// ==========  END Description: Sales Invoice Creation Restriction: Delivery Note Required  ============
// ==============================================
// ==============================================




// ==============================================
// ==============================================






// ==============================================
// ==============================================


// ==============================================
// ==============================================



// ==============================================
// ==============================================
// ==========  START Description: Enable Negative Stock for a Selected Warehouse Only During Material Transfer Stock Entries  ============



// ===============================================================
// ===============================================================
// ======= SECTION 1: Enable Negative Stock for a Selected Warehouse Only ====================
// ===============================================================
// ===============================================================



frappe.ui.form.on('Stock Entry', {

    refresh: function(frm) {
        if (frm.doc.stock_entry_type === "Material Transfer") {
            frm.trigger('show_negative_stock_info');
        }
    },

    stock_entry_type: function(frm) {
        if (frm.doc.stock_entry_type === "Material Transfer") {
            frm.trigger('show_negative_stock_info');
        } else {
            frm.dashboard.clear_headline();
        }
    },

    from_warehouse: function(frm) {
        if (frm.doc.stock_entry_type === "Material Transfer" && frm.doc.from_warehouse) {
            frm.trigger('validate_negative_stock_permission');
        }
    },

    show_negative_stock_info: function(frm) {
        frappe.call({
            method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.get_allowed_negative_stock_warehouse",
            callback: function(r) {
                if (r.message && r.message.is_enabled) {
                    frm.dashboard.set_headline(
                        `<span class="indicator orange">
                            المخزون السالب مسموح فقط من مخزن - : <b>${r.message.allowed_warehouse}</b>
                        </span>`
                    );
                }
            }
        });
    },

    validate_negative_stock_permission: function(frm) {
        frappe.call({
            method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.check_negative_stock_permission",
            args: {
                from_warehouse: frm.doc.from_warehouse,
                stock_entry_type: frm.doc.stock_entry_type
            },
            callback: function(r) {
                if (r.message) {
                    if (r.message.allowed) {
                        frappe.show_alert({
                            message: r.message.message,
                            indicator: 'green'
                        }, 5);
                    } else {
                        frappe.show_alert({
                            message: r.message.message,
                            indicator: 'orange'
                        }, 5);
                    }
                }
            }
        });
    },

    validate: function(frm) {
        if (frm.doc.stock_entry_type === "Material Transfer") {
            frm.trigger('check_items_stock');
        }
    },

    check_items_stock: function(frm) {
        frm.doc.items.forEach(function(item) {
            let source_warehouse = item.s_warehouse || frm.doc.from_warehouse;

            if (source_warehouse && item.item_code && item.qty) {
                frappe.call({
                    method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.check_item_stock_availability",
                    args: {
                        item_code: item.item_code,
                        warehouse: source_warehouse,
                        required_qty: item.qty
                    },
                    async: false,
                    callback: function(r) {
                        if (r.message && r.message.is_negative) {

                        }
                    }
                });
            }
        });
    }
});


frappe.ui.form.on('Stock Entry Detail', {

    item_code: function(frm, cdt, cdn) {
        let row = locals[cdt][cdn];
        if (frm.doc.stock_entry_type === "Material Transfer") {
            frm.trigger('check_single_item_stock', row);
        }
    },

    qty: function(frm, cdt, cdn) {
        let row = locals[cdt][cdn];
        if (frm.doc.stock_entry_type === "Material Transfer") {
            frm.trigger('check_single_item_stock', row);
        }
    },

    s_warehouse: function(frm, cdt, cdn) {
        let row = locals[cdt][cdn];
        if (frm.doc.stock_entry_type === "Material Transfer") {
            frm.trigger('check_single_item_stock', row);
        }
    }
});





// ===============================================================
// ===============================================================
// ======= SECTION 2: Fix Basic Rate in Material Transfer ====================
// ===============================================================
// ===============================================================






frappe.ui.form.on('Stock Entry', {

    setup_fix_rate_feature: function(frm) {
        frappe.call({
            method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.get_fix_rate_status",
            callback: function(r) {
                if (r.message && r.message.is_enabled) {
                    frm.dashboard.add_comment(
                        __('✅ تثبيت السعر مفعل'),
                        'blue',
                        true
                    );

                    apply_rates_from_storage(frm);

                    if (frm.doc.docstatus === 0) {
                        frm.add_custom_button(__('إدخال سعر يدوي'), function() {
                            show_rate_dialog(frm);
                        }, __('الأسعار'));
                    }
                }
            }
        });
    },

    before_save: function(frm) {
        if (frm.doc.stock_entry_type === "Material Transfer") {
            save_rates_to_storage(frm);
        }
    },

    after_save: function(frm) {
        if (frm.doc.stock_entry_type === "Material Transfer") {
            setTimeout(function() {
                apply_rates_after_save(frm);
            }, 300);
        }
    }
});


frappe.ui.form.on('Stock Entry Detail', {

    basic_rate: function(frm, cdt, cdn) {
        if (frm.doc.stock_entry_type === "Material Transfer") {
            let row = locals[cdt][cdn];
            if (flt(row.basic_rate) > 0) {
                // localStorage
                save_single_rate_to_storage(frm.doc.name, row);
                frappe.model.set_value(cdt, cdn, 'amount', flt(row.qty) * flt(row.basic_rate));
            }
        }
    },

    qty: function(frm, cdt, cdn) {
        let row = locals[cdt][cdn];
        if (flt(row.basic_rate) > 0) {
            frappe.model.set_value(cdt, cdn, 'amount', flt(row.qty) * flt(row.basic_rate));
            //  localStorage
            if (frm.doc.stock_entry_type === "Material Transfer") {
                save_single_rate_to_storage(frm.doc.name, row);
            }
        }
    }
});


// ===============================================================
// ======= Helper Functions for Fix Rate ========================
// ===============================================================

function get_storage_key(docname) {
    return 'stock_entry_rates_' + (docname || 'new');
}


function save_rates_to_storage(frm) {
    let rates = {};

    frm.doc.items.forEach(function(item, index) {
        if (flt(item.basic_rate) > 0) {
            rates[item.name || ('new_' + index)] = {
                item_code: item.item_code,
                idx: item.idx,
                basic_rate: flt(item.basic_rate),
                qty: flt(item.qty),
                amount: flt(item.amount)
            };
        }
    });

    if (Object.keys(rates).length > 0) {
        let key = get_storage_key(frm.doc.name);
        localStorage.setItem(key, JSON.stringify(rates));
        console.log('💾 Saved rates to localStorage:', rates);
    }
}


function save_single_rate_to_storage(docname, row) {
    let key = get_storage_key(docname);
    let rates = {};

    try {
        let stored = localStorage.getItem(key);
        if (stored) {
            rates = JSON.parse(stored);
        }
    } catch(e) {}

    rates[row.name || ('idx_' + row.idx)] = {
        item_code: row.item_code,
        idx: row.idx,
        basic_rate: flt(row.basic_rate),
        qty: flt(row.qty),
        amount: flt(row.basic_rate) * flt(row.qty)
    };

    localStorage.setItem(key, JSON.stringify(rates));
}


function apply_rates_from_storage(frm) {
    let key = get_storage_key(frm.doc.name);
    let stored = localStorage.getItem(key);

    if (!stored) return;

    try {
        let rates = JSON.parse(stored);
        let needs_apply = false;

        frm.doc.items.forEach(function(item) {
            if (flt(item.basic_rate) == 0) {
                let rate_data = find_rate_for_item(rates, item);
                if (rate_data && flt(rate_data.basic_rate) > 0) {
                    needs_apply = true;
                }
            }
        });

        if (needs_apply) {
            apply_rates_to_server(frm, rates);
        }
    } catch(e) {
        console.error('Error applying rates:', e);
    }
}


function apply_rates_after_save(frm) {
    let key = get_storage_key(frm.doc.name);
    let stored = localStorage.getItem(key);

    if (!stored) return;

    try {
        let rates = JSON.parse(stored);
        apply_rates_to_server(frm, rates);
    } catch(e) {
        console.error('Error:', e);
    }
}


function find_rate_for_item(rates, item) {
    if (rates[item.name]) {
        return rates[item.name];
    }

    for (let key in rates) {
        let data = rates[key];
        if (data.item_code === item.item_code && data.idx === item.idx) {
            return data;
        }
    }

    return null;
}


function apply_rates_to_server(frm, rates) {
    frappe.call({
        method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.apply_saved_rates",
        args: {
            docname: frm.doc.name,
            rates_json: JSON.stringify(rates)
        },
        async: true,
        callback: function(r) {
            if (r.message && r.message.success) {
                // remove localStorage
                let key = get_storage_key(frm.doc.name);
                localStorage.removeItem(key);

                frappe.show_alert({
                    message: __('✅ تم تثبيت الأسعار: ') + r.message.message,
                    indicator: 'green'
                }, 5);

                frm.reload_doc();
            } else if (r.message && !r.message.success) {
                console.log('Rate apply message:', r.message.message);
            }
        }
    });
}


function show_rate_dialog(frm) {
    let fields = [
        {
            fieldtype: 'HTML',
            options: '<p class="text-muted">أدخل السعر للأصناف</p>'
        }
    ];

    frm.doc.items.forEach(function(item) {
        fields.push({
            fieldtype: 'Currency',
            fieldname: 'rate_' + item.name,
            label: item.item_code + ' (الكمية: ' + item.qty + ')',
            default: item.basic_rate || 0
        });
    });

    let d = new frappe.ui.Dialog({
        title: __('إدخال الأسعار'),
        fields: fields,
        primary_action_label: __('تطبيق'),
        primary_action: function(values) {
            let updates = [];

            frm.doc.items.forEach(function(item) {
                let rate = values['rate_' + item.name];
                if (flt(rate) > 0) {
                    updates.push({
                        name: item.name,
                        rate: flt(rate)
                    });
                }
            });

            if (updates.length > 0) {
                apply_manual_rates(frm, updates, d);
            } else {
                frappe.msgprint(__('لم يتم إدخال أي أسعار'));
            }
        }
    });

    d.show();
}


function apply_manual_rates(frm, updates, dialog) {
    let completed = 0;

    updates.forEach(function(update) {
        frappe.call({
            method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.update_single_item_rate",
            args: {
                docname: frm.doc.name,
                item_name: update.name,
                rate: update.rate
            },
            async: false,
            callback: function(r) {
                if (r.message && r.message.success) {
                    completed++;
                }
            }
        });
    });

    dialog.hide();

    frappe.show_alert({
        message: __('تم تحديث {0} صنف', [completed]),
        indicator: 'green'
    }, 3);

    frm.reload_doc();
}






frappe.ui.form.on('Stock Entry', {

    before_save: function(frm) {
        if (frm.doc.stock_entry_type === "Material Transfer") {
            // Check for items without bundle
            frm.doc.items.forEach(function(item) {
                if (!item.serial_and_batch_bundle && item.item_code) {
                    // Will be handled by server-side
                    console.log('Item needs bundle:', item.item_code);
                }
            });
        }
    },

    before_submit: function(frm) {
        return new Promise((resolve, reject) => {
            if (frm.doc.stock_entry_type !== "Material Transfer") {
                resolve();
                return;
            }

            // Check if any items need bundles
            let items_need_bundle = frm.doc.items.filter(item => {
                return !item.serial_and_batch_bundle;
            });

            if (items_need_bundle.length > 0) {
                frappe.call({
                    method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.prepare_bundles_before_submit",
                    args: {
                        docname: frm.doc.name
                    },
                    async: false,
                    callback: function(r) {
                        if (r.message && r.message.success) {
                            frm.reload_doc();
                            setTimeout(() => resolve(), 500);
                        } else {
                            resolve();
                        }
                    }
                });
            } else {
                resolve();
            }
        });
    }
});





// ==========  END  Description: Enable Negative Stock for a Selected Warehouse Only During Material Transfer Stock Entries ============
// ==============================================
// ==============================================





// ==============================================
// ==============================================





// ==============================================
// ==============================================






// ==============================================
// ==============================================








// ==============================================
// ==============================================








// ==============================================
// ==============================================







// ==============================================
// ==============================================







// ==============================================
// ==============================================






// ==============================================
// ==============================================








// ==============================================
// ==============================================








// ==============================================
// ==============================================










// =========  master_v_ =========

// ==============================================
// ==============================================
// ==============================================
// ==============================================

