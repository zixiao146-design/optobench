"""No participant decision code is used to determine evidence or score a prediction."""
from benchmarks.microring_v02.grade import grade
from .devices import capabilities


def score(session,oracle=None):
    result=grade(session,oracle if oracle is not None else capabilities(session.case))
    if session.answer.get("fit_failed"):
        result.update(field_rmse=2.,prediction_pass=False,joint_success=False)
    return result
