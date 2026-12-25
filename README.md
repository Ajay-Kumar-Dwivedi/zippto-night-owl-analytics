# Zippto – Night Owl Analytics

An end-to-end data analytics project evaluating the business performance, operational efficiency, and financial viability of a late-night food delivery experiment.

## 1. Project Overview

Zippto operates a late-night food delivery service between **12:00 AM and 4:00 AM IST** across four cities.

This project analyzes a 16-week experiment to understand whether offering free delivery can increase customer activity while maintaining sustainable contribution margins.

The analysis combines Python, SQL, statistical testing, and Power BI to transform raw operational data into actionable business insights.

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
- Build an interactive Power BI dashboard.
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
- Duration: 16 weeks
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
| Power BI | Interactive dashboards |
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
9. Power BI dashboard development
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
| Mann–Whitney U p-value | 0.5467 |

The free-delivery group generated higher order activity, but the statistical test did not establish a significant difference in order frequency.

The treatment group also experienced weaker contribution margin performance.

## 8. Statistical Analysis

The project uses the Mann–Whitney U test to compare customer-level night order frequency between the treatment and control groups.

- Null hypothesis (H₀): There is no difference in customer-level order frequency between the groups.
- Alternative hypothesis (H₁): There is a difference in customer-level order frequency between the groups.
- Significance level: 0.05
- p-value: 0.5467

Since the p-value is greater than 0.05, the analysis does not reject the null hypothesis.

## 9. Power BI Dashboard

The interactive Power BI report contains four pages:

1. **Executive Overview** – Overall business performance and key KPIs.
2. **Night Operations** – Night-time delivery performance and city comparisons.
3. **Unit Economics** – Revenue, operating costs, and contribution margins.
4. **Experiment Analysis** – Comparison of free-delivery and control groups.

### Dashboard Preview

Open the Power BI report PDF in the `PowerBI` folder to view the exported dashboard.

- Power BI file: `PowerBI/Zippto_Night_Owl_Analytics.pbix`
- PDF report: `PowerBI/Zippto_Night_Owl_Analytics.pdf`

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
│   └── 02_business_questions.sql
│
├── Documentation/
│   └── Project_Explanation.docx
│
├── PowerBI/
│   ├── Zippto_Night_Owl_Analytics.pbix
│   └── Zippto_Night_Owl_Analytics.pdf
│
├── src/
├── tests/
├── .gitignore
└── README.md
```

## 11. Business Recommendations

Based on the analysis:

- Avoid introducing unrestricted free delivery across all night operations.
- Investigate the high negative contribution margins in Gurugram and Hyderabad.
- Improve on-time delivery performance.
- Review rider and store operating costs.
- Consider targeted promotions rather than universal free delivery.
- Monitor contribution margin alongside order growth.
- Run further experiments before making large-scale pricing decisions.

## 12. Limitations and Future Scope

Potential future improvements include:

- Demand forecasting for late-night orders.
- Customer segmentation and retention analysis.
- Delivery-time prediction.
- Rider allocation optimization.
- City-level profitability forecasting.
- Automated reporting pipelines.
- Deployment of analytical models through APIs.

## 13. How to Explore This Project

1. Review the project documentation.
2. Explore the Jupyter notebooks in sequence.
3. Review the SQL scripts.
4. Open the Power BI PDF for a quick overview.
5. Open the `.pbix` file in Power BI Desktop to interact with the dashboard.

## Power BI Dashboard

The project includes four dashboard pages:
1. Executive Overview
2. Night Operations
3. Unit Economics
4. Experiment Analysis

- [View Dashboard Report (PDF)](PowerBI/Zippto_Night_Owl_Analytics.pdf)
- [Download Interactive Dashboard (PBIX)](PowerBI/Zippto_Night_Owl_Analytics.pbix)

**Note:** Download the PBIX file and open it using Power BI Desktop to interact with the dashboard.

---

## Author

**Ajay Kumar Dwivedi**

GitHub: [Ajay-Kumar-Dwivedi](https://github.com/Ajay-Kumar-Dwivedi)

Project Repository: [Zippto Night Owl Analytics](https://github.com/Ajay-Kumar-Dwivedi/zippto-night-owl-analytics)

---

*This project was developed as a practical end-to-end data analytics case study using Python, SQL, statistical analysis, and Power BI.*