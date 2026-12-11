# Sheet setup

## Tab 1: `Data`

| Column | Field | Filled by |
|---|---|---|
| A | shipment_id | API |
| B | name | API |
| C | destination | API |
| D | status | API |
| E | shipped | API |
| F | received | API |
| G | last_synced | Automation |
| H | owner | People |
| I | notes | People |

Use one header colour for each group, so nobody types into a column the automation controls.

## Tab 2: `Tracker`

This is the tab the team opens. It avoids the manual drag-down: each formula goes in row 2 once and fills the whole column. They are a suggested improvement and were not part of the original sheet, so test them on a copy first.

Show the data (A2):
```
=ARRAYFORMULA(IF(Data!A2:A="","",Data!A2:I))
```

Discrepancy, for closed shipments only (J2):
```
=ARRAYFORMULA(IF(Data!D2:D="CLOSED",Data!E2:E-Data!F2:F,""))
```

Created date, read from a name like `STA (01/05/2030 09:12)-WH1` (K2, format the column as a date):
```
=ARRAYFORMULA(IFERROR(DATEVALUE(REGEXREPLACE(Data!B2:B,".*\((\d{2})/(\d{2})/(\d{4}).*","$3-$1-$2")),""))
```

Lookup from another spreadsheet (L2):
```
=ARRAYFORMULA(IF(Data!C2:C="","",IFERROR(VLOOKUP(Data!C2:C,IMPORTRANGE("YOUR_SHEET_ID","Destinations!A:B"),2,FALSE),"not found")))
```

`IMPORTRANGE` shows an error until someone opens the sheet and clicks "Allow access" once.

Keep these formulas out of the `Data` tab. Column formulas can make Google Sheets treat empty rows as used, and new rows then land at the bottom of the sheet.

## Follow-up view

Add a filter view on `Tracker` where discrepancy is greater than 0.
