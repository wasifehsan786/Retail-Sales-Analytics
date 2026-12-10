# Power BI report

`Retail.pbip` is a Power BI project (TMDL model + PBIR report), so every measure, page and visual is a readable text file under version control.

| Page | What it answers |
|---|---|
| Overview | Sales against last year, weekly trend, top or fastest-growing departments (bookmark toggle), productivity by store type, holiday lift |
| Stores | Store size against sales per sq ft, leaderboard; right-click a store → **Store Detail** |
| Holidays & Markdowns | Department lift in peak weeks, markdown spend against growth, what-if markdown slider |
| Forecast | Next 8 weeks with 80% range, error against "same week last year", back-test |

Every page has a reset button and page navigation; the Overview page has a phone layout.

**Open:** Power BI Desktop → File → Open → `Retail.pbip`, then Refresh. The model reads the CSV marts from this repository on GitHub (parameter `MartsUrl`); point it at a local `data/marts/` folder URL to work offline.

**Rebuild and check:**

```bash
python powerbi/build_pbip.py
git clone --depth 1 https://github.com/microsoft/json-schemas /tmp/json-schemas
python powerbi/validate.py /tmp/json-schemas
```
