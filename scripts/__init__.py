"""Smartphone Buying Advisor - automation, ingestion, and runtime scripts.

This package implements the functional runtime that the SKILL.md orchestration
references: configuration loading, schema validation, hooks, tools, the MCDA
scoring engine, TCO engine, and the end-to-end orchestrator. It is intentionally
dependency-light (only PyYAML + jsonschema) so it runs in any standard Python.
"""
__version__ = "1.0.0"
