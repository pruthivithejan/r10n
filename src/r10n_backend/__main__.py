"""Machine-readable backend entry point for the native r10n frontend."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from importlib.metadata import version
from typing import Any


def build_catalog() -> dict[str, Any]:
    """Export registry metadata without importing automation implementations.

    Returns:
        Protocol version and all automation schemas in registry display order.
    """
    from r10n_backend.registry import list_automations
    from r10n_backend.settings import load_settings
    from r10n_backend.worker import PROTOCOL_VERSION

    settings = load_settings()
    return {
        "protocol": PROTOCOL_VERSION,
        "version": version("r10n"),
        "automations": [
            {
                "id": spec.id,
                "title": spec.title,
                "description": spec.description,
                "category": spec.category,
                "roles": list(spec.roles),
                "confirmation": spec.confirmation,
                "input_schema": spec.input_schema(),
                "field_order": list(spec.input_model.model_fields),
                "setup_hint": (
                    "Create a PDF template profile first with `r10n configure`."
                    if spec.id == "fill-pdfs" and not settings.pdf_profiles
                    else (
                        "Create an SMTP profile first with `r10n config add-smtp-profile <name>`."
                        if spec.id == "email" and not settings.smtp_profiles
                        else ""
                    )
                ),
            }
            for spec in list_automations()
        ],
    }


def main(argv: Sequence[str] | None = None) -> int:
    """Dispatch catalog, JSON Lines worker, or foreground field picker.

    Args:
        argv: Arguments excluding the executable name, or process arguments.

    Returns:
        Backend operation exit status.

    Raises:
        SystemExit: For argparse usage errors or help.
    """
    # JSON and diagnostics use UTF-8 even when Windows redirects streams through
    # a legacy code page. Capture/mocked streams may not support reconfiguration.
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("catalog", help="Emit registry metadata as JSON")
    profile_parser = commands.add_parser("profile-check", help="Check a selected system profile")
    profile_parser.add_argument("automation_id")
    profile_parser.add_argument("profile")
    worker_parser = commands.add_parser("worker", help="Run a v2 JSON Lines worker")
    worker_parser.add_argument("automation_id", help="Registered automation identifier")
    worker_parser.add_argument("--input-json", help="Inline JSON input instead of stdin")
    commands.add_parser("secret-set", help="Store a profile password in the OS credential store")
    commands.add_parser(
        "secret-delete", help="Delete a profile password from the OS credential store"
    )
    inspect_parser = commands.add_parser(
        "pdf-inspect", help="Inspect a template and recipient fields"
    )
    inspect_parser.add_argument("--template", required=True, help="PDF template path")
    inspect_parser.add_argument("--recipients", help="CSV/XLSX/TXT recipient file")
    commands.add_parser("pdf-preview", help="Render a private sample PDF to terminal text")
    commands.add_parser("router-sms", help="Manage messages on a configured ZLT S10 router")
    options = parser.parse_args(argv)

    if options.command == "router-sms":
        from r10n_backend.automations.network.router_sms import perform

        try:
            result = perform(json.load(sys.stdin))
        except (ValueError, RuntimeError, OSError) as error:
            print(str(error), file=sys.stderr)
            return 1
        except Exception:
            print("Router SMS failed; check your router and credential service", file=sys.stderr)
            return 1
        json.dump(result, sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
        return 0

    if options.command == "catalog":
        json.dump(build_catalog(), sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
        sys.stdout.flush()
        return 0

    if options.command == "profile-check":
        from r10n_backend.registry import profile_issue

        json.dump({"issue": profile_issue(options.automation_id, options.profile)}, sys.stdout)
        sys.stdout.write("\n")
        return 0

    if options.command == "pdf-inspect":
        from r10n_backend.automations.documents.fill_pdfs import inspect_pdf

        result = inspect_pdf(options.template, options.recipients)
        json.dump(result, sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
        return 0

    if options.command == "pdf-preview":
        from r10n_backend.automations.documents.fill_pdfs import preview_pdf

        result = preview_pdf(json.load(sys.stdin))
        json.dump(result, sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
        return 0

    if options.command in {"secret-set", "secret-delete"}:
        request = json.load(sys.stdin)
        profile = request.get("profile")
        if not isinstance(profile, str) or not profile.strip():
            raise ValueError("An SMTP profile name is required")
        from r10n_backend.secrets import delete_secret, set_secret

        if options.command == "secret-set":
            secret = request.get("secret")
            if not isinstance(secret, str) or not secret:
                raise ValueError("A non-empty password is required")
            set_secret(profile, secret)
        else:
            delete_secret(profile)
        json.dump({"saved": True}, sys.stdout)
        sys.stdout.write("\n")
        return 0

    from r10n_backend.worker import worker_main

    return worker_main(options.automation_id, options.input_json)


if __name__ == "__main__":
    raise SystemExit(main())
