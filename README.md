**OpenSynth** is an enterprise-grade, on-premise synthetic data generation platform. It leverages open-source LLMs (Llama-3, Mistral) to generate high-fidelity, structured datasets for AI training, while ensuring strict **legal compliance**, **GDPR/PII safety**, and **commercial usage rights**.

---

## High-Level Architecture

The platform is built on a **4-Layer Event-Driven Architecture**, designed for horizontal scalability on Kubernetes.

```mermaid
graph TD
    User[User / CLI] -->|HTTPS| API_GW[Layer 1: Control Plane (FastAPI)]

    subgraph "Layer 1: Governance"
        API_GW --> Auth[Auth & RBAC]
        API_GW --> OPA[OPA Policy Engine]
        API_GW --> Audit[Postgres Audit Log]
    end

    API_GW -->|Submit Job| Temporal[Layer 2: Orchestration (Temporal.io)]

    subgraph "Layer 2: Logic & Workflow"
        Temporal --> Worker_Gen[Generation Worker]
        Temporal --> Worker_Safe[Safety Worker]
        Worker_Gen -->|RAG| VectorDB[(Qdrant)]
    end

    subgraph "Layer 3: Inference Engine"
        Worker_Gen -->|Async HTTP| vLLM[vLLM Cluster]
        vLLM -->|GPU| GPU[NVIDIA GPUs]
    end

    subgraph "Layer 4: Safety & Storage"
        Worker_Safe -->|Scrub PII| Presidio[Microsoft Presidio]
        Worker_Safe -->|Quality Check| Judge[LLM-as-a-Judge]
        Worker_Safe -->|Parquet| S3[(MinIO / S3)]
    end
```

---

## Key Features

### 1. Legal-Safe Architecture

- **Policy-as-Code (OPA):** Automatically rejects jobs where the user's commercial intent conflicts with the model's license (e.g., blocking Commercial use on Llama-Community models).
- **Audit Trails:** Immutable logs of every job submission, policy decision, and generation parameter for compliance verification.
- **RBAC:** Tiered access (Free vs. Enterprise) controlling model selection and rate limits.

### 2. High-Performance Inference

- **vLLM Powered:** Utilizes PagedAttention and Continuous Batching for 10x throughput compared to standard Transformers.
- **Quantization:** Supports AWQ/GPTQ 4-bit quantization to run 70B models on consumer hardware.
- **Async Pipeline:** Fully non-blocking architecture using `asyncio`, `temporalio`, and `process pools`.

### 3. Safety & Privacy

- **PII Scrubbing:** Hybrid Regex + NLP (Microsoft Presidio) pipeline to detect and redact/replace SSNs, Names, Emails, and internal IDs.
- **Guardrails:** Llama Guard integration to block malicious prompt injections.
- **Utility Preservation:** Replaces PII with realistic fake entities (Faker) to maintain ML training utility.

### 4. Quality Assurance

- **LLM-as-a-Judge:** "Critic" models evaluate samples for realism and consistency.
- **Statistical Sampling:** Evaluates 10% of large batches to ensure quality without breaking the bank.
- **Self-Healing:** Workflows automatically retry and repair invalid JSON rows.

---

## Project Structure

The project is modularized into four distinct microservices:

| Module            | Directory       | Description                                                    |
| :---------------- | :-------------- | :------------------------------------------------------------- |
| **Control Plane** | `/synth_api`    | FastAPI server, RBAC, OPA Policies, Rate Limiting.             |
| **Logic Core**    | `/synth_logic`  | Temporal Workflows, RAG, Prompt Engineering ("Evol-Instruct"). |
| **Safety Engine** | `/synth_safety` | PII Scrubbing, Llama Guard, Quality Evaluation.                |
| **Inference**     | `/synth_core`   | Low-level vLLM client, S3 wrappers, Vector DB connectors.      |

---

## 🛠️ Installation & Setup

### Prerequisites

- **Docker & Docker Compose**
- **NVIDIA Drivers & CUDA 12.1+**
- **Python 3.11+**

### 1. Clone & Environment

```bash
git clone https://github.com/your-org/opensynth.git
cd opensynth
cp .env.example .env
```

### 2. Start Infrastructure (Databases, Temporal, MinIO)

```bash
docker-compose up -d postgres minio temporal redis qdrant
```

### 3. Start the Inference Engine (vLLM)

_Note: Requires GPU access._

```bash
# Deploys Llama-3-8B-Instruct (AWQ Quantized)
docker-compose up -d vllm-engine
```

### 4. Start the Application Components

You need to run the API and the Workers in separate terminals (or containers).

**Terminal 1: Workflow Worker**

```bash
export PYTHONPATH=$PYTHONPATH:$(pwd)
python synth_logic/workers/main_worker.py
```

**Terminal 2: API Server**

```bash
export PYTHONPATH=$PYTHONPATH:$(pwd)
python synth_api/src/main.py
```

---

## Usage Example

### 1. Submit a Job (Commercial Intent)

```bash
curl -X POST http://localhost:8080/api/v1/jobs/submit \
  -H "Authorization: Bearer <ENTERPRISE_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "Suspicious Financial Transactions",
    "schema_name": "banking_transaction_v1",
    "count": 1000,
    "model_selection": "mistral-large",
    "intent": "commercial",
    "callback_url": "https://my-webhook.com/listener"
  }'
```

### 2. Check Status

```bash
curl http://localhost:8080/api/v1/jobs/{job_id}/status
# Returns: {"status": "PROCESSING", "progress": 0.45}
```

### 3. Download Dataset (Zero-Copy)

```bash
curl http://localhost:8080/api/v1/jobs/{job_id}/download
# Returns: {"download_url": "https://s3.aws.com/presigned-url..."}
```

---

## Configuration

All settings are managed via `pydantic-settings` in the `.env` file.

| Variable                        | Default                    | Description                                |
| :------------------------------ | :------------------------- | :----------------------------------------- |
| `SYNTH_API_ENV`                 | `production`               | Environment mode.                          |
| `SYNTH_SAFETY_PII_WORKER_COUNT` | `4`                        | Number of CPU processes for PII scrubbing. |
| `SYNTH_LOGIC_ENABLE_RAG`        | `True`                     | Enable Vector DB context retrieval.        |
| `SYNTH_CORE_VLLM_ENDPOINT`      | `http://localhost:8000/v1` | URL of the GPU Inference Server.           |

---

## Observability

- **Audit Logs:** Stored in Postgres `compliance_audit_logs`.
- **Metrics:** Prometheus endpoint exposed at `/metrics`.
- **Tracing:** `X-Request-ID` propagated through API -> Temporal -> Worker -> Logs.

---

## Contributing

We welcome contributions! Please follow the steps below:

1.  Fork the repository.
2.  Create a feature branch (`git checkout -b feature/AmazingFeature`).
3.  Commit your changes (`git commit -m 'Add some AmazingFeature'`).
4.  Push to the branch.
5.  Open a Pull Request.

---

## License

Distributed under the **Apache 2.0 License**. See `LICENSE` for more information.
