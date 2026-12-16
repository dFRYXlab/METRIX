# METRIX — Working plan (retained starter structure)

> Retained from the public starter as background. The executed METRIX plan, frozen method and results are in [`README.md`](../README.md) and [`METRIX-v1-results.md`](METRIX-v1-results.md).

**Day 1.** Run the notebook and inspect all four views of a region. Establish specimen-held-out controls. Choose one scientific hypothesis: segmentation robustness, reliable acceptance, detector complementarity or acquisition policy.

**Day 2.** Implement the method using only training specimens. Add diagnostics for failures. Compare with random upgrades under the same budget and test whether apparent improvement merely comes from lower accepted coverage.

**Day 3.** Evaluate your final method across all three folds, and prepare a concise error–cost–coverage plot with examples of useful upgrades and confidently wrong stops. Explain what the evidence does and does not establish.

**Suggested division of work.** One person handles data/registration checks, one prediction, one reliability/policy, and one evaluation/visualization; combine roles for smaller teams. A GPU is optional. Strong results can come from careful measurement and honest evaluation of simple methods.
