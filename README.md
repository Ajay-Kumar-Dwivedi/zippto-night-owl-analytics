# Zippto – Night Owl Analytics

An end-to-end data analytics project evaluating the business performance, operational efficiency, and financial viability of a late-night delivery experiment at Zippto, a 10-minute grocery app.

- **Live dashboard:** [zippto-night-owl-ajay.streamlit.app](https://zippto-night-owl-ajay.streamlit.app)
- **Report and CFO memo:** [Documentation/Zippto_Night_Owl_Report.pdf](Documentation/Zippto_Night_Owl_Report.pdf)
- **Answers to the 12 questions:** [sql/03_answer_table.sql](sql/03_answer_table.sql)

| Part of the brief | Where to find it |
|---|---|
| Data quality | Report, section 1, and `notebooks/02_data_quality_audit.ipynb` |
| Unit economics | Report, section 2, and `notebooks/03_unit_economics.ipynb` |
| 12 questions | Report, section 3, and `sql/03_answer_table.sql` |
| Experiment readout | Report, section 4, and `notebooks/04_experiment_analysis.ipynb` |
| Dashboard | Live link above, and `dashboard/app.py` |
| CFO memo | Report, page 1 |
| AI judgment | Report, section 6 |
| Bonus analysis | Report, section 7 |

## 1. Project Overview

Zippto is a 10-minute grocery app. It launched delivery between **12:00 AM and 4:00 AM IST** in four cities on 28 September 2026.

This project uses 16 weeks of orders, including an 8-week experiment, to understand whether offering free delivery can increase customer activity while maintaining sustainable contribution margins.

The analysis combines Python, SQL, statistical testing, Streamlit, and Power BI to transform raw operational data into actionable business insights.

## 2. Business Problem

Zippto wanted to understand whether offering free delivery during late-night hours would:

- Increase customer orders.
- Improve customer conversion and engagement.
- Generate sustainable contribution margins.
- Improve the overall performance of night operations.

The key business challenge was to determine whether increased order activity could justify the additional operational costs.

## 3. Project Objectives

- Understand the overall dataset and its quality.
- Clean and prepare raw operational data.
- Analyze night-time delivery operations.
- Calculate revenue, costs, and contribution margins.
- Compare free-delivery and control groups.
- Perform statistical hypothesis testing.
- Identify city-level operational differences.
- Build a live interactive dashboard.
- Provide data-driven business recommendations.

## 4. Dataset Description

The project uses multiple datasets containing:

- Orders
- Customers
- Stores
- Riders
- Experiment assignments
- Rider costs by hour
- Business cost assumptions

**Experiment details:**
- Data: 16 weeks (3 August to 22 November 2026)
- Experiment: 8 weeks, 56 nights (28 September to 22 November 2026)
- Operating window: 12:00 AM–4:00 AM IST
- Cities: Bengaluru, Gurugram, Hyderabad, and Mumbai
- Treatment group: Free delivery
- Control group: Regular delivery pricing

## 5. Tools and Technologies

| Tool | Purpose |
|---|---|
| Python | Data analysis and processing |
| Pandas | Data cleaning and manipulation |
| NumPy | Numerical calculations |
| Matplotlib | Data visualization |
| Seaborn | Statistical visualization |
| SciPy | Statistical hypothesis testing |
| MySQL | Data storage and SQL analysis |
| SQL | Business queries and data analysis |
| Streamlit and Plotly | Live interactive dashboard |
| Power BI | Desktop dashboard |
| Jupyter Notebook | Exploratory analysis |
| Git & GitHub | Version control |

## 6. Project Workflow

1. Dataset understanding
2. Data quality audit
3. Data cleaning and preprocessing
4. MySQL database setup
5. SQL-based business analysis
6. Unit economics analysis
7. Experiment analysis
8. Statistical hypothesis testing
9. Power BI and live dashboard development
10. Business recommendations and documentation

## 7. Key Business Findings

### Night Operations

| Metric | Result |
|---|---:|
| Night delivered orders | 29,343 |
| Night GMV | ₹1,39,40,154.26 |
| Night net revenue | ₹33,36,581.57 |
| Night contribution margin | -₹6,31,513.43 |
| Contribution margin per order | -₹21.52 |
| Night order share | 16.89% |
| Average order value | ₹475.08 |
| Repeat customer rate | 85.72% |
| On-time delivery rate | 80.31% |
| Refund rate | 2.72% |

### City-Level Contribution Margin per Order

| City | Contribution Margin |
|---|---:|
| Bengaluru | -₹1.77 |
| Gurugram | -₹50.65 |
| Hyderabad | -₹52.14 |
| Mumbai | -₹9.41 |

Bengaluru and Mumbai performed relatively better than Gurugram and Hyderabad in terms of contribution margin per order.

### Free Delivery Experiment

| Metric | Result |
|---|---:|
| Control customers | 20,902 |
| Free delivery customers | 21,098 |
| Control night orders | 13,589 |
| Free delivery night orders | 15,754 |
| Order frequency lift | +14.85% |
| Conversion lift | +0.35 percentage points |
| Contribution margin difference per customer | -₹19.17 |
| Order frequency, Welch's t-test p-value | 1.66 × 10⁻¹⁰ |
| Conversion, two-proportion z-test p-value | 0.377 |

The free-delivery group ordered significantly more often, but conversion did not change significantly. The lift faded from 36.6% in week 1 to zero in week 8.

The offer cost ₹12.48 of margin per customer before store costs, so the extra orders did not pay for the lost fees.

## 8. Statistical Analysis

| Question | Test | p-value | Result (5% level) |
|---|---|---:|---|
| Were the groups alike before launch (orders per customer)? | Mann–Whitney U | 0.5467 | No significant difference |
| Did night orders per customer change? | Welch's t-test | 1.66 × 10⁻¹⁰ | Significant increase |
| Did conversion change? | Two-proportion z-test | 0.3773 | Not significant |
| Did average order value change? | Welch's t-test | 0.7072 | Not significant |
| Did margin per customer change? | Welch's t-test | 4.88 × 10⁻¹⁷⁴ | Significant decrease |

## 9. Power BI Dashboard

The interactive Power BI report contains four pages:

1. **Executive Overview** – Overall business performance and key KPIs.
2. **Night Operations** – Night-time delivery performance and city comparisons.
3. **Unit Economics** – Revenue, operating costs, and contribution margins.
4. **Experiment Analysis** – Comparison of free-delivery and control groups.

### Dashboard Preview

Open the Power BI report PDF in the `PowerBI` folder to view the exported dashboard.

- Power BI file: [PowerBI/Zippto_Night_Owl_Analytics.pbix](PowerBI/Zippto_Night_Owl_Analytics.pbix) (open it in Power BI Desktop)
- PDF report: [PowerBI/Zippto_Night_Owl_Analytics.pdf](PowerBI/Zippto_Night_Owl_Analytics.pdf)

**Known limits of the Power BI version.** The live dashboard replaces it for final figures.

- The city margin chart on page 1 charges each city the night store cost of all four cities, so the losses look too large. The city table in section 7 has the correct figures.
- "Delivered Orders" on page 1 counts from 28 August, and "Day Orders" covers all 16 weeks. The other figures start at the launch.

## 10. Project Structure

```text
zippto-night-owl-analytics/
│
├── data/
│   ├── raw/
│   └── processed/
│
├── notebooks/
│   ├── 01_dataset_understanding.ipynb
│   ├── 02_data_quality_audit.ipynb
│   ├── 03_unit_economics.ipynb
│   └── 04_experiment_analysis.ipynb
│
├── sql/
│   ├── 01_database_setup.sql
│   ├── 02_business_questions.sql
│   └── 03_answer_table.sql
│
├── Documentation/
│   ├── Project_Explanation.docx
│   ├── Zippto_Night_Owl_Report.docx
│   └── Zippto_Night_Owl_Report.pdf
│
├── PowerBI/
│   ├── Zippto_Night_Owl_Analytics.pbix
│   └── Zippto_Night_Owl_Analytics.pdf
│
├── .streamlit/config.toml
├── dashboard/
│   ├── app.py
│   ├── requirements.txt
│   └── data/
│
├── src/
│   └── rebuild.py
│
├── .gitignore
├── requirements.txt
└── README.md
```

## 11. Business Recommendations

Based on the analysis:

- Stop free night delivery and charge the normal ₹25 fee.
- Keep nights in Bengaluru and Mumbai. Pause them in Gurugram and Hyderabad.
- Investigate the high negative contribution margins in Gurugram and Hyderabad.
- Improve on-time delivery performance.
- Review rider and store operating costs.
- Monitor contribution margin alongside order growth.
- Run further experiments before making large-scale pricing decisions.

## 12. Limitations and Future Scope

Potential future improvements include:

- Customer segmentation and retention analysis.
- Delivery-time prediction.
- Rider allocation optimization.
- City-level demand forecasting.
- Automated reporting pipelines.
- Deployment of analytical models through APIs.

## 13. How to Explore This Project

1. Review the project documentation.
2. Explore the Jupyter notebooks in sequence.
3. Review the SQL scripts.
4. Open the Power BI PDF for a quick overview.
5. Open the `.pbix` file in Power BI Desktop to interact with the dashboard.
6. To run the live dashboard yourself: `pip install -r dashboard/requirements.txt`, then `streamlit run dashboard/app.py`.
7. To rebuild every answer from the raw data: unzip the dataset into `data/raw`, then run `python src/rebuild.py`.

---

## Author

**Ajay Kumar Dwivedi**

GitHub: [Ajay-Kumar-Dwivedi](https://github.com/Ajay-Kumar-Dwivedi)

Project Repository: [Zippto Night Owl Analytics](https://github.com/Ajay-Kumar-Dwivedi/zippto-night-owl-analytics)

---

*This project was developed as a practical end-to-end data analytics case study using Python, SQL, statistical analysis, Streamlit, and Power BI.*