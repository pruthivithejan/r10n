"""Declarative automation catalog used by every r10n interface.

An automation defines its validated inputs and execution adapter once, allowing
terminal UIs, scripts, and generated documentation to share one contract without
importing automation implementations until execution time.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from r10n_backend.registry.adapters import (
    EventCallback,
    Executor,
    normalize_result,
    resolve_profile_name,
    run_colors,
    run_contacts,
    run_email,
    run_fill_pdfs,
    run_images,
    run_logos,
    run_markdown_to_pdf,
    run_rename,
    run_sinhala_font,
    run_validate,
    run_video,
    run_website_images,
)
from r10n_backend.registry.inputs import (
    AutomationInput,
    ColorsInput,
    ContactsInput,
    EmailInput,
    FillPdfsInput,
    ImagesInput,
    LogosInput,
    MarkdownToPdfInput,
    RenameInput,
    SinhalaFontInput,
    ValidateCsvInput,
    VideoInput,
    WebsiteImagesInput,
)
from r10n_backend.settings import load_settings

CATEGORIES = ("Design", "Documents", "Network", "Utilities")


@dataclass(frozen=True)
class AutomationSpec:
    """Metadata and execution contract for one automation."""

    id: str
    title: str
    description: str
    category: str
    roles: tuple[str, ...]
    input_model: type[AutomationInput]
    executor: Executor
    confirmation: str | None = None
    artifact_fields: tuple[tuple[str, ...], ...] = ()

    def input_schema(self) -> dict[str, Any]:
        """Return the form schema with named profiles and user output defaults."""
        schema = self.input_model.model_json_schema()
        settings = load_settings()
        properties = schema.get("properties", {})
        if self.id == "email":
            names = sorted(settings.smtp_profiles)
            field = properties.get("smtp_profile", {})
            if names:
                field["enum"] = names
                field["default"] = (
                    settings.active_smtp_profile
                    if settings.active_smtp_profile in names
                    else names[0]
                )
        elif self.id == "fill-pdfs":
            names = sorted(settings.pdf_profiles)
            field = properties.get("config_profile", {})
            if names:
                field["enum"] = names
                field["default"] = (
                    settings.active_pdf_profile
                    if settings.active_pdf_profile in names
                    else names[0]
                )

        root = (
            Path(settings.output_directory).expanduser().resolve()
            if settings.output_directory
            else Path("r10n-output")
        )
        for name in ("output_directory", "report_file", "output_path", "output_file"):
            field = properties.get(name, {})
            default = field.get("default")
            if isinstance(default, str) and default.startswith("r10n-output/"):
                field["default"] = str(root / Path(default).relative_to("r10n-output"))
        return schema

    def validate(self, payload: dict[str, Any]) -> AutomationInput:
        """Validate a raw payload using this automation's input model.

        Args:
            payload: Untrusted input values from a CLI or UI.

        Returns:
            Validated automation input model.

        Raises:
            pydantic.ValidationError: If the payload is invalid.
        """
        normalized = dict(payload)
        schema = self.input_schema()
        defaults = self.input_model.model_json_schema().get("properties", {})
        for name in ("output_directory", "report_file", "output_path", "output_file"):
            original = defaults.get(name, {}).get("default")
            resolved = schema.get("properties", {}).get(name, {}).get("default")
            if (
                resolved is not None
                and resolved != original
                and normalized.get(name, original) == original
            ):
                normalized[name] = resolved
        return self.input_model.model_validate(normalized)


def profile_issue(automation_id: str, requested: str) -> str:
    """Check a selected profile without running its automation.

    Args:
        automation_id: The automation that uses the profile.
        requested: The profile name selected in the interactive form.

    Returns:
        An actionable setup message or an empty string when ready.
    """
    settings = load_settings()
    if automation_id == "fill-pdfs":
        name = resolve_profile_name(requested, settings.active_pdf_profile)
        pdf_profile = settings.pdf_profiles.get(name)
        if pdf_profile is None:
            return "Create a PDF template profile with r10n configure."
        if not Path(pdf_profile.template_pdf).is_file():
            return "The profile's template PDF is missing.\nr10n configure --name <profile>"
    elif automation_id == "email":
        from r10n_backend.secrets import get_secret

        name = resolve_profile_name(requested, settings.active_smtp_profile)
        if name not in settings.smtp_profiles:
            return "Create an SMTP profile with r10n config add-smtp-profile <name>."
        try:
            if get_secret(name) is None:
                return "SMTP password missing.\nr10n config set-secret <profile>"
        except Exception:
            return "Cannot read the SMTP password. Check the OS credential store."
    return ""


AUTOMATIONS = (
    # Design
    AutomationSpec(
        id="images",
        title="Optimize images",
        description="Compress and convert batches of images to WebP.",
        category="Design",
        roles=("design", "media", "web"),
        input_model=ImagesInput,
        executor=run_images,
        artifact_fields=(("files", "*", "output_file"),),
    ),
    AutomationSpec(
        id="website-images",
        title="Download website images",
        description="Crawl a website and save converted image assets by page.",
        category="Design",
        roles=("design", "media", "web"),
        input_model=WebsiteImagesInput,
        executor=run_website_images,
        artifact_fields=(
            ("output_directory",),
            ("pages", "*", "output_directory"),
            ("files", "*", "output_file"),
        ),
    ),
    AutomationSpec(
        id="logos",
        title="Download logos",
        description="Find and download company logos from SVGL.",
        category="Design",
        roles=("design", "brand", "marketing"),
        input_model=LogosInput,
        executor=run_logos,
        artifact_fields=(("output_directory",), ("logos", "*", "output_file"), ("manifest_file",)),
    ),
    AutomationSpec(
        id="colors",
        title="Convert CSS colors",
        description="Convert legacy CSS color values to OKLCH.",
        category="Design",
        roles=("design", "web", "css"),
        input_model=ColorsInput,
        executor=run_colors,
        confirmation="Disable dry run only when you are ready to modify CSS files.",
    ),
    AutomationSpec(
        id="video",
        title="Create asset video",
        description="Turn images and PDF pages into a short MP4.",
        category="Design",
        roles=("design", "media", "social"),
        input_model=VideoInput,
        executor=run_video,
        artifact_fields=(("output_file",),),
    ),
    AutomationSpec(
        id="sinhala-font",
        title="Convert legacy Sinhala fonts",
        description="Inspect legacy glyphs and build a Unicode TrueType font and WOFF2 webfont.",
        category="Design",
        roles=("design", "typography", "web"),
        input_model=SinhalaFontInput,
        executor=run_sinhala_font,
        artifact_fields=(("files", "*"),),
    ),
    # Documents
    AutomationSpec(
        id="fill-pdfs",
        title="Fill PDF templates",
        description="Generate personalized PDFs from structured recipient data.",
        category="Documents",
        roles=("documents", "operations", "events"),
        input_model=FillPdfsInput,
        executor=run_fill_pdfs,
        artifact_fields=(("output_directory",),),
    ),
    AutomationSpec(
        id="md2pdf",
        title="Convert Markdown to PDF",
        description="Turn Markdown files or directories into styled PDFs.",
        category="Documents",
        roles=("documents", "writing", "operations"),
        input_model=MarkdownToPdfInput,
        executor=run_markdown_to_pdf,
        artifact_fields=(("output_path",), ("files", "*", "output")),
    ),
    # Network
    AutomationSpec(
        id="email",
        title="Send personalized email",
        description="Send personalized messages with matching PDF attachments.",
        category="Network",
        roles=("network", "communication", "operations"),
        input_model=EmailInput,
        executor=run_email,
        confirmation="This automation sends real email to every valid recipient.",
    ),
    # Utilities
    AutomationSpec(
        id="contacts",
        title="Generate contacts",
        description="Create a VCF contact list from phone numbers.",
        category="Utilities",
        roles=("utilities", "people", "operations"),
        input_model=ContactsInput,
        executor=run_contacts,
        artifact_fields=(("output_file",),),
    ),
    AutomationSpec(
        id="rename",
        title="Batch rename files",
        description="Preview or apply consistent filename transformations.",
        category="Utilities",
        roles=("utilities", "files", "operations"),
        input_model=RenameInput,
        executor=run_rename,
        confirmation="Disable dry run only when you are ready to rename files.",
    ),
    AutomationSpec(
        id="validate",
        title="Validate CSV data",
        description="Validate CSV rows against an optional reusable schema.",
        category="Utilities",
        roles=("utilities", "data", "operations"),
        input_model=ValidateCsvInput,
        executor=run_validate,
        artifact_fields=(("report_file",), ("cleaned_file",)),
    ),
)

AUTOMATION_BY_ID = {automation.id: automation for automation in AUTOMATIONS}


def get_automation(automation_id: str) -> AutomationSpec:
    """Return an automation specification by stable identifier.

    Args:
        automation_id: Stable automation identifier.

    Returns:
        Matching automation specification.

    Raises:
        KeyError: If the automation does not exist.
    """
    try:
        return AUTOMATION_BY_ID[automation_id]
    except KeyError as error:
        raise KeyError(f"Unknown automation: {automation_id}") from error


def list_automations() -> tuple[AutomationSpec, ...]:
    """Return all registered automations in display order."""
    return AUTOMATIONS


__all__ = [
    "AUTOMATIONS",
    "AUTOMATION_BY_ID",
    "CATEGORIES",
    "AutomationInput",
    "AutomationSpec",
    "ColorsInput",
    "ContactsInput",
    "EmailInput",
    "EventCallback",
    "Executor",
    "FillPdfsInput",
    "ImagesInput",
    "LogosInput",
    "MarkdownToPdfInput",
    "RenameInput",
    "SinhalaFontInput",
    "ValidateCsvInput",
    "VideoInput",
    "WebsiteImagesInput",
    "get_automation",
    "list_automations",
    "normalize_result",
    "profile_issue",
]
