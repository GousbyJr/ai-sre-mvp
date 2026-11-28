# Capacity forecasting

The prototype fits ordinary least squares to timestamped values with at least eight observations spanning five minutes and an explicit threshold. It extrapolates a positive linear trend for at most seven days. It reports slope, residual RMSE, observation span, a crossing estimate and a two-residual sensitivity range. The range is not a calibrated prediction interval and does not account for seasonality, changing workload, autocorrelation, missing samples or intervention. No outage is guaranteed.

The result is `INSUFFICIENT_DATA` when minimum input requirements are absent or no positive trend exists; `LOW_CONFIDENCE` for high residual variation or an extrapolation outside the horizon; `OBSERVED_ABNORMAL` for an already breached threshold; otherwise `FORECASTED_RISK`. Thresholds and capacity units must come from an authoritative inventory; there is no inventory connector in this checkout. Independent backtesting is required before operational use.
