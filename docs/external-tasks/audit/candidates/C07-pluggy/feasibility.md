# C07 feasibility

**Canonical setup.** Linux CPython 3.12 with pytest, local metadata fakes and installed distribution metadata for the checkout. No discovery of external plugins in the verifier.

**Baseline slice.** `pytest -q testing/test_pluginmanager.py testing/test_tracer.py`. 113 passed

**Audit observation.** The clean probe established four independent facts: registering under a canonicalized name publishes one dist-info item, a zero-hook plugin removes its dist-info on unregister, a declined registration can call load but adds neither count nor dist-info, and a pre-blocked name calls no load. Use the rename and ordinary-name/no-hook cases independently to avoid one fault obscuring the other. In the staged counterfactual the alias key cannot be looked up in the registered map, and normal-name zero-hook unload would leave a stale entry. These are staged-change predictions, corroborated by code and clean probes. The original registration fix covered the returned name so replay can fix one of the two findings.

[Probe log](../../evidence/c07.log). See [probe commands](../../evidence/README.md).
