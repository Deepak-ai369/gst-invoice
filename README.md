# gst

The arithmetic of an Indian tax invoice, and the two places it goes wrong.

Every invoicing product has to get these right, and both are easy to get subtly wrong:

- **Intra-state:** CGST and SGST are each half the rate, and each half is rounded separately. 18% on Rs 999 is 89.91 + 89.91, not 179.82 split after rounding.
- **Inter-state:** the whole rate is IGST, once.

On top of that the total is rounded to the nearest rupee and the difference is printed as its own line, so the tax lines still add up to the tax.

```
python3 gst.py invoice.json
python3 gst.py invoice.json --json
python3 gst.py --selftest
```

Standard library only. Money is integer paise until it is printed.

## On an invoice

```
$ python3 gst.py invoice.json
inter-state
  annual plan           1  taxable    4999.00  cgst     0.00  sgst     0.00  igst   899.82
  onboarding            2  taxable    1500.00  cgst     0.00  sgst     0.00  igst   270.00
  printed manual        3  taxable    1350.00  cgst     0.00  sgst     0.00  igst    67.50
  taxable    7849.00  cgst     0.00  sgst     0.00  igst  1237.32  round-off  -0.32  total    9086.00
```

Same items sold inside Uttarakhand split into CGST and SGST at half the rate each, and the round-off line absorbs the paise so the total stays a whole rupee.

## What the self-test checks

```
all checks passed
```

- 18% intra-state on Rs 999 gives 89.91 + 89.91, not a rounded 179.82 split
- 18% inter-state puts the whole 179.82 on IGST and nothing on CGST or SGST
- a 5% line at Rs 1,234.57 gives 30.86 a side and a -0.29 round-off to Rs 1,296.00
- a rate that is not 0, 5, 12, 18 or 28 is rejected rather than guessed

## What it is not

- It does not decide the place of supply; it takes the seller's state and the place of supply as given, because that is a rule book, not arithmetic.
- No cess, no reverse charge, no composition scheme, no credit notes, no e-invoice IRN.
- Rounding is half-up per component. If a jurisdiction wants a different convention, that is a line to change and a test to change with it.
