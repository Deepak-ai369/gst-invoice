#!/usr/bin/env python3
"""gst - the arithmetic of an Indian tax invoice, and the two places it goes wrong.

Every invoicing product has to get these right, and both are easy to get subtly
wrong:

  intra-state  CGST and SGST are each half the rate, and each half is rounded
               separately, so 18% on Rs 999 is 89.91 + 89.91, not 179.82 split
               after rounding
  inter-state  the whole rate is IGST, once

On top of that the invoice total is rounded to the nearest rupee and the
difference appears as its own line, so the tax lines still add up to the tax.

    python3 gst.py invoice.json
    python3 gst.py --selftest

Standard library only. Money is integer paise until printed.
"""

import argparse
import json
import sys

RATES = {0, 5, 12, 18, 28}
PAISE = 100


def rupees(paise):
    return "%.2f" % (paise / PAISE)


def line_tax(qty, unit_price_paise, rate, intra_state):
    """Tax for one line, in paise, with each component rounded once."""
    taxable = qty * unit_price_paise
    if rate not in RATES:
        raise ValueError("GST rate %r is not one of %s" % (rate, sorted(RATES)))
    if intra_state:
        half = round(taxable * (rate / 2) / 100)
        return taxable, {"cgst": half, "sgst": half, "igst": 0}
    igst = round(taxable * rate / 100)
    return taxable, {"cgst": 0, "sgst": 0, "igst": igst}


def round_off(paise):
    """Nearest rupee, as a signed adjustment, the way an invoice prints it."""
    nearest = round(paise / PAISE) * PAISE
    return nearest - paise


def invoice(data):
    seller_state = data["seller_state"]
    place_of_supply = data["place_of_supply"]
    intra_state = seller_state.strip().lower() == place_of_supply.strip().lower()

    totals = {"taxable": 0, "cgst": 0, "sgst": 0, "igst": 0}
    lines = []
    for item in data["items"]:
        taxable, tax = line_tax(item["qty"], item["unit_price_paise"],
                                item["gst_rate"], intra_state)
        totals["taxable"] += taxable
        for key in ("cgst", "sgst", "igst"):
            totals[key] += tax[key]
        lines.append({
            "description": item.get("description", ""),
            "qty": item["qty"],
            "unit_price": rupees(item["unit_price_paise"]),
            "gst_rate": item["gst_rate"],
            "taxable": rupees(taxable),
            **{k: rupees(v) for k, v in tax.items()},
        })

    before_rounding = sum(totals.values())
    adjustment = round_off(before_rounding)
    return {
        "supply": "intra-state" if intra_state else "inter-state",
        "lines": lines,
        "taxable": rupees(totals["taxable"]),
        "cgst": rupees(totals["cgst"]),
        "sgst": rupees(totals["sgst"]),
        "igst": rupees(totals["igst"]),
        "round_off": rupees(adjustment),
        "total": rupees(before_rounding + adjustment),
        "_paise": {"before_rounding": before_rounding, "adjustment": adjustment},
    }


def selftest():
    failures = 0

    def check(name, got, want):
        nonlocal failures
        if got != want:
            failures += 1
            print("FAIL %s: got %r want %r" % (name, got, want))

    intra = invoice({
        "seller_state": "Uttarakhand", "place_of_supply": "Uttarakhand",
        "items": [{"description": "consulting", "qty": 1, "unit_price_paise": 99900,
                   "gst_rate": 18}],
    })
    check("intra_split", (intra["cgst"], intra["sgst"], intra["igst"]),
          ("89.91", "89.91", "0.00"))
    check("intra_total", intra["total"], "1179.00")

    inter = invoice({
        "seller_state": "Uttarakhand", "place_of_supply": "Karnataka",
        "items": [{"description": "consulting", "qty": 1, "unit_price_paise": 99900,
                   "gst_rate": 18}],
    })
    check("inter_igst", inter["igst"], "179.82")
    check("inter_split_empty", (inter["cgst"], inter["sgst"]), ("0.00", "0.00"))

    # Rounding: 5% on Rs 1,234.57 is 61.7285 -> 61.73, total 1296.30 -> round to 1296.00
    odd = invoice({
        "seller_state": "Maharashtra", "place_of_supply": "Maharashtra",
        "items": [{"description": "goods", "qty": 1, "unit_price_paise": 123457,
                   "gst_rate": 5}],
    })
    check("odd_cgst", odd["cgst"], "30.86")
    check("odd_total", odd["total"], "1296.00")
    check("round_off_line", odd["round_off"], "-0.29")

    try:
        invoice({"seller_state": "A", "place_of_supply": "A",
                 "items": [{"qty": 1, "unit_price_paise": 100, "gst_rate": 17}]})
        check("bad_rate", "no error", "ValueError")
    except ValueError:
        check("bad_rate", "ValueError", "ValueError")

    print("%d checks failed" % failures if failures else "all checks passed")
    return 1 if failures else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Indian tax invoice arithmetic.")
    parser.add_argument("invoice", nargs="?")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)

    if args.selftest:
        return selftest()
    if not args.invoice:
        parser.error("give an invoice.json, or --selftest")

    result = invoice(json.load(open(args.invoice, encoding="utf-8")))
    if args.json:
        print(json.dumps(result, indent=2))
        return 0
    print("%s" % result["supply"])
    for line in result["lines"]:
        print("  %-14s %8s  taxable %10s  cgst %8s  sgst %8s  igst %8s" % (
            line["description"], line["qty"], line["taxable"],
            line["cgst"], line["sgst"], line["igst"]))
    print("  taxable %10s  cgst %8s  sgst %8s  igst %8s  round-off %6s  total %10s" % (
        result["taxable"], result["cgst"], result["sgst"], result["igst"],
        result["round_off"], result["total"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
