import argparse
import json
import time

import boto3
from sqlalchemy import select

from governed_evidence.config import get_settings
from governed_evidence.database import SessionLocal, create_schema
from governed_evidence.models import Job
from governed_evidence.services import process_job


def process_available() -> int:
    settings = get_settings()
    processed = 0
    with SessionLocal() as db:
        if settings.sqs_queue_url:
            sqs = boto3.client("sqs", region_name=settings.aws_region, endpoint_url=settings.aws_endpoint_url)
            response = sqs.receive_message(QueueUrl=settings.sqs_queue_url, MaxNumberOfMessages=10, WaitTimeSeconds=1)
            for message in response.get("Messages", []):
                payload = json.loads(message["Body"])
                job = db.scalar(
                    select(Job)
                    .where(Job.id == payload["job_id"], Job.tenant_id == payload["tenant_id"])
                    .with_for_update(skip_locked=True)
                )
                if job:
                    process_job(db, job)
                    processed += 1
                if job and job.status == "completed":
                    sqs.delete_message(QueueUrl=settings.sqs_queue_url, ReceiptHandle=message["ReceiptHandle"])
        else:
            jobs = db.scalars(select(Job).where(Job.status.in_(["queued", "failed"]), Job.attempts < 3).limit(10))
            for job in jobs:
                process_job(db, job)
                processed += 1
    return processed


def main() -> None:
    parser = argparse.ArgumentParser(description="Governed Evidence asynchronous worker")
    parser.add_argument("--once", action="store_true", help="Process one batch and exit")
    args = parser.parse_args()
    create_schema()
    while True:
        processed = process_available()
        if args.once:
            return
        if not processed:
            time.sleep(1)


if __name__ == "__main__":
    main()
