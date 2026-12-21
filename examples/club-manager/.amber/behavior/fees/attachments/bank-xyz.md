# Bank export format XYZ (version 1)

Literal description from the house bank. The treasurer uploads the file in the bank portal for direct debits.

- Encoding UTF-8, line ending LF, two-space indentation, one trailing newline.
- Root element `bankexport` with the attributes `format="xyz"` and `version="1"`.
- One `payment` element per payment, in ascending member number, with these children in this order:
  `name`, `iban`, `amount` (attribute `currency="EUR"`, two decimals, dot as separator),
  `reference` (`FEE-<year>-<member number with four digits>`).
- The last child of the root is `total` with the attributes `count` (number of payments) and `currency="EUR"`;
  its text is the sum of all amounts with two decimals.
- Text values escape `&`, `<` and `>`.

Example:

    <?xml version="1.0" encoding="UTF-8"?>
    <bankexport format="xyz" version="1">
      <payment>
        <name>Anna Berg</name>
        <iban>DE02120300000000202051</iban>
        <amount currency="EUR">60.00</amount>
        <reference>FEE-2026-0001</reference>
      </payment>
      <total count="1" currency="EUR">60.00</total>
    </bankexport>
