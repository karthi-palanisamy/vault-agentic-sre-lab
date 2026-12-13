# Designing Zero-Trust AI Agents for SRE

*Lessons from building an AI-powered incident investigator with Vault, Ollama and Python.*

A payment API is returning HTTP 503 errors. An on-call engineer asks an AI agent to investigate. It needs access to logs and metrics. But does it also need the database administrator's password? Should it be able to restart the application just because it thinks that might fix the issue?

I built a small SRE lab to explore these questions and shared it at the West Midlands HashiCorp User Group on December 12, 2026.

In an [April 2026 Cloud Security Alliance survey commissioned by Zenity](https://cloudsecurityalliance.org/artifacts/enterprise-ai-security-starts-with-ai-agents), 53% of organizations reported agents going beyond their intended permissions. Separately, 47% of respondents reported an agent-related security incident in the preceding year. These are self-reported findings, not evidence that permission violations caused every incident.

For my lab, I wanted to see if an agent could investigate an incident without having administrative access.

## Building the lab

Everything ran locally on my MacBook:

- **Ollama and GPT-OSS 20B:** Local inference and tool-call selection.
- **Python agent and tool gateway:** Executes permitted tools.
- **Vault Community Edition:** Authenticates the workload, controls access to secrets and records audit events.
- **Mock monitoring API:** Serves simulated payment application logs and metrics.

The model requests a tool. The gateway obtains the required API key from Vault, calls the monitoring endpoint and returns the operational data to the model. The API key stays outside the model's context.

![Local incident investigation architecture](images/lab-architecture.png)

## Giving the agent its own identity

I configured [Vault AppRole](https://developer.hashicorp.com/vault/docs/auth/approle) to authenticate the workload. The agent normally received a token valid for five minutes. The Secret ID used to log in was single-use and valid for ten minutes.

Here is the actual access policy:

~~~hcl
path "secret/data/sre/logs" {
  capabilities = ["read"]
}

path "secret/data/sre/metrics" {
  capabilities = ["read"]
}
~~~

These paths contain credentials for the monitoring endpoints. The agent has no permission to read the database administrator secret.

## Investigating the payment API incident

I gave the agent a simple task:

> Investigate the payment-api incident. Determine why requests are returning HTTP 503.

Here is an excerpt from the terminal output:

~~~text
[VAULT] Agent authenticated. TTL: 300s

[AGENT] Requested tool: get_application_logs
[AUDIT] get_application_logs: ALLOWED

[AGENT] Requested tool: get_application_metrics
[AUDIT] get_application_metrics: ALLOWED
~~~

The simulated logs showed database connection timeouts. The metrics provided more evidence: a 42% HTTP error rate, an 8.5-second P95 latency and all 100 database connections in use.

The model identified connection pool exhaustion as the probable immediate cause of the 503s. It also recommended increasing the pool size. As an SRE, I would first check for connection leaks, changes in traffic and available database capacity before acting on that recommendation.

The investigation was useful without granting the agent administrative access.

## Testing what the agent cannot do

I ran separate, controlled tests against the gateway and Vault. These were not tool choices made by the model during the successful investigation.

**Unauthorized credential access**

~~~text
[REQUEST] get_database_credentials
[AUDIT] get_database_credentials: HTTP_403
{
  "error": "Request rejected",
  "status": 403
}
~~~

Vault denied the request because the agent's policy did not allow it.

**Unauthorized application restart**

~~~text
[TEST] Attempt to restart payment-api
[AUDIT] restart_application: UNKNOWN_TOOL
{"error": "Tool not permitted"}
~~~

The gateway rejected the restart because that tool was not exposed. This is application-level enforcement, separate from Vault's access policy.

**Token expiration**

I used a 15-second token, read the logs, waited 16 seconds and repeated the request.

~~~text
[TEST 1] Before token expiration
[AUDIT] get_application_logs: ALLOWED

[WAIT] Waiting 16 seconds...

[TEST 2] After token expiration
[AUDIT] get_application_logs: HTTP_403
~~~

This limits future access to Vault. It does not automatically invalidate a static API key already retrieved. Downstream credentials need their own expiry or revocation mechanism.

**Independent auditing**

Vault's [file audit device](https://developer.hashicorp.com/vault/docs/audit) recorded allowed and denied secret reads. Here's a filtered extract from an actual denied request:

~~~json
{
  "path": "secret/data/admin/database",
  "operation": "read",
  "request_id": "a75c2553-ed99-25f2-d504-7e71892a062d",
  "status": "ERROR"
}
~~~

The gateway logs and Vault audit records provide evidence independently of what the model reports.

## When an agent acts on behalf of a human

My lab used Community Edition and AppRole. I also explored, through documentation rather than a live test, how native [Vault Agentic IAM](https://developer.hashicorp.com/vault/ai/iam) approaches delegated authorization in supported Enterprise deployments.

Three concepts are especially useful:

- **Agent Registry:** Records information about an agent and the maximum permissions it may inherit through delegation.
- **Rich Authorization Requests (RAR):** Represent task-specific authorization details, such as a particular secret path and permitted operation. See [RFC 9396](https://www.rfc-editor.org/rfc/rfc9396.html).
- **On-Behalf-Of (OBO):** Lets an agent act using authority delegated from a human, subject to additional restrictions.

In a delegated session where RAR is enforced, the effective permissions are:

**Human ACL ∩ Agent ceiling ∩ Session RAR**

A request must be allowed by all three.

For example, an engineer can read logs, metrics and administrator credentials. The agent's ceiling permits logs and metrics. But the current incident session is scoped only to logs. The agent can read logs, not metrics or administrator credentials.

An agent operating autonomously instead uses its own baseline policies.

## Questions from the live session

The audience raised several practical questions that are worth considering before taking this pattern into production.

**What if prompt injection causes a malicious tool call?** A tool allowlist is a start, not a complete defense. The gateway must also validate arguments, restrict target resources and require approval for sensitive actions.

**How do new agents obtain their first credential (Secret Zero)?** I would prefer an existing platform workload identity. With AppRole, a trusted orchestrator can securely deliver single-use Secret IDs using [response wrapping](https://developer.hashicorp.com/vault/tutorials/auth-methods/approle).

**Who creates the JWT?** In the native Agentic IAM architecture, a trusted external identity provider or authorization server issues the signed access token. Vault validates it and evaluates permissions as a resource server. The AppRole lab instead uses a Vault-issued token.

**Can the agent expand its permissions mid-session?** It may request additional access, but the authorization server must approve a new token within the applicable policies and agent ceiling. The agent cannot widen the existing signed token itself.

## Separating reasoning from authorization

One takeaway from this experiment is that an AI agent's ability to reason about infrastructure should not determine its authority to operate that infrastructure.

I would separate an agent's architecture into four layers:

- **Reasoning:** The AI decides what information it needs.
- **Execution:** The tool gateway validates and executes permitted operations.
- **Authorization:** An independent security system enforces access policies.
- **Accountability:** Audit records provide evidence of what actually happened.

In this experiment, I used Vault for authorization and auditing, but the same architectural principle applies regardless of the underlying technology.

## Taking this into production

I would keep the model behind a trusted gateway. The gateway would obtain task-scoped authorization, retrieve permitted credentials and call downstream services that enforce their own authorization. Changes to production would follow a separate approval and execution workflow.

I would also require secure workload authentication, TLS, appropriately short-lived credentials and centralized audit collection. The in-memory Vault development server used in my lab is not production-ready.

![Illustrative production delegated authorization architecture, not implemented in the lab](images/production-architecture.png)

## Try it yourself

The Python agent, mock service and setup instructions are in the [companion GitHub repository](https://github.com/karthi-palanisamy/vault-agentic-sre-lab).

Once the local environment is configured, the demo commands are:

~~~bash
./run-demo.sh investigate
./run-demo.sh permissions
./run-demo.sh unauthorized
./run-demo.sh expiry
./run-demo.sh audit
~~~

The investigation output may vary between model runs. Authorization should not depend on that output.

My takeaway from the experiment is simple: start by giving an AI agent enough access to help an engineer investigate, then independently test the requests it should not be allowed to make. An agent doesn't need administrator access to be useful.

*This is an independent educational experiment, shared in my personal capacity. All incident data and credentials are fictional.*
