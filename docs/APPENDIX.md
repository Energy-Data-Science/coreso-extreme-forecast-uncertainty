# Mapping to the supplied24November presentation appendix

- Slide148: overall probabilistic forecast discussion and a separately selected France multi-day illustration. That single France illustration is not the Belgian backtest and is not used to compute its scores.
- Slide149: Belgian interval performance and84.5% weather-support summary. Reproduced by `scripts/reproduce.py` from9508matched quarters and116ramp periods.
- Slide150: before/after weather-risk interval expansion. All three interval families are included: Elia point + our CP; own model without TSO; own model with available archived TSO covariates.
- Slide151: presentation interpretation. Prefer exact coverage, width and interval scores over binary 'Yes/No' labels;84.5% means weather consistency, not demonstrated causal attribution.

The new four-task scatter is a companion method demonstration, not a replacement period for the Belgian offshore appendix. Its models and calibration settings differ from the older reference image and from the appendix30-day baseline. The repository documents both rather than silently merging them.
