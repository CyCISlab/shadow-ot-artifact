# Shadow-OT Testbed — Public Release

This directory is the **public release** of the Docker testbed described in
the paper *When Shadow OT Opens the Breaker Path: Composition-Conditioned Criticality in Smart Grid*. It contains six containers — five Shadow-OT device-class
references and a simulated PLC — wired together by `docker-compose.yml`.

The public release is **deliberately redacted**: it preserves the service
surfaces (TCP/UDP ports, protocol responders, route shapes) that the cyber
federate uses to measure breaker-control reachability, but removes the
default credentials, command-execution endpoints, shell-access paths, and
vendor-specific identifiers that appeared in the internal version of the
testbed.

## Running the redacted testbed

```bash
cd testbed_public
docker compose build
docker compose up -d
```

Each container will print a one-time runtime credential to its stdout (use
`docker compose logs <service>` to retrieve it). The cyber federate does not
need these credentials to perform the reachability measurements reported in
the paper; they are emitted so an operator can inspect the management
surface manually if desired.

## Verification checklist (run before tagging a release)

1. From the parent directory:
   ```bash
   grep -ri "password\|passwd\|admin/admin\|root:root\|cisco:cisco\|default" testbed_public/
   ```
   Should return zero credential-bearing matches (matches that mention the
   *fact* of redaction in docstrings are fine).
2. ```bash
   grep -ri "CVE-\|cve_\|exploit\|payload\|shellcode\|backdoor" testbed_public/
   ```
   Should return zero matches outside of redaction-history docstrings.
3. `docker compose build` — every container must build clean.
4. `docker compose up -d && sleep 5 && curl -s http://localhost:8040/` —
   the `legacy_hmi` container must respond on its HTTP surface.
5. Run a single smoke composition through the cyber federate against the
    containers — confirm a non-empty run log is produced.
6. Diff the smoke-test breaker counts against the corresponding cells of
   `per_breaker_reachability.csv` — should be within the published Wilson
   half-width.

## What is *not* in this release

- The internal-only Dockerfiles with credentials, telnetd /
  openssh-server packages, command-execution endpoints, and the port-9999
  IP-camera backdoor
- Vendor brand or model identifiers in any container
- CVE-identifier annotations
- Any artifact that would constitute "instructions for attacking a real
  device" within the meaning of the paper's Ethical Considerations section
