# Data quality report

Generated (UTC): `2026-12-05T00:14:10.468081+00:00`

## Ingested sources

- **ntpf** `OP` bytes=45008 sha256=`2b3cff98f5f686f3036c68b7db1a8fe84d49c06e005626098676ce916e591ca0`
  - URL: https://www.ntpf.ie/app/uploads/2024/10/OpenData_OPNational01_2021-1.csv
  - Licence: Re-use of Public Sector Information Regulations 2005 (S.I. 279 of 2005)
- **ntpf** `OP` bytes=67888 sha256=`85bdf7371da7ba0b73318a7545fe1a88513896eeb918792b7eb5932ae9117bc2`
  - URL: https://www.ntpf.ie/app/uploads/2024/10/OpenData_OPNational01_2022.csv
  - Licence: Re-use of Public Sector Information Regulations 2005 (S.I. 279 of 2005)
- **ntpf** `OP` bytes=68119 sha256=`17dc91f7a8fafc90e832155340c279d08f62a24208df89484e5b16543db2e271`
  - URL: https://www.ntpf.ie/app/uploads/2024/10/OpenData_OPNational01_2023-2.csv
  - Licence: Re-use of Public Sector Information Regulations 2005 (S.I. 279 of 2005)
- **ntpf** `OP` bytes=68934 sha256=`229b90b77d28eb88d92d69222d41190930c73cba18cad712be98d5091193458c`
  - URL: https://www.ntpf.ie/app/uploads/2025/01/OpenData_OPNational01_2024-1.csv
  - Licence: Re-use of Public Sector Information Regulations 2005 (S.I. 279 of 2005)
- **ntpf** `OP` bytes=68966 sha256=`35013999f5d70734723fe978412e36d2b7d3ae9be268f43a304f58ea6b1da261`
  - URL: https://www.ntpf.ie/app/uploads/2026/01/OpenData_OPNational01_2025.csv
  - Licence: Re-use of Public Sector Information Regulations 2005 (S.I. 279 of 2005)
- **ntpf** `OP` bytes=58090 sha256=`e716512ec787ff1d0632bc954bdf01882f59e3c0cf6da123cb11ae5d5c9f6319`
  - URL: https://www.ntpf.ie/app/uploads/2026/11/OpenData_OPNational01_2026.csv
  - Licence: Re-use of Public Sector Information Regulations 2005 (S.I. 279 of 2005)
- **ntpf** `OP` bytes=58205 sha256=`da20d5bd35af6fa5d9cc19c1dbaede894ce82da2795097f9c3045b8f7f3a0135`
  - URL: https://www.ntpf.ie/app/uploads/2026/01/OpenData_OPNational02_2025.csv
  - Licence: Re-use of Public Sector Information Regulations 2005 (S.I. 279 of 2005)
- **ntpf** `IPDC` bytes=56531 sha256=`24e563ec6529aa373d63756bea6eeb32545a4fe600f6186fff38e917dd7c6859`
  - URL: https://www.ntpf.ie/app/uploads/2026/01/OpenData_IPDCNational01_2025.csv
  - Licence: Re-use of Public Sector Information Regulations 2005 (S.I. 279 of 2005)
- **ntpf** `IPDC` bytes=48303 sha256=`8f72121d38ece6bff5007398877e3d0297dd9e2dc8c5466490cd0d15b52a722e`
  - URL: https://www.ntpf.ie/app/uploads/2026/11/OpenData_IPDCNational01_2026.csv
  - Licence: Re-use of Public Sector Information Regulations 2005 (S.I. 279 of 2005)
- **jq12** `` bytes=17936 sha256=`018ba5375e0aecf56b8c7675aadd8b62bbde1efdd44169b99d8215a57dcc77c2`
  - URL: https://assets.gov.ie/static/documents/e8447b71/JQ12_-_Hospital_Activities.csv
  - Licence: Creative Commons Attribution 4.0
- **cso_pxstat** `KTA30` bytes=14187 sha256=`487eeddf347d3b2f68e11eb5f6667eec0bb3e6a4f1b41e1027c49c8224636308`
  - URL: https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/KTA30/CSV/1.0/en
  - Licence: Creative Commons Attribution 4.0
- **cso_pxstat** `HIPE03` bytes=2703 sha256=`8a5626184688db8712f91736cab28875b076d720f86a648facf836ed3490e9d2`
  - URL: https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/HIPE03/CSV/1.0/en
  - Licence: Creative Commons Attribution 4.0
- **cso_pxstat** `HIPE06` bytes=2605 sha256=`9307452179fe57c17a6f224333ba112adb91f3abd28c44b0bfd1064adeb66724`
  - URL: https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/HIPE06/CSV/1.0/en
  - Licence: Creative Commons Attribution 4.0

## Waiting list (OP national, Adult+Child)

- **care_type**: OP
- **grain**: national
- **adult_child**: All
- **n_rows_national_all**: 66
- **n_distinct_months**: 66
- **month_start**: 2021-04
- **month_end**: 2026-10
- **missing_months_in_span**: ['2021-06']
- **n_missing_months_in_span**: 1
- **latest_total_waiting**: 699992.0
- **min_total_waiting**: 557187.0
- **max_total_waiting**: 699992.0

## Activity tables

- **jq12**: {'rows': 140, 'years': [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024], 'n_break_flag_rows': 14, 'inpatient_discharges_years': [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]}
- **kta30**: {'rows': 154, 'years': [2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]}
- **hipe03**: {'rows': 30, 'years': [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]}
- **hipe06**: {'rows': 30, 'years': [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]}

## Issues

- OP national series has 1 missing month(s) in span: ['2021-06']

## Forecast artefacts

- {'metrics_file': '/agent/healthcare-demand-analytics/reports/forecast_metrics.csv', 'rows': 10, 'models': ['ets', 'moving_average', 'random_forest', 'sarima', 'seasonal_naive'], 'splits': ['test', 'validation']}
