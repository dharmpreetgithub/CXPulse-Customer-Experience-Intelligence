# Test results

Run on 29 December 2026 from a fresh clone and a new virtual environment, after `python run_pipeline.py`. Linux, Python 3.13.18. The dashboard file was run separately from the rest to save time.

```
tests/test_analysis.py::test_weights_sum_to_one PASSED
tests/test_analysis.py::test_problem_counts_match_the_orders PASSED
tests/test_analysis.py::test_small_sellers_are_never_judged PASSED
tests/test_analysis.py::test_every_customer_has_one_segment PASSED
tests/test_analysis.py::test_recommendations_are_complete PASSED
tests/test_kpis.py::test_hand_worked_example PASSED
tests/test_kpis.py::test_python_matches_sql PASSED
tests/test_kpis.py::test_empty_selection_does_not_crash PASSED
tests/test_kpis.py::test_wilson_matches_known_value PASSED
tests/test_model.py::test_no_outcome_columns_are_features PASSED
tests/test_model.py::test_training_labels_known_before_each_cutoff PASSED
tests/test_model.py::test_seller_history_rebuilt_by_hand PASSED
tests/test_model.py::test_saved_model_reproduces_saved_scores PASSED
tests/test_model.py::test_explanation_adds_up_to_the_prediction PASSED
tests/test_model.py::test_reported_metrics_match_saved_scores PASSED
tests/test_simulator.py::test_no_change_returns_today PASSED
tests/test_simulator.py::test_hand_worked_late_lever PASSED
tests/test_simulator.py::test_late_levers_never_double_count PASSED
tests/test_simulator.py::test_everything_at_maximum_stays_valid PASSED
tests/test_simulator.py::test_more_effort_never_makes_things_worse PASSED
tests/test_simulator.py::test_rejects_impossible_input PASSED
tests/test_warehouse.py::test_published_row_counts PASSED
tests/test_warehouse.py::test_no_quality_check_fails PASSED
tests/test_warehouse.py::test_every_analysis_query_returns_rows[01_kpi_summary] PASSED
tests/test_warehouse.py::test_every_analysis_query_returns_rows[02_monthly_trend] PASSED
tests/test_warehouse.py::test_every_analysis_query_returns_rows[03_category_performance] PASSED
tests/test_warehouse.py::test_every_analysis_query_returns_rows[04_state_performance] PASSED
tests/test_warehouse.py::test_every_analysis_query_returns_rows[05_seller_scorecard] PASSED
tests/test_warehouse.py::test_every_analysis_query_returns_rows[06_delay_vs_review] PASSED
tests/test_warehouse.py::test_every_analysis_query_returns_rows[07_late_order_stages] PASSED
tests/test_warehouse.py::test_every_analysis_query_returns_rows[08_customer_rfm] PASSED
tests/test_warehouse.py::test_every_analysis_query_returns_rows[09_repeat_after_first_experience] PASSED
tests/test_warehouse.py::test_every_analysis_query_returns_rows[10_lane_performance] PASSED
tests/test_warehouse.py::test_every_analysis_query_returns_rows[11_freight_and_value_bands] PASSED
tests/test_warehouse.py::test_late_flag_by_hand PASSED
tests/test_warehouse.py::test_latest_review_is_kept PASSED
36 passed in 3.53s 
tests/test_dashboard.py::test_page_loads[overview] PASSED
tests/test_dashboard.py::test_page_loads[experience] PASSED
tests/test_dashboard.py::test_page_loads[delivery] PASSED
tests/test_dashboard.py::test_page_loads[root_cause] PASSED
tests/test_dashboard.py::test_page_loads[risk] PASSED
tests/test_dashboard.py::test_page_loads[simulator] PASSED
tests/test_dashboard.py::test_page_loads[recommendations] PASSED
tests/test_dashboard.py::test_filters_change_the_scope[overview] PASSED
tests/test_dashboard.py::test_filters_change_the_scope[experience] PASSED
tests/test_dashboard.py::test_filters_change_the_scope[delivery] PASSED
tests/test_dashboard.py::test_filters_change_the_scope[root_cause] PASSED
tests/test_dashboard.py::test_filters_change_the_scope[simulator] PASSED
tests/test_dashboard.py::test_tiny_and_empty_selections[overview] PASSED
tests/test_dashboard.py::test_tiny_and_empty_selections[experience] PASSED
tests/test_dashboard.py::test_tiny_and_empty_selections[delivery] PASSED
tests/test_dashboard.py::test_tiny_and_empty_selections[root_cause] PASSED
tests/test_dashboard.py::test_tiny_and_empty_selections[simulator] PASSED
tests/test_dashboard.py::test_simulator_responds PASSED
18 passed in 17.96s 
```

The same dashboard was also opened in Chrome: every page rendered without exceptions, and the state filter, scenario buttons and CSV download worked.
