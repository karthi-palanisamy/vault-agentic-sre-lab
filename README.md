# Who Authorized the Agent?

Building Zero-Trust AI Agents with HashiCorp Vault.

A reproducible, local demonstration of secure AI-powered
Site Reliability Engineering using HashiCorp Vault,
Ollama, and GPT-OSS 20B.

## Overview

As AI agents evolve from conversational assistants into
autonomous infrastructure operators, intelligence alone
is insufficient. Agents require independently enforced
identity, authorization, and accountability.

This project demonstrates how an AI-powered SRE agent
can investigate a simulated production incident while
operating within explicit security boundaries.

## Learning Resources

- [Designing Zero-Trust AI Agents for SRE](docs/designing-zero-trust-ai-agents-for-sre.md)


## Architecture

```mermaid
flowchart TD
    A[Human Operator] --> B[AI SRE Agent]
    B <--> C[Ollama - GPT-OSS 20B]
    B --> D[Trusted Tool Gateway]
    D --> E[HashiCorp Vault]
    D --> F[Simulated Production API]
    E --> G[Vault Audit Trail]
    D --> H[Application Audit Trail]
    F --> D
    D --> B
```

## Security Capabilities

- Dedicated workload identity using Vault AppRole
- Least-privilege ACL policies
- Short-lived Vault tokens
- Single-use Secret IDs
- Explicit tool allowlisting
- Independent authorization enforcement
- Credential isolation from the language model
- Independent Vault and application audit trails

## Prerequisites

- HashiCorp Vault Community Edition
- Ollama
- GPT-OSS 20B
- Python 3.10+
- Bash

## Local Setup

Clone the repository:

```bash
git clone https://github.com/karthi-palanisamy/vault-agentic-sre-lab.git
cd vault-agentic-sre-lab
```

> **Security notice:** This lab uses synthetic credentials. `demo-root` is a predefined root token for local development only. Never expose the development server externally, reuse this token in production, or store real credentials in this environment.

Start Vault in a dedicated terminal:

```bash
vault server -dev \
  -dev-listen-address="127.0.0.1:8200" \
  -dev-root-token-id="demo-root"
```

In the project terminal:

```bash
export VAULT_ADDR="http://127.0.0.1:8200"
export VAULT_TOKEN="demo-root"

python3 -m venv .venv
source .venv/bin/activate

./setup.sh
```

Start Ollama if it is not already running:

```bash
ollama serve
```

Download the model:

```bash
ollama pull gpt-oss:20b
```

Start the simulated production API in another terminal:

```bash
python3 mock_server.py
```

## Demonstration Scenarios

| Scenario | Command |
|---|---|
| Autonomous incident investigation | ./run-demo.sh investigate |
| Least-privilege authorization | ./run-demo.sh permissions |
| Unauthorized action prevention | ./run-demo.sh unauthorized |
| Short-lived authorization | ./run-demo.sh expiry |
| Independent audit trail | ./run-demo.sh audit |

## Security Boundaries

The language model selects tools but does not directly
receive Vault tokens, passwords, or API keys.

The tool gateway validates operations independently.

Vault enforces access to secrets using ACL policies.

The administrator token is excluded from the Python
agent process environment.

## Project Structure

- agent.py: AI agent orchestration
- tools.py: Trusted tool execution gateway
- mock_server.py: Simulated production infrastructure
- demo.py: Demonstration scenarios
- run-demo.sh: Credential provisioning and execution
- setup.sh: Vault environment configuration

## Scope and Limitations

This project demonstrates foundational security controls
using Vault Community Edition.

It does not implement native Vault Agentic IAM features.

The infrastructure and credentials are synthetic.

The unauthorized restart test is a deterministic gateway
test, not an autonomous LLM-generated operation.

Vault token expiration prevents subsequent secret
retrieval but does not invalidate previously retrieved
static API keys.

Vault development mode is intended only for local
experimentation and must not be used in production.

## Key Takeaway

Intelligence does not imply authority.

AI agents should operate within independently enforced,
least-privilege, time-bound, and auditable security
boundaries.


## License

Licensed under the [MIT License](LICENSE).
