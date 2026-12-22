# ISOFT CRM

ISOFT CRM is a fork of [Frappe CRM](https://github.com/frappe/crm) (upstream tag `v15.1.1`), ported to run on **Frappe 13 / ERPNext 13 / Python 3.8**, with ISOFT additions for sales teams working inside ERPNext.

The app is served at `/crm` on a site where it is installed.

## What is different from upstream

- **Runs on Frappe 13.** A compatibility layer (`isoft_crm/frappe13_compat.py`) and a request adapter (`isoft_crm/frappe13_api.py`) stand in for the Frappe 14+ APIs the CRM uses. Every port edit is marked `Frappe 13 port` in the code.
- **Package name is `isoft_crm`** (upstream: `crm`). DocType and module names are unchanged (`CRM Lead`, `CRM Deal`, module `FCRM`).
- **ERPNext 13 integration.** Every ERPNext Customer is a CRM Organization; deals create the Customer and open a pre-filled Quotation.
- **ISOFT features.** Visits and meetings, follow-up reminders, RFQ and quotation tracking, competitors and competitor prices, management support requests, sales reports.
- **Not available on Frappe 13:** scheduled ("send later") email, the automation engine, offline/PWA mode.

## Install on a Frappe 13 bench

The frontend is a Vue app built with Vite. It needs Node 20+ and is **not** built by `bench build`; the built files are not kept in this repository.

```bash
cd ~/frappe-bench/apps
git clone git@github.com:Chokor1/isoft_crm.git
../env/bin/pip install --no-deps -e isoft_crm
../env/bin/pip install twilio==8.5.0 phonenumbers "tldextract>=5.0.0" "backports.zoneinfo; python_version < '3.9'"

# register the app (check sites/apps.txt ends with a newline first)
echo isoft_crm >> ../sites/apps.txt

# build the frontend and link the assets
cd isoft_crm/frontend && yarn install --ignore-engines && yarn build
ln -s ~/frappe-bench/apps/isoft_crm/isoft_crm/public ~/frappe-bench/sites/assets/isoft_crm

cd ~/frappe-bench
bench --site <site> install-app isoft_crm
bench restart
```

`pip install --no-deps` matters: a plain install upgrades `requests` past the version Frappe 13 pins.

After changing frontend code: `cd apps/isoft_crm/frontend && yarn build`, then `bench restart`.

## Access

Users with the **Sales User**, **Sales Manager** or **System Manager** role can open `/crm`. A Sales Manager sees all leads and deals; a Sales User sees the ones they own or are assigned to.

## Translations

Upstream ships gettext `.po` files, which Frappe 13 does not load. Run `../../env/bin/python scripts/po_to_csv.py` from the app root to regenerate `isoft_crm/translations/*.csv` after editing `isoft_crm/locale/*.po`.

## License and credits

Licensed under the [GNU Affero General Public License v3.0](LICENSE), the same license as upstream.

Frappe CRM is developed by Frappe Technologies Pvt. Ltd. and contributors. This fork keeps the upstream history baseline (first commit) and copyright notices.
