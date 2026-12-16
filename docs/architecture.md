# Runtime architecture

The installer is a skills pack plus a deterministic local CLI, not a hosted agent or an Odoo module. Keep decisions, execution, and evidence separate.

1. **Interview/design** produce a requirements record and a JSON blueprint. `spec.py` validates structural and referential rules and prints a pure offline preview. Manifest keys cannot choose executable code, credentials or URLs.
2. **Lab runner** renders and checks Compose isolation before creating resources. It uses a randomly named project, an internal network, exact named volumes, no bound ports, no host mounts, no secret injection, no cron and no HTTP. Only a local Docker socket/context is accepted. Ensure the local engine and its official images are trustworthy; a compromised daemon is outside the boundary.
3. **ORM apply** feeds the validated data as encoded JSON to trusted Python in the Odoo shell. Apply writes only to the fixed lab DB, and checks runtime major/edition assumptions. A plan marker rejects a different plan in the same DB. Exact replay returns without writing; a separate process reads records to detect drift rather than treating the marker as evidence.
4. **Verify** reads actual records independently of the create script, then runs Odoo business actions inside a rollback-only acceptance rehearsal. Its stdout yields one typed report. Rejection controls change one property at a time in the real lab and verify the resulting failure; their changes are not committed. Runtime implementations are version-specific where Odoo APIs differ.
5. **Teardown** targets only the generated project and checks for its remaining containers, volumes and networks. A cleanup failure makes the result fail. Ctrl-C, TERM and HUP take the teardown path; a hard kill or stopped daemon can prevent it. Use the generated project identity from the local logs to investigate that exact project's resources. CLI artifacts are local and gitignored. Do not retain or upload reports with business records unless authorized.

## Extend without creating a generic write agent

- Add a pack only when a specific evidenced requirement cannot be covered. Define format, capability, independent acceptance and wrong-configuration control together. Put sensitive/live adapters in a separate reviewed design; do not extend the sandbox executor by adding an `--odoo-url` option.
- To support a new major, run the exact fixture and failure suite, pin or record image identity, and document major-specific hooks. Treat plain Online, Studio, Odoo.sh and self-hosted as distinct deployment contracts.
- Run a unit check and evidence-bearing focused integration on every feature. Add a representative owner trial before claiming autonomous installation or using this with real data.
