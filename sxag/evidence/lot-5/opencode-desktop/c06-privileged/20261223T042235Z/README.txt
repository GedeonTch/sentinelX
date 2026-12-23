SXAG Lot 5 — C06 privileged validation evidence
================================================

This directory is timestamped and owned by the invoking user.
It is never overwritten by a later run.

Layout:
  plan.txt                  exact commands and safety notes
  transcript.log            timestamped command log
  commands/                 one numbered directory per command:
                              command.txt, stdout.txt, stderr.txt,
                              exit-code.txt, meta.txt
  tools/verify_manifest.py  read-only verifier for the sealed 16-file manifest
  tools/verify_existing_install.py
                            read-only verifier for the pre-existing Lot 4B
                            C06 installation and its root-only file contents
  protected-hashes-*.txt    SHA-256 of the protected Lot 5 evidence
  sealed-manifest-*.json    result of the sealed manifest verification
  preflight.json            non-privileged C06 preflight output
  existing-installation-metadata.json
                            non-privileged metadata/hash check report
  existing-install-sudoers.txt
                            read-only capture of /etc/sudoers.d/sxag-c06
  existing-install-record.json
                            read-only capture of /etc/sxag/c06-install.json
  existing-installation-check.json
                            full verification report (components + root-only files)
  installer-check.json      root preflight output (--check, read-only)
  launcher-summary.json     launcher summary (run_id, verdict, evidence path)
  verify-native.json        verify-bundle on the native launcher bundle
  verify-copy.json          verify-bundle on the dedicated copy
  bundle/                   dedicated copy of the native launcher bundle
  summary.json              structured final summary
  summary.txt               human-readable final summary

The existing Lot 4B installation is verified and reused; it is never
installed, reinstalled, rebuilt, uninstalled or deleted by this script.
No C06 validation or lot acceptance is declared here. The launcher/verifier
verdict is evidence for owner review.
