"""Check desktop writer availability and job transitions."""
from .personal_folder_access import error


def writer_busy(state):
    """A cancelled preparation may still hold the desktop writer lock."""
    import fcntl
    try:
        with (state / "preparation.lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except FileNotFoundError:
        return False
    except BlockingIOError:
        return True
    return False


def check_job(latest, operation, args):
    if operation == "library_index":
        if latest and latest.state in ("PREPARING", "QUEUED", "RUNNING", "CANCELLING"):
            return dict(status="OK", state=latest.state, job_id=latest.job_id, existing=True)
        return None
    if not latest or latest.job_id != args["job_id"]:
        return error("STALE_JOB")
    if operation == "library_retry" and latest.state not in ("CANCELLED", "FAILED"):
        return error("LIBRARY_RETRY_DENIED")
    return None
