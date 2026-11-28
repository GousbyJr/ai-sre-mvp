# SLO calculations

For each caller-supplied window, SLI is good events / total events. Error budget fraction is `1 - objective`; consumption ratio and burn rate are `(bad / total) / (1 - objective)` for that window. Zero events returns insufficient data. The multi-window alert requires both caller-provided `short` and `long` windows to meet the configured burn threshold, default 2.

Counts must be aggregated from the same defined SLI and distinct appropriate windows by the caller. This prototype does not derive windows, check event completeness, calculate a calendar-period remaining budget, identify trends, or estimate SLO impact from forecasts. A burn rate of 2 does not mean twice the entire monthly budget has already been spent. Latency SLIs can be supplied as good and total request counts; percentiles cannot be combined using this formula.
