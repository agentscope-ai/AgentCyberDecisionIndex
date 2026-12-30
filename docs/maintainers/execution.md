# Standardized measurement

The [review procedure](review.md) establishes the approved model configuration. The [single-H20 protocol](h20.md) defines the hardware, workload and timing boundaries. Public evaluation alone does not require the held-out bundle or an H20.

## Measurement inputs

Maintainers deploy the verified checkpoint as a stateless loopback Decision HTTP service. The `cyber_decision_index.h20_run` module requires the approved Public run, matching operator configuration, signed approval, verification key, both verified splits and the frozen timing plan. See `python -m cyber_decision_index.h20_run --help` for the command options.

Record the checkpoint, serving software, device identity, precision and image policy. Use BF16 without quantization, native images and the 600-second local HTTP timeout. Keep the deployment isolated from other workloads.

## Execution and reporting

Run the synthetic warm-up, pilot, Full pass and two repeat passes in the prescribed order. Each pass binds the execution identity and request order. Resume only with the same configuration. Preserve the first attempt and all retries.

The `--report-only` option replays existing evidence without inference. Compare valid decisions, late responses, processing time, retries and resource use. Investigate incomplete logs or deviations from the hardware profile before listing a result.

The timed Full pass supplies an independent quality measurement. Reconcile it with the separately verified Public and Private runs. Publish only approved aggregates.
