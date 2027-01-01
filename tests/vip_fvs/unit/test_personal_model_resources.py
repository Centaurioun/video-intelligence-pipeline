import os

from vip_fvs.personal_model_resources import ProcessRSSMonitor, sample_process_rss_bytes


def test_process_rss_is_current_resident_bytes_not_peak_or_mps_telemetry():
    value=sample_process_rss_bytes(os.getpid())
    assert type(value) is int and value > 0


def test_monitor_reports_sample_and_threshold_as_distinct_rss_values():
    samples=iter([20_000_000, 40_000_000])
    monitor=ProcessRSSMonitor(32_000_000, interval=0.0,
                              sampler=lambda _pid: next(samples))
    assert monitor.check(123) is None
    outcome=monitor.check(123)
    assert outcome.code=="RSS_THRESHOLD_EXCEEDED"
    assert outcome.sample.rss_bytes==40_000_000
    assert outcome.sample.process_id==123
    assert not hasattr(outcome.sample,"mps_bytes")


def test_darwin_sandbox_can_monitor_child_without_ps(monkeypatch):
    import subprocess
    import sys
    import pytest
    from vip_fvs.personal_model_resources import ResourceMonitorError

    if sys.platform != "darwin":
        pytest.skip("macOS native RSS API")
    with subprocess.Popen([sys.executable, "-c", "input()"], stdin=subprocess.PIPE) as child:
        def denied(*args, **kwargs):
            raise PermissionError()
        monkeypatch.setattr(subprocess, "run", denied)
        try:
            assert sample_process_rss_bytes(child.pid) > 0
        finally:
            child.stdin.write(b"\n")
            child.stdin.close()
    with pytest.raises(ResourceMonitorError):
        sample_process_rss_bytes(child.pid)


def test_failed_native_sample_records_status_without_weakening_guard(caplog):
    import pytest
    import sys
    from vip_fvs.personal_model_resources import ResourceMonitorError

    if sys.platform != "darwin":
        pytest.skip("macOS native RSS API")
    with pytest.raises(ResourceMonitorError):
        sample_process_rss_bytes(2147483647)
    assert "RSS_NATIVE_FAILURE" in caplog.text
    assert "returned=" in caplog.text and "errno=" in caplog.text


def test_invalid_initial_sample_never_produces_permission_evidence():
    import pytest
    from vip_fvs.personal_model_resources import ResourceMonitorError

    for invalid in (0, -1, None, True, 1.2):
        monitor = ProcessRSSMonitor(1024, sampler=lambda pid: invalid)
        with pytest.raises(ResourceMonitorError):
            monitor.check(os.getpid())
        assert monitor.latest is None


def test_zero_native_read_invalidates_previous_sample_and_interval(monkeypatch):
    import ctypes
    import sys
    import pytest
    from types import SimpleNamespace
    from vip_fvs.personal_model_resources import ResourceMonitorError

    values = iter([16, 0, 64])

    def read(pid, flavor, arg, info, size):
        assert (pid, flavor, arg, size) == (123, 4, 0, 96)
        info[1] = next(values)
        return size

    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(ctypes, "CDLL", lambda *a, **kw: SimpleNamespace(proc_pidinfo=read))
    monitor = ProcessRSSMonitor(32, interval=60)
    assert monitor.check(123) is None
    with pytest.raises(ResourceMonitorError, match="RSS_SAMPLE_UNAVAILABLE"):
        monitor.check(123, force=True)
    assert monitor.latest is None
    assert monitor.check(123).sample.rss_bytes == 64


def test_interval_never_reuses_another_process_sample():
    monitor = ProcessRSSMonitor(32, interval=60, sampler=lambda pid: pid)
    assert monitor.check(16) is None
    assert monitor.check(64).sample.process_id == 64
