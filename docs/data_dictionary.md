# Data dictionary – Digana monthly dataset (clean)

**SIMULATED DATA. Researcher-constructed in the record structures provided by MILCO Digana's Production, Marketing and Quality & Waste departments. These are not MILCO's records and must not be cited as factory figures.**

- **File:** `data/processed/digana_monthly_clean.csv`
- **Rows:** 864
- **Grain:** one row per product per month
- **Date range:** 2023-01-01 to 2025-12-01 (36 months, 24 products)
- **Dataset version:** `unified_2023-2025_cost-basis_2026-12-14`
- **SHA-256 of the clean CSV:** `0c698f87063026d2c955747e823fe9b11ea6307e0c1de10a2d8cb8df143976ce`
- **Made:** 18 Dec 2026
- **Made by:** `notebooks/03_clean_dataset.ipynb`

**Value basis.** All money values are at cost: 0.68 × the shop price (e.g. UHT Milk Full Cream 450 ml: Rs 153 cost vs Rs 225 shop). They are not revenue, income, profit or margin.

**Data rule.** Damage is already included in waste_units; never add them together.

## Columns

| Column | Description | Type | Unit | Allowed values / range | Missing values | Source file and field |
|---|---|---|---|---|---|---|
| date | First day of the month the row covers | date (yyyy-mm-dd) | – | 2023-01-01 to 2025-12-01; 1st of each month; 36 dates | none | Derived in notebook 01 from Year and Month |
| period_type | Length of the period each row covers (decision D-06) | text | – | "month" | none | Derived in notebook 01 |
| year | Calendar year | whole number | – | 2023 to 2025 | none | Digana_Unified_Monthly_Dataset_2023-2025.xlsx, Long Format sheet (Year); renamed on loading |
| month | Month name | text | – | 12 English month names, January to December | none | Digana_Unified_Monthly_Dataset_2023-2025.xlsx, Long Format sheet (Month); renamed on loading |
| section | Product section | text | – | "Ice Cream", "Processed Cheese", "Sterilised Milk", "UHT Milk", "Yoghurt" | none | Digana_Unified_Monthly_Dataset_2023-2025.xlsx, Long Format sheet (Section); renamed on loading |
| product | Product name, without the size | text | – | 19 distinct values | none | Digana_Unified_Monthly_Dataset_2023-2025.xlsx, Long Format sheet (Product); renamed on loading |
| size | Pack size | text | – | 14 distinct values | none | Digana_Unified_Monthly_Dataset_2023-2025.xlsx, Long Format sheet (Size); renamed on loading |
| product_id | Product key: product + ' ' + size. With date, it identifies a row | text | – | 24 distinct values | none | Derived in notebook 01 |
| net_products | Units produced in the month, net | whole number (nullable) | units | 1,065 to 949,098 | none | Digana_Production_Data_2023–2025.xlsx (Net Products on the UHT Milk, Sterilised Milk and Yoghurt sheets; the single quantity column on the Processed Cheese and Ice Cream sheets), via the Unified Long Format sheet; verified against Digana_Production_Data_2023–2025.xlsx: 864/864 (net_products), 216/216 (lab_sample, damage) |
| lab_sample | Units taken for laboratory testing | whole number (nullable) | units | 28 to 720 | 648 rows: the 18 products that don't record it (ice cream and processed cheese); empty, never 0 | Digana_Production_Data_2023–2025.xlsx (Lab Sample), via the Unified Long Format sheet; verified against Digana_Production_Data_2023–2025.xlsx: 864/864 (net_products), 216/216 (lab_sample, damage) |
| damage | Units damaged at the factory. Already counted inside waste: never add it to waste | whole number (nullable) | units | 49 to 7,676 | 648 rows: the 18 products that don't record it (ice cream and processed cheese); empty, never 0 | Digana_Production_Data_2023–2025.xlsx (Damage), via the Unified Long Format sheet; verified against Digana_Production_Data_2023–2025.xlsx: 864/864 (net_products), 216/216 (lab_sample, damage) |
| units_sold | Units sold in the month | whole number (nullable) | units | 1,003 to 930,281 | none | Digana_Sales_Data_2023–2025.xlsx (Monthly Quantity), 14 Dec 2026 cost-basis version |
| unit_cost_rs | Cost per unit: 0.68 × the shop price. Not a selling price | decimal (2 places) | Rs per unit | 47.60 to 2,720.00 | none | Digana_Sales_Data_2023–2025.xlsx (Unit Value (Rs)), 14 Dec 2026 cost-basis version |
| sales_cost_rs | Cost of the goods sold: units_sold × unit_cost_rs. Not revenue | decimal (2 places) | Rs | 540,498.00 to 50,086,515.20 | none | Digana_Sales_Data_2023–2025.xlsx (Sales Value (Rs)), 14 Dec 2026 cost-basis version |
| waste_units | Units removed as waste in the month, including damaged units | whole number (nullable) | units | 3 to 128,089 | none | Digana_Waste_Data_2023–2025.xlsx (Waste Records: Quantity, summed per product-month), 14 Dec 2026 cost-basis version |
| waste_cost_rs | Waste at cost: waste_units × unit_cost_rs | decimal (2 places) | Rs | 2,499.00 to 6,968,041.60 | none | Digana_Waste_Data_2023–2025.xlsx (Waste Records: Value (Rs), summed per product-month), 14 Dec 2026 cost-basis version |
| expired_unsold_units | Units removed because they expired unsold; part of waste | whole number (nullable) | units | 0 to 119,975 | none | Digana_Waste_Data_2023–2025.xlsx (Waste Records: Quantity of the rows with the reason 'Expired (unsold stock)'), 14 Dec 2026 cost-basis version |
| data_origin | Whether the figures are real or simulated | text | – | "simulated" | none | Derived in notebook 03 |
| dataset_version | Version of the source dataset | text | – | "unified_2023-2025_cost-basis_2026-12-14" | none | Derived in notebook 03 |

## Known limitations

- Monthly grain only: the factory's own records are daily.
- Demand is censored: orders that could not be filled, or were only partly filled, are not recorded, so sales understate demand whenever supply ran short.
- The Unit Values sheets in the waste files are titled "factory price", although the values are at cost basis (0.68 × the shop price).
- The Notes sheets of the 2024 and 2025 production workbooks are titled 'Ice Cream Production' (cell A1); contents unaffected.
- The Events file (Digana_Events_2023-2025.xlsx) holds injected over-production test scenarios, not real MILCO incidents.
