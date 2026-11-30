<div align="center">

# PAYRAKHSHAK · पर्यक्षक

**Bilingual Cyber Fraud Intelligence, Cross-Campaign Graph Analysis & 1930 Victim Recovery Desk**

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Local Runtime](https://img.shields.io/badge/Local_Runtime-Zero_External_Deps-0e6b56?style=for-the-badge)](#quick-start)
[![AWS Free Tier](https://img.shields.io/badge/AWS-SAM_%2B_Lambda_%2B_Amplify-FF9900?style=for-the-badge&logo=amazonaws&logoColor=white)](#aws-free-tier-deployment)
[![Bilingual](https://img.shields.io/badge/Languages-English_%2B_हिन्दी-8a5a00?style=for-the-badge)](#key-capabilities)
[![Tests](https://img.shields.io/badge/Tests-9%2F9_Passing-1e4d7b?style=for-the-badge)](#running-tests)

*Grouping Hindi, English, and Hinglish payment-fraud reports into active scam waves, exposing shared mule identifiers across campaigns, and guiding verified victims through rapid 1930 financial recovery.*

[Quick Start](#quick-start) · [Architecture](#architecture--pipeline-flow) · [API Reference](#api-reference) · [AWS Deployment](#aws-free-tier-deployment)

</div>

---

## Key Capabilities

| Capability | What It Does | Implementation |
| --- | --- | --- |
| **Bilingual Identifier Extraction** | Parses UPI handles (`@ybl`, `@okaxis`, `@ibl`, etc.), `+91` mobile numbers, URLs/hosts, scam app names, and `₹` / `Rs` / `रुपये` loss amounts across English and Devanagari narratives without heavy NLP models. | [`src/extract.py`](src/extract.py) |
| **Masked Stem Clustering** | Maps a Hindi lexicon into a shared Hindi–English stem space and clusters via average-linkage cosine similarity (`threshold=0.55`, `min_cluster_size=4`). Identifiers are masked first so shared mule accounts cannot falsely merge distinct scam stories. | [`src/cluster.py`](src/cluster.py) |
| **Campaign Lifecycle Tracking** | Classifies each campaign wave on the **30 Nov 2026** demo clock into `EMERGING`, `ACTIVE`, `RESURGENT`, `DORMANT`, or `DECLINED` based on complaint date spans and inter-arrival gaps. | [`src/lifecycle.py`](src/lifecycle.py) |
| **Co-Mention Fraud Graph & Bridges** | Links complaints that reuse the same phone, UPI ID, host, or app into connected networks and prioritizes **cross-campaign bridge identifiers** over ordinary single-wave hubs. | [`src/graph.py`](src/graph.py) |
| **Confidence-Aware Risk & Registry** | Combines Threat Intelligence Registry lookups, repetition, cross-campaign bridging, and verified cases. Confidence rises only when independent signals agree (`0.22` → `0.94`). | [`src/risk.py`](src/risk.py) |
| **Verification & 1930 Victim Desk** | Runs 5 automated report checks (`narrative`, `identifier`, `duplicate`, `amount`, `language`), captures analyst decisions, and unlocks a guided **1930 / cybercrime.gov.in** recovery checklist. | [`src/risk.py`](src/risk.py), [`src/server.py`](src/server.py) |
| **Role-Based Portals & Auth** | Separates **Nodal Cyber Analyst** (`admin`) views (full corpus, network graph, explainability) from **Citizen Portal** (`user`) complaint tracking and pre-payment checks using PBKDF2 + HMAC-SHA256 bearer tokens. | [`src/auth.py`](src/auth.py), [`frontend/`](frontend/) |

---

## Architecture & Pipeline Flow

```mermaid
flowchart LR
    A["Citizen / Intake Reports<br/>(English, हिन्दी, Hinglish)"] --> B["Identifier Extraction<br/>(UPI, Phone, URL, App, ₹)"]
    B --> C["Identifier Masking &<br/>Hindi–English Stem Space"]
    C --> D["Average-Linkage Clustering<br/>& Campaign Lifecycle"]
    B --> E["Co-Mention Fraud Graph<br/>& Cross-Campaign Bridges"]
    D --> F["Confidence-Aware Risk<br/>& Registry Lookup"]
    E --> F
    F --> G["Analyst Verification Queue<br/>(5 Automated Checks)"]
    G --> H["Victim Assistance Desk<br/>(1930 & Bank Dispute)"]
```

### What Comes From Where

- **Replacing heavy embeddings for Lambda:** SilentStorm covers ingestion, identifier extraction, bilingual similarity, and campaign labeling with a ~400 MB multilingual embedding model (`paraphrase-multilingual-mpnet-base-v2`) and HDBSCAN. PAYRAKHSHAK preserves that pipeline and replaces the model with a shared Hindi–English stem space so the same code fits comfortably inside a **256 MB AWS Lambda**.
- **Masking before clustering:** Identifiers are masked before clustering so a reused mule UPI handle cannot glue two unrelated narratives (such as KYC impersonation and delivery fee fraud) into one campaign. Those links are surfaced in the co-mention fraud graph instead.
- **Why Mule-Hunt GNNs are intentionally excluded:** Mule-Hunt's GraphSAGE, GCN, and GATv2 models score accounts on synthetic **payment-transfer** graphs. This corpus contains citizen complaints rather than bank transfers, balances, or account nodes; degree plus campaign span is the signal the complaints actually support. A GNN belongs on a transfer graph later, not on this co-mention graph.
- **PAYRAKH triage layer:** Lookups run against the active complaint corpus and a demo public Threat Intelligence Registry; it does not query live bank or NPCI systems.

---

## Quick Start

The local runtime uses only the **Python standard library**—no third-party packages are needed to start the server or run tests locally. The demo clock is **30 Nov 2026** and ships with **36 synthetic baseline complaints**.

```powershell
cd "D:\vision iit\payrakhshak"

# 1. Run the test suite
python tests\test_pipeline.py

# 2. Start the local server (http://127.0.0.1:8765)
python src\server.py
```

Open **http://127.0.0.1:8765** in your browser.

### Demo Accounts

| Role | Username | Password | Workspace Access |
| --- | --- | --- | --- |
| **Nodal Cyber Analyst (`admin`)** | `admin` | `admin@2026` | Full intelligence overview, complaint corpus, campaign waves, fraud graph explorer, risk explanations, verification queue, victim desk, and state reset |
| **Citizen Portal User (`user`)** | `citizen` | `user@2026` | Citizen safety hub, file & track own complaints, public scam advisories, pre-payment UPI/phone/URL checker, and 1930 victim helpdesk |

> New citizen accounts can also be created from the sign-in screen (`Citizen Sign Up`) via `POST /api/auth/register`.

### Configuration

- **`frontend/config.js`** controls `window.PAYRAKH_API`. Leave it empty (`""`) when the page and API share a host; [`scripts/deploy.ps1`](scripts/deploy.ps1) writes the provisioned API Gateway origin here during deployment.
- **`PORT`** sets the local HTTP port (default: `8765`).
- **`PAYRAKH_STATE`** sets the local JSON state file path (default: `data/state.json`).
- **`PAYRAKH_AUTH_SECRET`** overrides the HMAC-SHA256 signing key used for bearer tokens.

---

## Running Tests

```powershell
python tests\test_pipeline.py
```

Verifies all **9 test suites**:
- Bilingual English & Devanagari entity extraction (`test_extraction_reads_hindi_and_english`)
- Stem isolation & theme purity (`test_each_story_uses_only_its_own_stems`)
- Language distribution & campaign lifecycle stages (`test_campaigns_follow_language_and_lifecycle`)
- Shared identifier networks & cross-campaign bridges (`test_shared_identifiers_form_two_networks`)
- Confidence calibration & duplicate detection (`test_confidence_is_lower_when_evidence_is_thin`, `test_seed_complaints_are_not_duplicates`)
- End-to-end API ingestion, lookup & victim recovery flow (`test_api_ingestion_lookup_and_victim_flow`)
- DynamoDB empty-string sanitization (`test_dynamodb_items_drop_empty_strings`)
- RBAC & citizen record isolation (`test_auth_and_role_isolation`)

---

## API Reference

All routes are handled by [`src/server.py`](src/server.py) locally and via `server.lambda_handler` behind API Gateway on AWS:

| Method & Route | Access | Purpose |
| --- | --- | --- |
| `GET /api/health` | Public | Service health check and demo clock (`as_of`) |
| `POST /api/auth/login` | Public | Authenticate user and issue HMAC bearer token |
| `POST /api/auth/register` | Public | Register a new citizen (`user`) account |
| `POST /api/auth/logout` | Public | Client logout acknowledgment |
| `GET /api/auth/me` | Authenticated | Return current signed-in user profile |
| `GET /api/overview` | Role-scoped | Dashboard summary metrics and highlights |
| `GET /api/campaigns` & `/api/campaigns/{id}` | Public | List detected fraud campaigns or inspect one campaign |
| `POST /api/lookup` | Public | Check a UPI ID, phone number, URL, or app against corpus & registry |
| `GET /api/complaints` & `/api/complaints/{id}` | Authenticated | List or view complaints (citizens see only their own submissions) |
| `POST /api/complaints` | Authenticated | Submit a complaint and recompute clusters, graph & risk scores |
| `GET /api/graph` & `GET /api/networks` | Admin only | Retrieve fraud graph nodes/edges, components, and bridge hubs |
| `GET /api/explain/{complaint_id}` | Admin only | Retrieve risk score breakdown and confidence factors |
| `GET` / `POST /api/reports` | Authenticated | List verification reports or open a report for a complaint |
| `POST /api/reports/{id}/decision` | Admin only | Record analyst verification decision (`pending`, `verified`, `rejected`, `needs_info`) |
| `POST /api/reports/{id}/victim` | Authenticated | Update 1930 / cybercrime.gov.in victim recovery checklist progress |
| `POST /api/reset` | Admin only | Reset corpus and reports back to the 36-complaint seed |

---

## AWS Free Tier Deployment

Built for **Campus to Cloud** on the AWS Free Tier (`ap-south-1` default) with an expected demo cost of **$0** (no NAT gateways or load balancers).

| Service | Why It Is Here | Free-Tier Shape |
| --- | --- | --- |
| **Amplify Hosting** | Static HTML, CSS, and JavaScript dashboard served over HTTPS | Manual zip deploy of `frontend/` to the `main` branch |
| **API Gateway HTTP API** | Public door for `/api/{proxy+}`, with CORS for the Amplify origin | Default stage, no usage plan |
| **Lambda `payrakhshak-api`** | Complaint ingestion, campaign clustering, fraud graph, and victim workflow | Python 3.12 (`x86_64`), 256 MB RAM, 30s timeout, not in a VPC |
| **Amazon DynamoDB** | One item per complaint and one per report (key-value access, no joins) | `PROVISIONED` 5 RCU / 5 WCU per table (within 25/25 always-free) |
| **Amazon S3** | Private SSE-S3 (`AES256`) bucket for evidence notes & pipeline snapshots | Public access blocked, `BucketOwnerEnforced` |
| **CloudWatch Logs** | Lambda execution logs | 7-day retention so demo traffic does not accumulate storage |

### Deploy with AWS SAM & Amplify

> Set a billing budget alert in the AWS Billing console before your first deploy.

```powershell
aws configure
powershell -ExecutionPolicy Bypass -File scripts\deploy.ps1
```

[`scripts/deploy.ps1`](scripts/deploy.ps1) deploys [`infra/template.yaml`](infra/template.yaml) in `ap-south-1`, writes the API endpoint into [`frontend/config.js`](frontend/config.js), packages `frontend/`, and uploads the dashboard to Amplify.

If deploy fails with **AccessDenied** on `cloudformation:CreateChangeSet` and mentions a **service control policy**, the account is in an AWS Organization that blocks CloudFormation. Use the same services without a stack:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\deploy-cli.ps1
```

With `COMPLAINTS_TABLE` unset, [`src/store.py`](src/store.py) uses `data/state.json` for local testing; the deployed Lambda uses DynamoDB and S3.

---

## Project Structure

```text
payrakhshak/
├── frontend/
│   ├── index.html          # Dual-role portal shell (auth gate, analyst & citizen views)
│   ├── styles.css          # Responsive design system & visual theme
│   ├── app.js              # Interactive dashboard, SVG fraud graph, lookup & victim desk
│   └── config.js           # Runtime API origin override (window.PAYRAKH_API)
├── src/
│   ├── extract.py          # Bilingual regex extraction (UPI, phone, URL, app, INR)
│   ├── cluster.py          # Hindi–English lexicon mapping & average-linkage clustering
│   ├── lifecycle.py        # Campaign wave stage classification over complaint dates
│   ├── graph.py            # Union-Find co-mention networks & cross-campaign bridge ranking
│   ├── risk.py             # Registry lookup, confidence calibration, checks & victim steps
│   ├── pipeline.py         # End-to-end orchestration & initial triage reports
│   ├── seed.py             # 36 synthetic English, Hindi & Hinglish baseline complaints
│   ├── store.py            # Local JSON and AWS DynamoDB / S3 persistence layer
│   ├── auth.py             # PBKDF2 password hashing, HMAC-SHA256 tokens & RBAC
│   └── server.py           # Local ThreadingHTTPServer & AWS Lambda handler
├── infra/
│   └── template.yaml       # AWS SAM template (Lambda, HTTP API, DynamoDB, S3, Amplify)
├── scripts/
│   ├── deploy.ps1          # AWS SAM + Amplify deployment script
│   └── deploy-cli.ps1      # Same AWS services without CloudFormation (org SCP workaround)
├── tests/
│   └── test_pipeline.py    # 9 end-to-end pipeline, graph, storage, auth & API tests
├── amplify.yml             # Amplify static build spec
├── requirements.txt        # boto3 & pytest (for AWS deployment & pytest runner)
└── .gitignore
```
