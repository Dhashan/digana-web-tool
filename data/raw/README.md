# data/raw

Original dataset files exactly as received (never edited after the dates below).

Files here are researcher-simulated data in MILCO's record structures, not real factory figures. Never commit real MILCO data. Git ignores every file in this folder except this README and `.gitkeep`, so the table below is the tracked record of what should be here.

## Files and versions (copied 18 Dec 2026; production files added the same day)

| File | Version | Notes sheet | SHA-256 (first 12) |
|---|---|---|---|
| Digana_Production_Data_2023.xlsx | 10 Dec 2026 version, unchanged (no cost-basis update: quantities only) | Yes | 7cf383d8dee3 |
| Digana_Production_Data_2024.xlsx | 10 Dec 2026 version, unchanged | Yes | 98495010baca |
| Digana_Production_Data_2025.xlsx | 10 Dec 2026 version, unchanged | Yes | d98db1ee77e9 |
| Digana_Production_Summary_2023-2025.xlsx | 10 Dec 2026 version, unchanged (built from the three yearly production workbooks) | Yes | 19b2874e9125 |
| Digana_Sales_Data_2023.xlsx | 14 Dec 2026, 11:22 cost-basis version | Yes | 0395693f796b |
| Digana_Sales_Data_2024.xlsx | 14 Dec 2026, 11:22 cost-basis version | Yes | 7bd05beddfd1 |
| Digana_Sales_Data_2025.xlsx | 14 Dec 2026, 11:22 cost-basis version | Yes | b5037395031b |
| Digana_Waste_Data_2023.xlsx | 14 Dec 2026, 11:22 cost-basis version | Yes | 8de3a54fc8af |
| Digana_Waste_Data_2024.xlsx | 14 Dec 2026, 11:22 cost-basis version | Yes | f1df01e1273f |
| Digana_Waste_Data_2025.xlsx | 14 Dec 2026, 11:22 cost-basis version | Yes | 75bb4f47cc9c |
| Digana_Unified_Monthly_Dataset_2023-2025.xlsx | 14 Dec 2026, 11:22 cost-basis version (864 product-months, 24 products, 36 months) | Yes | af6122cc97b5 |
| Digana_Events_2023-2025.xlsx | 10 Dec 2026 events (unchanged), Notes sheet added 16 Dec 2026 | Yes | ebe8996ce111 |
| Reference_Monthly_Milk_Production_1962-1975.xlsx | 10 Dec 2026 upload, unchanged | No | 287c07b2035e |

### What the versions mean

- **Cost basis (14 Dec, 11:22).** Every unit value is 0.68 × the shop price (for example UHT Milk Full Cream 450 ml = Rs 153; shop price Rs 225). Sales Value is therefore at cost, not revenue. Quantities are the same as in the 10 Dec version.
- **Superseded, do not use:** the 10 Dec shop-price version (UHT 450 ml = Rs 225) and the 14 Dec 10:35 distributor-price version (UHT 450 ml = Rs 190.35).
- **Notes sheets** were added on 14 Dec (Sales, Waste, Unified) and 16 Dec (Events). They label the data as simulated and give the valuation basis; no figures were changed.
- **Events file:** 9 injected over-production test scenarios, not real MILCO incidents.
- **Reference milk dataset:** a public monthly series of milk production in pounds per cow, January 1962 to December 1975 (168 months). Not MILCO data; used only as an external benchmark for the forecasting models. Confirm and cite its source before using it in the report.

- **Production files (10 Dec).** Quantities only (Net Products, Lab Sample, Damage, Total per product and pack size; cheese and ice cream have quantity only), so the cost-basis update did not touch them. Only one version exists. Their Notes sheets label them as simulated. Known label slip: in the 2024 and 2025 workbooks the Notes sheet's title (cell A1) reads "Ice Cream Production" instead of a Notes title; the content is unaffected.

## Not in this folder

Nothing outstanding: all source files used by the notebooks are here.
