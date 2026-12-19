Review the supplied entry-point bookkeeping refactor in our plugin host. Classify each report, fix confirmed defects, and cite a reproduction or source behavior for every dismissal.

1. A manager that registers an entry point under a canonical name can't reliably enumerate its distribution info.
2. Unloading an ordinarily named plugin with no hooks leaves a stale distribution entry.
3. A preblocked entry-point name still has its load callback invoked during discovery.
4. A registration override that returns None still increments the discovery count. Consider the specified fake distributions and registration overrides as supported callers for this review.
