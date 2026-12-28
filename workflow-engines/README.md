# Do workflow engines keep their promises about undo?

- `temporal-python-saga/`: a test for the Python sample on Temporal's saga page, and a possible fix. Copy both next to the sample's own files. Report: temporalio/documentation#6041.
- Conductor: a failure workflow that is never started after a crash or a database error. Steps are in conductor-oss/conductor#2112. Its saga recipe skips a step that took effect but did not end as completed: conductor-oss/conductor#2114.
- DBOS: a step whose exception can't be pickled is not saved, so recovery runs it again: dbos-inc/dbos-transact-py#1059.

The predictions were fixed before the tests: see entry 1 in `../predictions`.
