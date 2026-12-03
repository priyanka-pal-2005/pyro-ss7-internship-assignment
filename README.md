# Pyro Internship Assignment: SS7 / Telecom Signalling

Submitted by: **Priyanka Pal**

## Files

| File | What it is |
|------|------------|
| `Pyro_Assignment_Priyanka_Pal.pdf` | Report with answers to Parts A-E, both sequence diagrams, query results and code |
| `Pyro_Assignment_Priyanka_Pal.docx` | Same report as a Word file |
| `ota_analysis.sql` | MySQL 8 queries for Part C (Q8-Q12) |
| `ota_slots.py` | Part D Q13: slot table and bar chart from the CSV |
| `tbcd.py` | Part D Q14: `decode_tbcd` and `encode_tbcd` |
| `ota_report_sample.csv` | Sample data given in the assignment |
| `ota_slots.png` | Bar chart produced by `ota_slots.py` |

## How to run

```bash
pip install pandas matplotlib
python ota_slots.py ota_report_sample.csv   # prints slot table, saves ota_slots.png
python tbcd.py                              # runs the TBCD self-tests
```

For the SQL, run `ota_analysis.sql` in MySQL 8 (it creates the table, loads the sample data and runs the queries).
