import asyncio
import uuid
from temporalio.client import Client

async def trigger_job():
    client = await Client.connect("localhost:7233")
    run_id = str(uuid.uuid4())
    
    print(f"🚀 Submitting Enterprise Job: {run_id}")

    result = await client.execute_workflow(
        "SyntheticDataPipeline",
        # Args: Topic, Schema Name, Total Records
        args=["Suspicious Transactions", "banking_customer_v1", 50],
        id=run_id,
        task_queue="synthetic-data-queue",
    )

    print(f"✅ Workflow Result:")
    print(f"   Quality Score: {result['quality_score']}")
    print(f"   Valid Records: {result['total_valid_records']}")
    print(f"   Discarded: {result['discarded_records']}")

if __name__ == "__main__":
    asyncio.run(trigger_job())