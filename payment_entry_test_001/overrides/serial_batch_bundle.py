import frappe
from frappe import _
from erpnext.stock.doctype.serial_and_batch_bundle.serial_and_batch_bundle import SerialandBatchBundle


class CustomSerialandBatchBundle(SerialandBatchBundle):

    def validate(self):
        if self.should_skip_validation():
            # Skip all validation - just set basic required fields
            try:
                if hasattr(self, 'set_is_outward'):
                    self.set_is_outward()
            except Exception:
                pass
            return

        # Call original validate
        super().validate()

    def validate_serial_and_batch_inventory(self):
        if self.should_skip_validation():
            return
        super().validate_serial_and_batch_inventory()

    def validate_batch_inventory(self):
        if self.should_skip_validation():
            return
        super().validate_batch_inventory()

    def check_future_negative_batch(self, *args, **kwargs):
        if self.should_skip_validation():
            return
        super().check_future_negative_batch(*args, **kwargs)

    def validate_negative_stock(self, *args, **kwargs):
        if self.should_skip_validation():
            return
        super().validate_negative_stock(*args, **kwargs)

    def validate_available_qty(self, *args, **kwargs):
        if self.should_skip_validation():
            return
        super().validate_available_qty(*args, **kwargs)

    def validate_qty(self):
        if self.should_skip_validation():
            return
        super().validate_qty()

    def before_save(self):
        if self.should_skip_validation():
            try:
                if hasattr(self, 'set_is_outward'):
                    self.set_is_outward()
            except Exception:
                pass
            return
        super().before_save()

    def should_skip_validation(self):
        """Check if validation should be skipped"""
        # Check global flags
        if frappe.flags.get('allow_negative_stock'):
            return True
        if frappe.flags.get('allow_negative_batch_stock'):
            return True
        if frappe.flags.get('skip_negative_stock_check'):
            return True
        if frappe.flags.get('ignore_batch_validation'):
            return True

        # Check document flags
        if self.flags.get('ignore_validate'):
            return True
        if self.flags.get('allow_negative_stock'):
            return True
        if self.flags.get('skip_batch_qty_validation'):
            return True

        # Check warehouse settings
        try:
            settings = self._get_negative_stock_settings()
            if settings["is_enabled"] and self.warehouse == settings["allowed_warehouse"]:
                return True
        except Exception:
            pass

        return False

    def _get_negative_stock_settings(self):
        """Get negative stock settings from configuration"""
        try:
            settings = frappe.get_single("configuration_for_payment_entry")
            return {
                "is_enabled": getattr(settings, 'enable_negative_stock_for_a_selected_warehouse_check', False),
                "allowed_warehouse": getattr(settings, 'enable_negative_stock_for_a_selected_warehouse_link', None)
            }
        except Exception:
            return {"is_enabled": False, "allowed_warehouse": None}