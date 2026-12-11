"""Offline contracts on the actual CPU alert sketch; no Azure or DB calls."""

from pathlib import Path
import re

import pytest


ROOT = Path(__file__).resolve().parents[4]
RULE = ROOT / "skills/monitoring/monitoring-metrics-alerts.md"
METRICS_URL = (
    "https://learn.microsoft.com/en-us/azure/azure-monitor/reference/"
    "supported-metrics/microsoft-documentdb-mongoclusters-metrics#category-saturation"
)


def bicep_sketch(text):
    blocks = re.findall(r"^```bicep\n(.*?)^```\s*$", text, re.MULTILINE | re.DOTALL)
    assert len(blocks) == 1, "expected one Bicep sketch"
    return blocks[0]


def metric_contract(text):
    names = re.findall(r"^\s*metricName:\s*'([^']+)'\s*$", bicep_sketch(text), re.MULTILINE)
    assert names == ["CpuPercent"], "CPU REST metric must be CpuPercent"


def reference_contract(text):
    assert f"]({METRICS_URL})" in text, "link the exact supported-metrics reference"


def sketch_contract(text):
    code = bicep_sketch(text)
    assert "// sketch — confirm metric names in Azure Monitor for Azure DocumentDB" in code, "keep the sketch warning"
    assert "resource cpuAlert 'Microsoft.Insights/metricAlerts@...' = {" in code, "keep the placeholder API version"
    expected = {
        "name": "'ddb-cpu-high'",
        "scopes": "[ ddb.id ]",
        "operator": "'GreaterThan'",
        "threshold": "75",
        "timeAggregation": "'Average'",
        "windowSize": "'PT10M'",
        "evaluationFrequency": "'PT1M'",
        "severity": "2",
    }
    for key, value in expected.items():
        actual = re.findall(rf"^\s*{key}:\s*(.*?)\s*$", code, re.MULTILINE)
        assert actual == [value], f"keep illustrative {key} unchanged"
    assert "| CPU % (per node) | > 75% sustained 10 min |" in text


@pytest.fixture(scope="module")
def rule_text():
    return RULE.read_text(encoding="utf-8")


def test_cpu_alert_metric_name(rule_text):
    metric_contract(rule_text)


def test_cpu_alert_reference(rule_text):
    reference_contract(rule_text)


def test_cpu_alert_remains_an_unchanged_sketch(rule_text):
    sketch_contract(rule_text)


@pytest.mark.parametrize("bad_name", ["cpu_percent", "cpuPercent", "CPUPercent"])
def test_reject_wrong_metric_names(rule_text, bad_name):
    mutated = rule_text.replace("metricName: 'CpuPercent'", f"metricName: '{bad_name}'")
    assert mutated != rule_text
    with pytest.raises(AssertionError, match="CPU REST metric"):
        metric_contract(mutated)


def test_reject_generic_reference(rule_text):
    mutated = rule_text.replace(METRICS_URL, "https://learn.microsoft.com/azure/documentdb/")
    assert mutated != rule_text
    with pytest.raises(AssertionError, match="exact supported-metrics"):
        reference_contract(mutated)


@pytest.mark.parametrize("old,new,error", [
    ("// sketch — confirm metric names in Azure Monitor for Azure DocumentDB", "// ready to deploy", "sketch warning"),
    ("metricAlerts@...", "metricAlerts@2018-03-01", "placeholder API version"),
    ("threshold: 75", "threshold: 90", "threshold"),
    ("windowSize: 'PT10M'", "windowSize: 'PT5M'", "windowSize"),
])
def test_reject_changes_to_sketch_boundaries(rule_text, old, new, error):
    mutated = rule_text.replace(old, new)
    assert mutated != rule_text
    with pytest.raises(AssertionError, match=error):
        sketch_contract(mutated)
