// =========================================
// ==========    Automatic Session Defaults for Warehouse & Branch in Sales Invoice  ======



frappe.ui.form.on('Sales Invoice', {
    onload: function(frm) {
        if (!frappe.defaults.get_default("warehouse") || !frappe.defaults.get_default("branch")) {
            show_session_defaults_dialog(frm);
        }
    },
    refresh: function(frm) {
        frm.add_custom_button(__('Set Session Defaults'), function() {
            show_session_defaults_dialog(frm);
        });
    }
});

function show_session_defaults_dialog(frm) {
    if (frm._dialog_open) return;
    frm._dialog_open = true;

    let dialog = new frappe.ui.Dialog({
        title: __("Set Session Defaults"),
        fields: [
            { fieldname: "warehouse", fieldtype: "Link", options: "Warehouse", label: __("Default Warehouse"), reqd: 1 },
            { fieldname: "branch", fieldtype: "Link", options: "Branch", label: __("Default Branch"), reqd: 1 }
        ],
        primary_action_label: __("Save"),
        primary_action: function(values) {
            if (!values.warehouse || !values.branch) {
                frappe.msgprint(__("Both Default Warehouse and Default Branch are required."));
                return;
            }

            frappe.call({
                method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.set_session_defaults",
                args: {
                    warehouse: values.warehouse,
                    branch: values.branch
                },
                callback: function(response) {
                    if (!response.exc) {
                        frappe.show_alert({ message: __("Session Defaults saved successfully!"), indicator: "green" });
                        dialog.hide();
                        frm._dialog_open = false;
                        location.reload();
                    } else {
                        frappe.show_alert({ message: __("Error saving session defaults!"), indicator: "red" });
                    }
                }
            });
        },
        close: function() {
            frm._dialog_open = false;
        }
    });

    dialog.show();
}






frappe.ui.form.on('Sales Order', {
    onload: function(frm) {
        if (!frappe.defaults.get_default("warehouse") || !frappe.defaults.get_default("branch")) {
            show_session_defaults_dialog(frm);
        }
    },
    refresh: function(frm) {
        frm.add_custom_button(__('Set Session Defaults'), function() {
            show_session_defaults_dialog(frm);
        });
    }
});

function show_session_defaults_dialog(frm) {
    if (frm._dialog_open) return;
    frm._dialog_open = true;

    let dialog = new frappe.ui.Dialog({
        title: __("Set Session Defaults"),
        fields: [
            { fieldname: "warehouse", fieldtype: "Link", options: "Warehouse", label: __("Default Warehouse"), reqd: 1 },
            { fieldname: "branch", fieldtype: "Link", options: "Branch", label: __("Default Branch"), reqd: 1 }
        ],
        primary_action_label: __("Save"),
        primary_action: function(values) {
            if (!values.warehouse || !values.branch) {
                frappe.msgprint(__("Both Default Warehouse and Default Branch are required."));
                return;
            }

            frappe.call({
                method: "payment_entry_test_001.payment_entry_test_001.payment_entry_py.set_session_defaults",
                args: {
                    warehouse: values.warehouse,
                    branch: values.branch
                },
                callback: function(response) {
                    if (!response.exc) {
                        frappe.show_alert({ message: __("Session Defaults saved successfully!"), indicator: "green" });
                        dialog.hide();
                        frm._dialog_open = false;
                        location.reload();
                    } else {
                        frappe.show_alert({ message: __("Error saving session defaults!"), indicator: "red" });
                    }
                }
            });
        },
        close: function() {
            frm._dialog_open = false;
        }
    });

    dialog.show();
}




// -----------------------------------------------