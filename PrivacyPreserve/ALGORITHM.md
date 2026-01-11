# ALGORITHM.md

## Overview ✅
A concise summary of the algorithms and privacy techniques used in this project, where they are implemented, the assumptions made, and known limitations for reviewers.

---

## Implemented algorithms & where to find them 🔎
- **Field-level symmetric encryption (Fernet / AES)**
  - File: `app.py`
  - Description: `cryptography.Fernet` is used to encrypt sensitive fields per run for demo purposes (key generated in-memory).

- **Differential Privacy (Laplace noise + clipping)**
  - File: `graph_privacy.py` (class `DifferentialPrivacy`)
  - Description: Adds Laplace noise to features and performs simple gradient clipping. No privacy accountant or composition analysis is included.

- **Homomorphic encryption (simulation)**
  - File: `graph_privacy.py` (class `HomomorphicEncryption`)
  - Description: Encrypts scalars using Fernet for demonstration only — this is a *simulation* and not a true homomorphic scheme.

- **Graph anonymization & secure feature transform**
  - File: `graph_privacy.py` (class `GraphPrivacyLayer`)
  - Description: Random node mapping for anonymization and noisy/encrypted feature transformation.

- **Toy secure graph neural network (GNN-like forward)**
  - File: `graph_privacy.py` (class `SecureGraphNN`)
  - Description: Simple linear transforms + ReLU on noisy features to simulate embeddings (not a production GNN implementation).

- **Secret sharing (additive) & MPC-style reconstruction**
  - File: `cloud_environment.py` (class `SecureMultiPartyComputation`)
  - Description: Generates additive shares and reconstructs by summation — a simple secret sharing demo.

- **Federated averaging (FedAvg)**
  - File: `cloud_environment.py` (class `FederatedLearning`)
  - Description: Aggregates client updates via mean.

- **Secure cloud node simulation (distribution)**
  - File: `cloud_environment.py` (class `SecureCloudComputing`)
  - Description: Simulates distributed processing across simple worker nodes.

---

## Assumptions & intended purpose 🧠
- This repository is an **educational prototype** demonstrating privacy techniques and visualizations, not a production-ready security system.
- Datasets are synthetic and small (for visualization/demonstration).
- Keys are generated in-memory per run for simplicity and reproducibility of the demo.
- Many cryptographic and privacy primitives are simulated to illustrate concepts.

---

## Known limitations & caveats ⚠️
- **Homomorphic encryption is simulated** using Fernet: it does NOT provide homomorphic operations.
- **No privacy accounting** (no epsilon composition tracking or formal DP proofs).
- **No secure communications or authentication** (no TLS enforcement, no user auth, no role-based access).
- **Key management**: keys are ephemeral and stored in memory. Replace with a KMS (e.g., Azure Key Vault / AWS KMS) for production.
- **Toy GNN and aggregation**: algorithms are simplified to illustrate flow; for real experiments use `PyTorch Geometric`, `DGL`, or similar.
- **Synchronous, CPU-bound plotting** (Matplotlib) is not scalable—offload or cache in production.

---

## Recommended improvements & next steps 🚀
- Replace simulated HE with a vetted HE library (e.g., Microsoft SEAL, TenSEAL) where homomorphic ops are required.
- Use a DP library with privacy accounting (e.g., Opacus, Google DP) to manage epsilon and composition.
- Integrate a Key Management Service (KMS) for secure key storage and rotation.
- Add authentication, authorization, TLS, and logging/monitoring for production readiness.
- Add unit tests (encryption symmetry, DP statistical properties, API contract tests) and CI.
- Consider Dockerizing the app and providing a simple deployment example or GitHub Actions workflow.

---

## Quick run / verification notes ▶️
- Start the server and access endpoints:
  - `cd PrivacyPreserve`
  - `python app.py`
  - UI: http://localhost:5000
  - Health: http://localhost:5000/api/health
  - Data: http://localhost:5000/api/get_data
  - Graph demo: http://localhost:5000/api/graph_learning (optional; requires heavy deps)

---

If you want, I can add this content to the `README.md` (short summary) and/or create a `REVIEW.md` with suggested talking points for a code review meeting.