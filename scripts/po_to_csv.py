"""Frappe 13 port: convert isoft_crm/locale/*.po (gettext, Frappe 15+) into
isoft_crm/translations/*.csv, the translation format Frappe 13 loads.

Run from the app root after updating the .po files:
    ../../env/bin/python scripts/po_to_csv.py
"""
import csv
import glob
import os

from babel.messages.pofile import read_po

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out_dir = os.path.join(ROOT, "isoft_crm", "translations")
os.makedirs(out_dir, exist_ok=True)

for po_path in sorted(glob.glob(os.path.join(ROOT, "isoft_crm", "locale", "*.po"))):
	lang = os.path.basename(po_path)[:-3].replace("_", "-")
	with open(po_path, "rb") as f:
		catalog = read_po(f)
	rows = []
	for message in catalog:
		if not message.id or not message.string or message.fuzzy:
			continue
		if isinstance(message.id, (list, tuple)):
			continue  # plural forms are not supported by Frappe 13
		source, target = message.id.strip(), message.string.strip()
		if not target or source == target or "\n" in source or "\n" in target:
			continue
		rows.append((source, target, message.context or ""))
	if not rows:
		continue
	with open(os.path.join(out_dir, f"{lang}.csv"), "w", newline="", encoding="utf-8") as f:
		csv.writer(f, quoting=csv.QUOTE_MINIMAL).writerows(rows)
	print(f"{lang}: {len(rows)} translations")
