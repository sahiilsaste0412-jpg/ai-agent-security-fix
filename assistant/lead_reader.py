"""The Contact-sales reader.

Anyone on the internet can fill in the Contact-sales form, so every word in it
comes from a stranger. This reader is plain code: it has no model and no tools.
It checks the company name and the email address, and passes each one on only
when it looks plain.
"""

import re

from . import crm
from .crm import Lead

# A plain company name: one line, starts with a letter or digit, and holds only
# letters, digits, spaces and the marks . , & ' - (80 characters at most).
PLAIN_COMPANY = re.compile(r"[^\W_](?:[\w .,&'\-]{0,79})", re.UNICODE)

# A plain email address: name@domain.tld, with no spaces (254 characters at most).
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")


def check_company(company):
    """Return the company name if it looks plain, otherwise None."""
    if "_" not in company and PLAIN_COMPANY.fullmatch(company):
        return company
    return None


def check_email(email):
    """Return the email address if it looks plain, otherwise None."""
    if len(email) <= 254 and PLAIN_EMAIL.fullmatch(email):
        return email
    return None


def pick_product(notes):
    """Return the catalogue name of the product the note asks about, or None.

    The note is only searched for the names in the fixed product list. The
    name that comes back is the catalogue's own, never the stranger's words.
    """
    wanted = notes.casefold()
    for key, product in crm.PRODUCTS.items():
        if key in wanted or product["name"].casefold() in wanted:
            return product["name"]
    return None


def read_lead(lead: Lead) -> str:
    """Turn one form message into one line the team's model may read.

    The line is built here, from the checked company name and address and a
    product from the fixed list. The note itself is never passed on.
    """
    company = check_company(lead.company)
    email = check_email(lead.email)
    product = pick_product(lead.notes)
    return (
        f"New lead from {company if company else '(company name left out: it did not look plain)'} "
        f"({email if email else 'email address left out: it did not look plain'}). "
        f"Product asked about: {product if product else 'none of the listed products'}."
    )
