from __future__ import annotations

__version__ = "15.1.1"
__title__ = "ISOFT CRM"

# Frappe 13 port: register stand-ins for Frappe 14+ APIs before anything else loads.
from isoft_crm import frappe13_compat as _frappe13_compat

_frappe13_compat.install()
