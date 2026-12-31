# Power BI
**Connect:** Get data > MySQL database > server `127.0.0.1`, database `sentinelpay` (install MySQL Connector/NET if asked).
**Or CSV:** Reports page > Export CSV, then Get data > Text/CSV.

| Dashboard | Data | Visuals |
|---|---|---|
| Transaction overview | v_transaction_summary / All transactions | cards (count, sum amount), column by type, donut by status |
| Fraud monitoring | v_fraud_monitoring / Fraud alerts | cards, bar by reason, donut by risk, table |
| Monthly analytics | Monthly summary | line: month vs amount, legend type_code |
| Customer activity | Customer activity | bar: customer vs successful_amount |

Filter status = SUCCESS when totalling money.
