from dagster import Definitions, job, op


@op
def empty_op():
    pass


@job
def empty_job():
    empty_op()


defs = Definitions(jobs=[empty_job])
