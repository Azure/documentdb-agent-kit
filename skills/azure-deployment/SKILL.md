---
name: documentdb-azure-deployment
description: Author infrastructure-as-code without deploying, or deploy an Azure DocumentDB (with MongoDB compatibility) cluster (`Microsoft.DocumentDB/mongoClusters`) end-to-end — Bicep (primary), Azure CLI (`documentdb` extension), Terraform, or the Azure portal. Every step has a scriptable command, so it works the same for a developer at a terminal, a CI pipeline, or a coding agent. Covers resource-group creation, cluster parameters (tier, storage, server version, sharding, HA), firewall rule configuration, retrieving the connection string, and teardown. Use when the user asks to provision, create, deploy, or spin up an Azure DocumentDB (with MongoDB compatibility) cluster, or wants infrastructure-as-code for one.
license: MIT
---
 
# Deploy Azure DocumentDB
 
Interactive skill for provisioning a managed **Azure DocumentDB** cluster (resource type `Microsoft.DocumentDB/mongoClusters`, API `2026-06-01`). Azure DocumentDB is the managed Azure service built on the open-source [`microsoft/documentdb`](https://github.com/microsoft/documentdb) engine.
 
For running DocumentDB locally instead (Docker / Compose), use `documentdb-local-deployment`. For connection-string tuning after the cluster exists, use `documentdb-connection`.
 
> **Easy to mix up**
> - **CLI:** Azure DocumentDB (with MongoDB compatibility) uses `az documentdb mongocluster`, from the `documentdb` extension (check prerequisites only in deploy mode below). The older `az cosmosdb mongocluster` commands in the `cosmosdb-preview` extension date from before the service was renamed; don't use them for new work.
> - **API version:** use `2026-06-01` for new templates. Many older samples and blog posts use `2024-07-01`.
> - **Portal and scripts:** the portal is a good way to look around, but every step below also has a command. Use the commands for anything you want to repeat, review, or automate.
 
## Choose mode before Step 0

Choose **author-only** or **deploy** from the user's request before any preflight.
A request for IaC/files/a plan is **author-only**, not permission to deploy. If
execution intent is unclear, ask; meanwhile stay author-only.

### Author-only (including scripted and unattended authoring)

Skip Step 0 and all execution steps. Read local reference templates, write
placeholder infrastructure/parameter files and a README, then stop. Missing
tools, login, subscription, or network access must not block file authoring.

- Do not run Azure login, subscription selection/switching, provider registration,
  resource/firewall/role writes, credential retrieval, deploy scripts, or any
  other cloud calls.
- Do not run what-if, Terraform init/plan/apply, tool installation/upgrade, or
  azd. Do not silently fix the environment or prompt to install routing helpers.
- Leave subscription, resource group, region, and secrets as required placeholders
  with no real credentials. Read the Bicep/Terraform references from Step 5
  without executing their commands. Generating a deploy script does not authorize
  running it.
- Record assumptions and choices in the README. For unattended authoring, use
  the dev/test defaults from Step 0.5 and label them as assumptions; otherwise
  ask about production versus dev/test. Explain optional deployment costs:
  resources are billable if the user later chooses to deploy, even with dev defaults.

The [checked-in examples](../../examples/azure-deployment/) are references for
file authoring, not permission to execute `deploy.sh` or `deploy.ps1`.

### Deploy (explicit execution request only)

Choose Bicep, Azure CLI, Terraform, or portal using the Step 5 table **before**
checking tools. Confirm the intended subscription, resource group, region,
resource changes, and costs before executing writes. A deployment request does
not waive the later input, secret-handling, firewall, or teardown confirmations.
What-if is a cloud operation, not offline validation: obtain separate approval
and the [required permissions](https://learn.microsoft.com/azure/azure-resource-manager/bicep/deploy-what-if#required-permissions).
An existing login or resource group is not approval for what-if.

## Step 0 — deploy-mode prerequisites only

Only after an explicit deployment request and path selection, check the relevant
local versions (read-only); do not require every tool for every path:

| Selected path | Local checks |
|---|---|
| Bicep via Azure CLI | `az version`; `az bicep version` |
| Azure CLI one-shot | `az version`; `az extension show --name documentdb` (the extension requires Azure CLI 2.75.0 or later) |
| Terraform | `terraform -version`; `az version` only if using Azure CLI authentication |
| Portal | No local CLI prerequisites |

Report missing tools or incompatible versions and ask before any installation
or upgrade. Never use `check || install`, auto-upgrade, or silently fix it in
place. The extension's CLI minimum is not a blanket requirement for Bicep-only
or portal authoring. Do not run Terraform init/plan/apply as a version check.

For the selected command-line path, inspect the relevant signed-in identity and
Azure state only with the user's authorization:

```bash
# Read-only checks; use only those relevant to the selected path and scope.
az account show --query '{name:name, id:id}' -o json
az provider show --namespace Microsoft.DocumentDB --query registrationState -o tsv
az provider show --namespace Microsoft.DocumentDB \
  --query "resourceTypes[?resourceType=='mongoClusters'].locations[]" -o tsv
```

If login, subscription switching, or provider registration is needed, explain
and obtain approval before doing it; do not automatically repair failures.
Confirm the caller has the required permissions on the intended target scope
(for example, `Microsoft.DocumentDB/mongoClusters/write` to create a cluster).
Missing permissions mean stop and ask the authorized operator, not grant roles.
Use Steps 1–3 to confirm subscription, resource group, and region before writes.

`examples/azure-deployment/deploy.sh` and `deploy.ps1` can log in, register the
provider, and create a resource group automatically. Review those effects and
obtain explicit approval before running them; never run them in author-only mode.

## Step 0.5 — is this production or dev/test?
 
Ask the user **before** anything else in Step 1. The answer drives every default. Never assume.
 
| If "production" (default) | If "dev / prototype / test" |
|---|---|
| Tier: **M30** (minimum that supports HA) | Tier: **M10** or M20 |
| Storage: **128 GiB** per shard | Storage: **32 GiB** |
| HA: **ZoneRedundantPreferred** | HA: **Disabled** |
| Firewall: Private Endpoint; `allowAzureServices: false` | `allowAzureServices: true` + developer IP rule |
| Password source: **Key Vault reference** | Key Vault preferred; literal OK for throwaway |
| Parameters file: `main.parameters.sample.json` | `main.parameters.dev.json` |
 
Production is the safer default — the Bicep template and `main.parameters.sample.json` in `examples/azure-deployment/` ship with M30 + ZoneRedundantPreferred + 128 GiB so that a customer who runs `./deploy.sh <rg> <location>` without overrides ends up with a cluster they can actually put workloads on. If the user answers "dev", either:
 
- pass `--parameters @main.parameters.dev.json` to the deploy script, **or**
- override on the command line:
  ```bash
  az deployment group create \
    --resource-group "<rg>" \
    --template-file main.bicep \
    --parameters computeTier=M10 storageSizeGb=32 haTargetMode=Disabled
  ```
 
## Step 1 — pick the Azure subscription (always ask, never assume)
 
The currently active subscription from `az account show` may not be the one the user wants. Always list and confirm — never silently use the active one.
 
```bash
# Show all subscriptions the signed-in user can access
az account list --query "[].{Name:name, SubscriptionId:id, State:state, IsDefault:isDefault}" \
  --output table
```
 
Present the list to the user and ask them to pick one (by name or ID). Then set it active so subsequent commands are scoped to it:
 
```bash
az account set --subscription "<subscription-id-or-name>"
az account show --query "{name:name, id:id}" -o table   # confirm
```
 
Record the chosen subscription ID as `$SUBSCRIPTION_ID` and pass `--subscription "$SUBSCRIPTION_ID"` to every subsequent `az` command in this flow — this guarantees RG / region lookups stay scoped to the user's choice even if the active context drifts.
 
If the user has only one subscription, still confirm out loud ("I'll deploy into `<name>` — OK?") rather than silently proceeding.
 
## Step 2 — pick the resource group in that subscription (existing or new)
 
List the resource groups **scoped to the chosen subscription** (do not omit `--subscription` — it prevents showing RGs from a different context):
 
```bash
az group list \
  --subscription "$SUBSCRIPTION_ID" \
  --query "[].{Name:name, Location:location}" \
  --output table
```
 
Present the list to the user and ask them to pick **one of**:
 
**(a) Reuse an existing RG** — take its `location` from the table above and use that as the cluster's region by default. **Skip Step 3** (the region is already fixed by the RG). Record it as `$LOCATION`.
 
**(b) Create a new RG** — ask the user for the new RG name, then continue to Step 3 to pick a region before creating it.
 
Do not proceed to Step 3 or Step 4 until the user has explicitly picked (a) or (b).
 
## Step 3 — pick the Azure region (only when creating a new RG)
 
Reached only when the user chose 2(b). List the regions that support `Microsoft.DocumentDB/mongoClusters` so the user can pick one that is both regionally appropriate and supported:
 
```bash
az provider show \
  --subscription "$SUBSCRIPTION_ID" \
  --namespace Microsoft.DocumentDB \
  --query "resourceTypes[?resourceType=='mongoClusters'].locations[]" \
  --output tsv
```
 
Present the list and ask the user to pick one. Record it as `$LOCATION`. Then create the RG in the chosen subscription + region:
 
```bash
az group create \
  --subscription "$SUBSCRIPTION_ID" \
  --name "<new-rg-name>" \
  --location "$LOCATION"
```
 
Confirm creation succeeded before moving on:
 
```bash
az group show --subscription "$SUBSCRIPTION_ID" --name "<new-rg-name>" --query "{name:name, location:location, state:properties.provisioningState}" -o table
```
 
## Step 4 — gather the remaining cluster inputs
 
Now that subscription, RG, and location are fixed, ask for cluster-specific values:
 
| Input | Example | Notes |
|---|---|---|
| Cluster name | `docdb-prod-001` | 8–40 chars, lowercase letters/digits/hyphens; globally unique in Azure |
| Admin username | `clusteradmin` | Avoid reserved names like `admin`, `root` |
| Admin password | — | 8–128 chars; store in Key Vault — **never commit** |
| Compute tier | **M30** (prod default) / `M10`–`M20` (dev) | Full list: `M10`, `M20`, `M30`, `M40`, `M50`, `M60`, `M80`, `M200` |
| Storage per shard (GiB) | **128** (prod default) / `32` (dev) | |
| Shard count | `1` (sufficient up to TB scale) | |
| High availability | **ZoneRedundantPreferred** (prod default) / `SameZone` / `Disabled` (dev) | Non-Disabled values require M30+ |
| MongoDB server version | `8.0` | |
| Public network access | Default `Enabled` with firewall rules | Or disable and attach Private Endpoint (see `documentdb-security`) |
| Authentication modes | `NativeAuth` + `MicrosoftEntraID` | Turns on Microsoft Entra sign-in alongside the admin user. Bicep: `authConfig: { allowedModes: [...] }`; CLI: `--auth-allowed-modes`. See `documentdb-security` for adding Entra users. |
 
If the user didn't answer Step 0.5, ask again — without that answer you can't pick the right tier/HA defaults.
 
## Step 5 — choose a deployment path

Choose this path before Step 0 in deploy mode. In author-only mode, use the
references to generate files and stop; do not execute Steps 6–10.
 
| Path | Use when | Section |
|---|---|---|
| **Bicep** (recommended) | Repeatable infra-as-code, PR-reviewed, committed to repo | [Step 6a](#step-6a--deploy-with-bicep) |
| **Azure CLI one-shot** | Prototype, local dev, quick validation | [Step 6b](#step-6b--deploy-with-azure-cli-one-shot) |
| **Terraform** | Existing Terraform estate | [Step 6c](#step-6c--deploy-with-terraform) |
| **Portal** | First-time users who want to see the options in the UI. Not repeatable or scriptable; for automation, use one of the paths above. | [Azure portal quickstart](https://learn.microsoft.com/azure/documentdb/quickstart-portal) |
 
For Bicep, load `references/bicep-cluster-template.md` — it contains the canonical parameterized template and an optional private-endpoint variant.
 
## Step 6a — deploy with Bicep
 
Generate `main.bicep` using the template in `references/bicep-cluster-template.md`, then:
 
```bash
# 1. Sign in + select subscription
az login
az account set --subscription "<subscription-name-or-id>"
 
# 2. Create the resource group
az group create \
  --name "<resource-group-name>" \
  --location "<location>"
 
# 3. Deploy — you'll be prompted for adminUsername / adminPassword
az deployment group create \
  --resource-group "<resource-group-name>" \
  --template-file main.bicep
 
# Non-interactive: use a parameters file (do NOT commit passwords)
az deployment group create \
  --resource-group "<resource-group-name>" \
  --template-file main.bicep \
  --parameters @main.parameters.json
```
 
**Secret handling.** Never hardcode `adminPassword` in `main.parameters.json` or a repo. Options:
 
- Reference Key Vault from the parameters file:
  ```json
  {
    "adminPassword": {
      "reference": {
        "keyVault": { "id": "/subscriptions/.../vaults/kv-documentdb" },
        "secretName": "docdb-admin-password"
      }
    }
  }
  ```
- Or pass inline from the shell's own secret source: `--parameters adminPassword="$(az keyvault secret show ... --query value -o tsv)"`.
## Step 6b — deploy with Azure CLI one-shot
 
For quick iteration without a Bicep file, use the `documentdb` CLI extension:
 
```bash
az login
az account set --subscription "<subscription-name-or-id>"
# Only after explicit approval to install or upgrade the extension:
az extension add --name documentdb --upgrade
az group create --name rg-docdb-dev --location eastus2
 
# Set DOCDB_ADMIN_PASSWORD first, from Key Vault or your shell's secret store
az documentdb mongocluster create \
  --resource-group rg-docdb-dev \
  --name docdb-dev-001 \
  --location eastus2 \
  --admin-user clusteradmin \
  --admin-password "$DOCDB_ADMIN_PASSWORD" \
  --server-version "8.0" \
  --tier "M10" \
  --storage-size 32 \
  --shard-count 1 \
  --high-availability "Disabled" \
  --auth-allowed-modes "NativeAuth" "MicrosoftEntraID" \
  --public-network-access "Enabled"
 
# "Allow Azure services" shortcut uses 0.0.0.0 for both start and end
az documentdb mongocluster firewall-rule create \
  --resource-group rg-docdb-dev \
  --cluster-name docdb-dev-001 \
  --name AllowAllAzureServices \
  --start-ip-address 0.0.0.0 \
  --end-ip-address 0.0.0.0
```
 
The `documentdb` extension's commands are currently marked preview. If you can't install CLI extensions, the generic Resource Manager commands do the same with only the core CLI:
 
```bash
az resource create \
  --resource-group rg-docdb-dev \
  --name docdb-dev-001 \
  --resource-type "Microsoft.DocumentDB/mongoClusters" \
  --api-version 2026-06-01 \
  --location eastus2 \
  --properties '{
    "administrator": { "userName": "clusteradmin", "password": "REPLACE_WITH_STRONG_PASSWORD" },
    "serverVersion": "8.0",
    "sharding":       { "shardCount": 1 },
    "storage":        { "sizeGb": 32 },
    "highAvailability": { "targetMode": "Disabled" },
    "compute":        { "tier": "M10" }
  }'
 
# Add a firewall rule — "Allow Azure services" shortcut uses 0.0.0.0 for both start and end
az resource create \
  --resource-group rg-docdb-dev \
  --name "docdb-dev-001/AllowAllAzureServices" \
  --resource-type "Microsoft.DocumentDB/mongoClusters/firewallRules" \
  --api-version 2026-06-01 \
  --properties '{ "startIpAddress": "0.0.0.0", "endIpAddress": "0.0.0.0" }'
```
 
Never paste a real password on the command line in shared terminals — read it from an env var or Key Vault.
 
## Step 6c — deploy with Terraform
 
Prefer this when the user already uses Terraform. The AzureRM provider 4.x exposes `azurerm_mongo_cluster`, which targets `Microsoft.DocumentDB/mongoClusters` API `2025-09-01`.
 
Load `references/terraform-cluster-template.md` for the canonical `main.tf` (with variables, validation, sample `terraform.tfvars`, and the firewall-rule pattern via the AzAPI provider). Then:
 
```bash
export ARM_SUBSCRIPTION_ID=$(az account show --query id -o tsv)
export TF_VAR_admin_password=$(az keyvault secret show \
  --vault-name <kv-name> --name docdb-admin-password --query value -o tsv)
 
# Deployment only; initialization and provider upgrades need approval too.
terraform init -upgrade
terraform plan  -out main.tfplan
terraform apply main.tfplan
```
 
The provider's `high_availability_mode` accepts only `Disabled` and `ZoneRedundantPreferred` (the API also accepts `SameZone`, but that mode is not exposed through `azurerm_mongo_cluster` 4.x — use the Bicep template if you need it). Full Microsoft quickstart: https://learn.microsoft.com/azure/documentdb/quickstart-terraform.
 
## Step 7 — verify the deployment
 
```bash
az resource list \
  --resource-group "<resource-group-name>" \
  --namespace Microsoft.DocumentDB \
  --resource-type mongoClusters \
  --query "[].name" \
  --output json
```
 
Expect one entry matching your cluster name.
 
## Step 8 — retrieve the connection string
 
Either way, copy the string the service gives you rather than assembling it by hand.
Select by the returned entry's `name` for the intended endpoint (`Self` or
`GlobalReadWrite`) and authentication mode, not array order. Follow the canonical
[service-returned URI selection guidance](../connection/SKILL.md#select-a-service-returned-uri)
for missing/duplicate entries, native placeholders versus Entra/OIDC, and TLS/retry
settings. Both endpoint forms are valid; do not synthesize a hostname.
 
**In the portal:** open the cluster, then **Connection strings**.
 
**From the CLI:** use an approved secret-handling workflow that captures the
response without printing it to a shared terminal or log; disable shell tracing.
The commands below identify the retrieval operation, not a request to paste its
output into chat.
 
```bash
az documentdb mongocluster list-connection-strings \
  --cluster-name "<cluster-name>" \
  --resource-group "<resource-group-name>"
```
 
Without the `documentdb` extension:
 
```bash
az resource invoke-action \
  --action listConnectionStrings \
  --ids "$(az resource show -g "<resource-group-name>" -n "<cluster-name>" \
           --resource-type Microsoft.DocumentDB/mongoClusters --query id -o tsv)" \
  --api-version 2026-06-01
```
 
Both need `Microsoft.DocumentDB/mongoClusters/listConnectionStrings/action`, which the Contributor role includes.
 
Native-auth strings can contain a `<password>` placeholder. Fill and percent-encode credential components locally at run time from an approved environment variable or Key Vault workflow; Entra uses its own returned URI and driver OIDC options. Don't save the completed string in a file or commit it. Keep completed URIs, passwords, and tokens out of stdout, shell traces, logs, and chat; do not run retrieval in a recorded/traced session that could expose credentials.
 
Form of the connection string:
 
```
mongodb+srv://<user>:<password>@<cluster>.global.mongocluster.cosmos.azure.com/?tls=true&authMechanism=SCRAM-SHA-256&retrywrites=false&maxIdleTimeMS=120000
```
 
See `documentdb-connection` for driver-specific tuning.
 
## Step 9 — configure access
 
Pick one posture and help the user apply it:
 
- **Public + firewall** (dev only). Add the developer's IP:
  ```bash
  MY_IP=$(curl -s https://api.ipify.org)
  az documentdb mongocluster firewall-rule create \
    --resource-group rg-docdb-dev \
    --cluster-name docdb-dev-001 \
    --name "dev-$(whoami)" \
    --start-ip-address "$MY_IP" \
    --end-ip-address "$MY_IP"
  ```
 
  In the portal, the cluster's **Networking** page has **+ Add current client IP address**, which does the same.
  The `0.0.0.0`–`0.0.0.0` rule is the documented shortcut for "Allow Azure services and resources within Azure" — use for serverless workloads. Never leave `0.0.0.0–255.255.255.255` in place outside a short connection test.
- **Private Endpoint** (prod). See `documentdb-security` — public access should be disabled and a Private DNS zone added.
- **Entra RBAC / CMK / diagnostic settings**. See `documentdb-security` and `documentdb-monitoring`.
## Step 10 — teardown
 
```bash
az group delete --name "<resource-group-name>" --yes --no-wait
```
 
Confirm with the user before running — this removes everything in the resource group, not just the cluster.
 
## References
 
- [Quickstart: Deploy an Azure DocumentDB cluster using Bicep](https://learn.microsoft.com/azure/documentdb/quickstart-bicep)
- [Quickstart: Create an Azure DocumentDB cluster by using the Azure portal](https://learn.microsoft.com/azure/documentdb/quickstart-portal)
- [`Microsoft.DocumentDB/mongoClusters` resource reference](https://learn.microsoft.com/azure/templates/microsoft.documentdb/mongoclusters)
- Loaded as needed: `references/bicep-cluster-template.md`, `references/terraform-cluster-template.md`
- Ready-to-run copy (no agent required): [`examples/azure-deployment/`](../../examples/azure-deployment/)
## Related skills
 
- `documentdb-local-deployment` — Docker / Compose for running DocumentDB locally
- `documentdb-connection` — connection-string tuning after the cluster exists
- `documentdb-security` — Private Endpoint, Entra RBAC, CMK
- `documentdb-high-availability` — HA, cross-region replica, SLA tiers
- `documentdb-monitoring` — diagnostic settings, slow-query logs
 
