"""Bank export in format XYZ (fixed requirement fees-F1, see .amber/behavior/fees/attachments/bank-xyz.md)."""
from xml.sax.saxutils import escape

from fees import billing, format_amount


def export_xyz(db, year):
    """Return (text, number of payments). Members without an IBAN are left out."""
    payments = [(m, cents) for m, cents in billing(db, year) if m["iban"]]
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<bankexport format="xyz" version="1">']
    for member, cents in payments:
        lines += ["  <payment>",
                  "    <name>%s</name>" % escape(member["name"]),
                  "    <iban>%s</iban>" % escape(member["iban"]),
                  '    <amount currency="EUR">%s</amount>' % format_amount(cents),
                  "    <reference>FEE-%d-%04d</reference>" % (year, member["id"]),
                  "  </payment>"]
    total = sum(cents for _, cents in payments)
    lines += ['  <total count="%d" currency="EUR">%s</total>' % (len(payments), format_amount(total)),
              "</bankexport>"]
    return "\n".join(lines) + "\n", len(payments)
