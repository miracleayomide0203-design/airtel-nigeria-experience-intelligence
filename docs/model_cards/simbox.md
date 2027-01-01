# SIM-box detector

- **Method:** isolation forest on daily call profiles: outgoing calls, distinct callees, incoming ratio, SMS ratio, cell changes, night share, call length, IMEI changes and data use.
- **Test data:** 40,760 lines, including legitimate heavy callers.
- **Result:** precision 0.87 on the top-ranked lines.
