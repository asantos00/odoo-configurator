# Odoo Configurator

A local Odoo **Community** configuration and verification lab for small factories. Describe how you buy, make, and ship a product, turn the workflow into a JSON blueprint, and test it in a fresh Docker database. The tool does not write to a live Odoo account. This is an independent project, not affiliated with Odoo S.A.

## Try it without an AI account

Clone the repository and run the offline preview with Python 3.10+:

```sh
git clone https://github.com/asantos00/odoo-configurator.git
cd odoo-configurator
python3 -m odoo_installer plan examples/factory.json
```

The preview does not use Docker or make network requests. When ready, [run the full verification in Docker](#reproduce-the-sample).

## Use it with an agent

The workflows use the [Agent Skills specification](https://agentskills.io/specification). Each skill lives at `.agents/skills/<name>/SKILL.md`, and [`AGENTS.md`](AGENTS.md) links to the right one for each task. Keep the skills in the checkout: they refer to its docs, examples and CLI.

Open the checkout in an agent that discovers `.agents/skills/`. In Pi, for example, use `/skill:odoo-interview`. If your agent does not discover that directory, ask it to read the relevant `SKILL.md` through `AGENTS.md`. No specific AI client is required.

1. Start with `odoo-interview`. Describe one purchase, production batch and sale with synthetic data. Explain what happens when a delivery, inspection or order goes wrong.
2. Use `odoo-design` to draft a blueprint. Correct any wrong assumptions and ask the agent to save the JSON outside Git (for example `.workspace/factory.json`) and show the offline preview.
3. Use `odoo-install-lab` to test it. Approve Docker and any image downloads first. Ask which lot was picked, what stayed on hold and how much shipped.
4. Use `odoo-research` for an unfamiliar setup or addon. `odoo-integrations` and `odoo-deployment` help plan provider tests and cutover; they don't connect to providers or deploy anything.

Use synthetic examples. Keep credentials, tax identifiers, customer exports and live URLs out of prompts and Git.

## Find the right documentation, source or addon

The [odoo-research skill](.agents/skills/odoo-research/SKILL.md) checks the version, edition and hosting, uses public case studies to find relevant designs, and looks for official docs, matching source/tests, or a supported provider contract before recommending an option. It does not install plugins or claim a marketplace listing is compatible.

```sh
python3 -m odoo_installer research 'subcontracting actual costing' --major 20 --hosting sh
```

This offline source navigator returns a short list of starting points and checks to run. Use generic queries; no business identifiers or credentials. Read [how the agent researches](docs/odoo-research.md), [implementation precedents](docs/setup-precedents.md) and [addon/connector engineering](docs/connector-engineering.md).

## Reproduce the sample

Requires Python 3.10+, Docker Engine/Compose v2 with a **local** context and enough memory/disk for Odoo and PostgreSQL. Run from the cloned repository (not a system-wide skill install):

```sh
python3 -m odoo_installer validate examples/factory.json
python3 -m odoo_installer plan examples/factory.json
python3 -m odoo_installer verify examples/factory.json --pull
```

The first run downloads the official `odoo:19.0` and `postgres:16` images. Subsequent runs can omit `--pull`. On a Mac with a local Colima context, choose it with `DOCKER_CONTEXT=colima`. Unset `DOCKER_HOST`; remote daemons are refused. Nothing binds an HTTP or database port. If you also have Odoo 20 locally, compare the same fixture with `--major 20 --pull`. For a retained report directory, pass `--out .artifacts/unique-name` (must not exist).

The sample verifies buying, first-expiring-first-out (FEFO) stock selection, manual hold transfers, work-order dependency configuration, lot traceability, CRM/Sales and a **draft** invoice. The local Python validator and preview need no Docker or hosted model. The real lab applies twice, checks persisted state, runs business transactions, rejects broken-configuration controls and removes its own resources. It writes `report.json` and stage logs under `.artifacts/`. If a full run fails, open that report and the named stage log before retrying.

Turn a successful run into a business handoff without touching Docker again:

```sh
python3 -m odoo_installer handoff examples/factory.json .artifacts/RUN/report.json --out .artifacts/RUN/handoff.md
```

Replace `RUN` with the actual directory. If `verify` used `--major`, pass the same override to `handoff`. A missing, failed, or mismatched report cannot produce a handoff.

## What the repository does not replace

The runner tests local Community databases. It does not configure Odoo Online or verify Enterprise, including Enterprise Quality or Shop Floor. Manual hold transfers keep unreleased stock out of normal reservations; they are not role-restricted quality approvals. In an Odoo 20 Community browser rehearsal, the administrator could start a manufacturing step marked **Blocked**. Treat work-order dependencies as workflow configuration, not a hard start gate.

Physical devices, tills, fiscal issuance, provider integration, accounting, migration and cutover need separate acceptance tests. A sandbox pass is not production readiness.

## Guides and validation

- [Interview cards](docs/interview.md), [Odoo patterns](docs/odoo-patterns.md), [versioned sources](docs/sources.md), and [software/scale decisions](docs/software-practices.md).
- [Architecture and isolation](docs/architecture.md), [blueprint format](docs/blueprint.md), [verification contract](docs/verification.md), and [recorded Docker evidence](docs/evidence.md).
- [Provider playbooks](docs/provider-integrations.md) and [integration contract template](docs/integration-contract.md) for TOConline, DPD, PrestaShop, bank feeds, payments, POS devices, mail and OCR.
- [Cloud and release playbook](docs/cloud-release.md) and [release record template](docs/release-record.md) for Online, Odoo.sh and self-hosted environments.
- Run `python3 -m unittest discover -s tests -v` to check the plan, rejected unsafe configurations and skill packaging. GitHub Actions also exercises disposable Docker scenarios. Evidence is based on the images actually tested, not a feature claim copied from the docs.
- Optional model checks (not needed to load or use the skills) with an authorized Claude Code login: `python3 evals/skill_smoke.py --out .artifacts/claude-first-responses`. This sends only synthetic first-response cases with repository instructions, disables tools, and records the model receipt. To generate a synthetic blueprint and check it against the brief and a real Odoo 20 run, use `python3 -m evals.blueprint_smoke --out .artifacts/claude-blueprint` with the local v20 image installed. These may incur provider usage. They do not prove an owner's usability or live deployment readiness.

## Contributing and license

Use [GitHub Issues](https://github.com/asantos00/odoo-configurator/issues) for bugs and feature requests. Include the Odoo major, exact image if known, a synthetic blueprint and the unexpected result. See [SECURITY.md](SECURITY.md) for private vulnerability reports.

Project code and documentation are [MIT licensed](LICENSE). Odoo itself and third-party addons are not included and have their own licenses.
