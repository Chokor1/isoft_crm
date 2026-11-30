from __future__ import annotations

__version__ = "15.1.1"
__title__ = "Frappe CRM"

# Frappe 13 port: register stand-ins for Frappe 14+ APIs before anything else loads.
from crm import frappe13_compat as _frappe13_compat

_frappe13_compat.install()
