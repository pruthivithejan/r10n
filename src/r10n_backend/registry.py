"""Declarative automation catalog used by every r10n interface.

The registry is intentionally independent from Typer and Textual. An automation
defines its validated inputs and execution adapter once, allowing terminal UIs,
scripts, and future frontends to share the same contract.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass, is_dataclass
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from r10n_backend.settings import load_settings

EventCallback = Callable[[str, dict[str, Any]], None]
Executor = Callable[[BaseModel, EventCallback], Any]


class AutomationInput(BaseModel):
    """Base model for automation inputs."""

    model_config = ConfigDict(extra="forbid")


class ContactsInput(AutomationInput):
    """Inputs for contact-card generation."""

    input_file: str = Field(
        ...,
        min_length=1,
        description="Text file containing one phone number per line",
        json_schema_extra={"ui:widget": "file", "ui:extensions": [".txt"]},
    )
    output_file: str = Field(
        "r10n-output/contacts.vcf",
        description="VCF file to create",
        json_schema_extra={"ui:widget": "save_file"},
    )
    prefix: str = Field("Contact", min_length=1, description="Contact name prefix")


class FillPdfsInput(AutomationInput):
    """Inputs for filling PDF templates."""

    recipients_file: str = Field(
        ...,
        min_length=1,
        description="CSV, XLSX, or TXT recipient data",
        json_schema_extra={"ui:widget": "file", "ui:extensions": [".csv", ".xlsx", ".txt"]},
    )
    config_profile: str = Field(
        "default",
        min_length=1,
        title="PDF profile",
        description="Saved PDF template profile",
        json_schema_extra={
            "ui:widget": "profile",
            "ui:setup": "Create or update a profile with r10n configure.",
        },
    )


class ImagesInput(AutomationInput):
    """Inputs for image optimization."""

    input_directory: str = Field(
        ...,
        min_length=1,
        description="Directory containing source images",
        json_schema_extra={"ui:widget": "directory"},
    )
    output_directory: str = Field(
        "r10n-output/images",
        description="Directory for optimized WebP images",
        json_schema_extra={"ui:widget": "save_directory"},
    )
    quality: int = Field(85, ge=1, le=100, description="WebP quality percentage")
    max_size_mb: float = Field(1.0, gt=0, description="Maximum output size in megabytes")
    prefix: str = Field("img", description="Output filename prefix")
    preserve_filenames: bool = Field(True, description="Keep the original filenames")


class WebsiteImagesInput(AutomationInput):
    """Inputs for downloading images from a website."""

    url: str = Field(..., min_length=1, description="Website URL to crawl")
    output_directory: str = Field(
        "r10n-output/website-images",
        description="Directory for downloaded images",
        json_schema_extra={"ui:widget": "save_directory"},
    )
    output_format: Literal["webp", "jpg", "png"] = Field(
        "webp", description="Converted image format"
    )
    quality: int = Field(85, ge=1, le=100, description="JPG/WebP quality percentage")
    timeout: int = Field(5, ge=1, description="Request timeout in seconds")
    max_pages: int = Field(50, ge=0, description="Maximum pages to crawl; 0 means unlimited")


class LogosInput(AutomationInput):
    """Inputs for downloading brand logos."""

    names: str = Field(..., min_length=1, description="Comma-separated company or brand names")
    output_directory: str = Field(
        "r10n-output/logos",
        description="Directory for downloaded SVG files",
        json_schema_extra={"ui:widget": "save_directory"},
    )
    timeout: int = Field(5, ge=1, description="Request timeout in seconds")
    max_candidates: int = Field(20, ge=1, description="Maximum candidate URLs per logo")
    overwrite: bool = Field(False, description="Replace existing logo files")
    write_manifest: bool = Field(True, description="Write a JSON result manifest")


class EmailInput(AutomationInput):
    """Inputs for sending personalized email."""

    smtp_profile: str = Field(
        "default",
        min_length=1,
        title="SMTP profile",
        description="Saved system SMTP profile",
        json_schema_extra={
            "ui:widget": "profile",
            "ui:setup": "Create an SMTP profile with this command.\nr10n config add-smtp-profile <name>",
        },
    )
    recipients_file: str = Field(
        ...,
        min_length=1,
        description="CSV containing Name and Email columns",
        json_schema_extra={"ui:widget": "file", "ui:extensions": [".csv"]},
    )
    body_file: str = Field(
        ...,
        min_length=1,
        description="Plain-text email body template",
        json_schema_extra={"ui:widget": "file", "ui:extensions": [".txt"]},
    )
    attachments_directory: str = Field(
        "r10n-output/fill-pdfs",
        description="Directory containing PDF attachments. The default can be used without attachments.",
        json_schema_extra={"ui:widget": "directory", "ui:allow_missing_default": True},
    )


class ColorsInput(AutomationInput):
    """Inputs for CSS color conversion."""

    path: str = Field(
        ".",
        description="Directory containing CSS files",
        json_schema_extra={"ui:widget": "directory"},
    )
    file: str | None = Field(
        None,
        description="Optional single CSS file; takes precedence over the directory",
        json_schema_extra={"ui:widget": "file", "ui:extensions": [".css"]},
    )
    dry_run: bool = Field(True, description="Preview changes without writing files")
    create_backups: bool = Field(True, description="Create .bak files before modifying CSS")


class RenameInput(AutomationInput):
    """Inputs for batch file renaming."""

    input_directory: str = Field(
        ...,
        min_length=1,
        description="Directory containing files to rename",
        json_schema_extra={"ui:widget": "directory"},
    )
    pattern: str | None = Field(None, description="Pattern using {name}, {ext}, and {sequence}")
    prefix: str | None = Field(None, description="Text to add before each filename")
    suffix: str | None = Field(None, description="Text to add before each extension")
    replace_from: str | None = Field(None, description="Text to replace")
    replace_to: str | None = Field(None, description="Replacement text")
    add_date: bool = Field(False, description="Add the current date")
    add_sequence: bool = Field(False, description="Add sequence numbers")
    lowercase: bool = Field(False, description="Convert filenames to lowercase")
    uppercase: bool = Field(False, description="Convert filenames to uppercase")
    recursive: bool = Field(False, description="Process nested directories")
    dry_run: bool = Field(True, description="Preview renames without changing files")
    file_pattern: str = Field("*", description="Glob pattern used to select files")


class ValidateCsvInput(AutomationInput):
    """Inputs for CSV validation."""

    input_file: str = Field(
        ...,
        min_length=1,
        description="CSV file to validate",
        json_schema_extra={"ui:widget": "file", "ui:extensions": [".csv"]},
    )
    schema_file: str | None = Field(
        None,
        description="Optional r10n JSON validation schema",
        json_schema_extra={"ui:widget": "file", "ui:extensions": [".json"]},
    )
    strict: bool = Field(False, description="Treat warnings as validation failures")
    trim_whitespace: bool = Field(True, description="Trim values before validating")
    report_file: str | None = Field(
        None,
        description="Optional path for a validation report",
        json_schema_extra={"ui:widget": "save_file"},
    )
    report_format: Literal["text", "json", "html"] = Field(
        "text", description="Validation report format"
    )
    clean_invalid: bool = Field(False, description="Write a cleaned CSV when validation fails")


class VideoInput(AutomationInput):
    """Inputs for turning images and PDF pages into a video."""

    input_directory: str = Field(
        ...,
        min_length=1,
        description="Folder containing images and PDFs",
        json_schema_extra={"ui:widget": "directory"},
    )
    output_file: str = Field(
        "r10n-output/video/asset-video.mp4",
        description="MP4 file to create",
        json_schema_extra={"ui:widget": "save_file"},
    )
    order: str | None = Field(
        None,
        description="Optional order like 'cover.png;brand.pdf:1-3;logo.png'",
    )
    duration: float = Field(0.5, gt=0, le=60, description="Seconds each slide is visible")
    fps: int = Field(30, ge=1, le=60, description="Video frame rate")
    aspect: Literal["9:16", "1:1", "4:5", "16:9"] = Field("16:9", description="Output aspect ratio")
    size: str | None = Field(None, description="Optional WIDTHxHEIGHT override, such as 1920x1080")
    fit: Literal["contain", "cover"] = Field(
        "contain", description="Show the whole asset or crop it to fill the frame"
    )
    background: str = Field("#ffffff", description="Background color for contain mode")
    fade: float = Field(0.0, ge=0, le=5, description="Crossfade seconds between slides")
    crf: int = Field(18, ge=0, le=51, description="H.264 quality; lower is better")
    recursive: bool = Field(False, description="Include images and PDFs in subfolders")


class MarkdownToPdfInput(AutomationInput):
    """Inputs for Markdown-to-PDF conversion."""

    input_path: str = Field(
        ...,
        min_length=1,
        description="Markdown file or directory",
        json_schema_extra={"ui:widget": "path", "ui:extensions": [".md", ".markdown"]},
    )
    output_path: str | None = Field(
        None,
        description="Optional output PDF or directory; generated beside the input by default",
        json_schema_extra={"ui:widget": "save_path"},
    )
    css_file: str | None = Field(
        None,
        description="CSS file with supported typography and color styles",
        json_schema_extra={"ui:widget": "file", "ui:extensions": [".css"]},
    )
    page_size: Literal["A4", "Letter", "Legal"] = Field("A4", description="PDF page size")
    include_toc: bool = Field(False, description="Include a linked table of contents")
    syntax_highlighting: bool = Field(True, description="Highlight fenced code blocks")
    recursive: bool = Field(False, description="Process nested directories")


class SinhalaFontInput(AutomationInput):
    """Inputs for inspecting or converting a legacy Sinhala TrueType font."""

    input_file: str = Field(
        ...,
        min_length=1,
        description="Legacy static TrueType font (.ttf)",
        json_schema_extra={"ui:widget": "file", "ui:extensions": [".ttf"]},
    )
    mapping_file: str | None = Field(
        None,
        min_length=1,
        description="Reviewed JSON mapping and shaping checks",
        json_schema_extra={
            "ui:widget": "file",
            "ui:extensions": [".json"],
            "ui:paired_with": "features_file",
            "ui:setup": "Skip both conversion files to make a specimen and mapping template first.",
        },
    )
    features_file: str | None = Field(
        None,
        min_length=1,
        description="OpenType feature source (.fea), supplied with the mapping",
        json_schema_extra={
            "ui:widget": "file",
            "ui:extensions": [".fea"],
            "ui:paired_with": "mapping_file",
        },
    )
    output_directory: str = Field(
        "r10n-output/sinhala-font",
        min_length=1,
        description="Parent directory for the specimen or Unicode font artifacts",
        json_schema_extra={"ui:widget": "save_directory"},
    )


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


def normalize_result(result: Any) -> dict[str, Any]:
    """Convert automation return values to a JSON-safe dictionary.

    Args:
        result: Automation result object.

    Returns:
        JSON-compatible result dictionary.
    """
    if isinstance(result, BaseModel):
        return result.model_dump(mode="json")
    if is_dataclass(result) and not isinstance(result, type):
        return asdict(result)
    if isinstance(result, dict):
        return result
    return {"result": result}


def _run_contacts(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    from r10n_backend.automations.utilities.generate_contacts import generate_vcf_from_file

    values = ContactsInput.model_validate(inputs)
    emit("progress", {"current": 0, "total": 1, "message": "Generating VCF contacts"})
    result = generate_vcf_from_file(values.input_file, values.output_file, values.prefix)
    emit("progress", {"current": 1, "total": 1, "message": "Contacts generated"})
    result["success"] = result.get("invalid", 0) == 0
    if not result["success"]:
        result["status"] = "partial"
    return result


def _profile_name(requested: str, active: str | None) -> str:
    return active if requested == "default" and active else requested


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
        name = _profile_name(requested, settings.active_pdf_profile)
        pdf_profile = settings.pdf_profiles.get(name)
        if pdf_profile is None:
            return "Create a PDF template profile with r10n configure."
        if not Path(pdf_profile.template_pdf).is_file():
            return "The profile's template PDF is missing.\nr10n configure --name <profile>"
    elif automation_id == "email":
        from r10n_backend.secrets import get_secret

        name = _profile_name(requested, settings.active_smtp_profile)
        if name not in settings.smtp_profiles:
            return "Create an SMTP profile with r10n config add-smtp-profile <name>."
        try:
            if get_secret(name) is None:
                return "SMTP password missing.\nr10n config set-secret <profile>"
        except Exception:
            return "Cannot read the SMTP password. Check the OS credential store."
    return ""


def _run_fill_pdfs(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    from r10n_backend.automations.documents.fill_pdfs import fill_certificates_from_config
    from r10n_backend.settings import load_settings

    values = FillPdfsInput.model_validate(inputs)
    preferences = load_settings()
    profile_name = _profile_name(values.config_profile, preferences.active_pdf_profile)
    profile = preferences.pdf_profiles.get(profile_name)
    if profile is None:
        raise ValueError(
            f"PDF profile {profile_name!r} was not found; configure it with `r10n configure`"
        )
    config = profile.model_dump(mode="json")
    emit("log", {"message": "Loading PDF configuration and recipient data"})

    def progress(current: int, total: int) -> None:
        emit("progress", {"current": current, "total": total, "message": "Generating PDFs"})

    result = fill_certificates_from_config(
        values.recipients_file, config, progress_callback=progress
    )
    result["success"] = result.get("failed", 0) == 0 and result.get("total", 0) > 0
    if not result["success"]:
        result["status"] = "partial" if result.get("generated", 0) else "failed"
    return result


def _run_images(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    from r10n_backend.automations.design.optimize_images import optimize_images

    values = ImagesInput.model_validate(inputs)
    emit("log", {"message": "Optimizing images"})

    def progress(current: int, total: int) -> None:
        emit("progress", {"current": current, "total": total, "message": "Optimizing images"})

    result = optimize_images(
        input_dir=values.input_directory,
        output_dir=values.output_directory,
        quality=values.quality,
        max_size_mb=values.max_size_mb,
        prefix=values.prefix,
        preserve_filename=values.preserve_filenames,
        progress_callback=progress,
    )
    result["success"] = not result.get("error") and result.get("failed", 0) == 0
    if not result["success"]:
        result["status"] = "partial" if result.get("processed", 0) else "failed"
    return result


def _run_website_images(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    from r10n_backend.automations.design.download_website_images import download_website_images

    values = WebsiteImagesInput.model_validate(inputs)
    emit("log", {"message": f"Crawling {values.url}"})

    def progress(stage: str, current: int, total: int | None, message: str) -> None:
        emit(
            "progress",
            {
                "stage": stage,
                "current": current,
                "total": total,
                "message": message,
            },
        )

    result = download_website_images(
        url=values.url,
        output_dir=values.output_directory,
        output_format=values.output_format,
        quality=values.quality,
        timeout=values.timeout,
        max_pages=None if values.max_pages == 0 else values.max_pages,
        progress_callback=progress,
    )
    failed_pages = sum(not page.get("success", False) for page in result["pages"])
    failed_images = result["failed"]
    result["success"] = not failed_pages and not failed_images
    if not result["success"]:
        completed_work = result["downloaded"] > 0 or (
            failed_pages > 0 and result["pages_scanned"] > 0
        )
        result["status"] = "partial" if completed_work else "failed"
    return result


def _run_logos(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    from r10n_backend.automations.design.download_logos import download_logos, parse_logo_names

    values = LogosInput.model_validate(inputs)
    names = parse_logo_names(values.names)
    processed = 0

    def on_progress(item: dict[str, Any]) -> None:
        nonlocal processed
        processed += 1
        emit(
            "progress",
            {
                "current": processed,
                "total": len(names),
                "message": f"Processed logo {processed} of {len(names)}",
            },
        )
        emit("log", {"message": f"Processed {item.get('company_name', 'logo')}"})

    result = download_logos(
        names=names,
        output_dir=values.output_directory,
        timeout=values.timeout,
        max_candidates=values.max_candidates,
        overwrite=values.overwrite,
        write_manifest=values.write_manifest,
        progress_callback=on_progress,
    )
    if not result["success"]:
        result["status"] = "partial" if result["downloaded"] or result["skipped"] else "failed"
    return result


def _run_email(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    from r10n_backend.automations.network.send_same_email import send_from_profile
    from r10n_backend.secrets import get_secret
    from r10n_backend.settings import load_settings

    values = EmailInput.model_validate(inputs)
    preferences = load_settings()
    profile_name = _profile_name(values.smtp_profile, preferences.active_smtp_profile)
    profile = preferences.smtp_profiles.get(profile_name)
    if profile is None:
        raise ValueError(
            f"SMTP profile {profile_name!r} was not found; configure one with `r10n config add-smtp-profile`"
        )
    password = get_secret(profile_name)
    if password is None:
        raise ValueError(
            f"No secure credential is saved for {profile_name!r}; enter it with `r10n config set-secret {profile_name}`"
        )
    emit("log", {"message": "Connecting to the configured SMTP server"})
    result = send_from_profile(
        email_list_file=values.recipients_file,
        body_file=values.body_file,
        profile=profile.model_dump(mode="json"),
        password=password,
        certificates_dir=values.attachments_directory,
        progress_callback=lambda current, total: emit(
            "progress",
            {
                "current": current,
                "total": total,
                "message": "Sending personalized email",
            },
        ),
    )
    total, sent, failed = (
        result.get("total", 0),
        result.get("sent", 0),
        result.get("failed", 0),
    )
    result["success"] = total > 0 and sent == total and failed == 0
    if not result["success"]:
        result["status"] = "partial" if sent else "failed"
    return result


def _run_colors(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    from r10n_backend.automations.design.convert_colors import convert_colors

    values = ColorsInput.model_validate(inputs)
    emit("log", {"message": "Scanning CSS color values"})
    result = convert_colors(
        path=values.path,
        file=values.file,
        dry_run=values.dry_run,
        no_backup=not values.create_backups,
    )
    failed = sum("error" in item for item in result["files"])
    result["success"] = failed == 0
    if failed:
        result["status"] = "partial" if failed < len(result["files"]) else "failed"
    return result


def _run_rename(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    from r10n_backend.automations.utilities.rename_files import rename_files

    values = RenameInput.model_validate(inputs)
    emit("log", {"message": "Previewing renames" if values.dry_run else "Renaming files"})
    result = rename_files(
        input_directory=values.input_directory,
        pattern=values.pattern,
        prefix=values.prefix,
        suffix=values.suffix,
        replace_from=values.replace_from,
        replace_to=values.replace_to,
        add_date=values.add_date,
        add_sequence=values.add_sequence,
        lowercase=values.lowercase,
        uppercase=values.uppercase,
        recursive=values.recursive,
        dry_run=values.dry_run,
        file_pattern=values.file_pattern,
    )
    normalized = normalize_result(result)
    if not result.success:
        normalized["status"] = "partial" if result.renamed else "failed"
    return normalized


def _run_validate(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    from r10n_backend.automations.utilities.validate_csv import (
        clean_csv,
        generate_report,
        validate_csv,
    )

    values = ValidateCsvInput.model_validate(inputs)
    emit("log", {"message": "Validating CSV rows"})
    result = validate_csv(
        input_file=values.input_file,
        schema_file=values.schema_file,
        strict_mode=values.strict,
        trim_whitespace=values.trim_whitespace,
    )
    normalized = normalize_result(result)
    if values.report_file:
        generate_report(result, values.report_file, values.report_format)
        normalized["report_file"] = values.report_file
    if values.clean_invalid and not result.is_valid:
        cleaned_path = str(Path(values.input_file).with_suffix(".cleaned.csv"))
        clean_csv(values.input_file, cleaned_path, trim_whitespace=True)
        normalized["cleaned_file"] = cleaned_path
    normalized["success"] = result.is_valid
    if not result.is_valid:
        normalized["status"] = "invalid"
    return normalized


def _run_markdown_to_pdf(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    from r10n_backend.automations.documents.markdown_to_pdf import (
        convert_directory,
        convert_markdown_to_pdf,
    )

    values = MarkdownToPdfInput.model_validate(inputs)
    source = Path(values.input_path)
    emit("log", {"message": "Converting Markdown to PDF"})
    if source.is_dir():
        result = convert_directory(
            input_dir=values.input_path,
            output_dir=values.output_path,
            recursive=values.recursive,
            css_file=values.css_file,
            page_size=values.page_size,
            include_toc=values.include_toc,
            syntax_highlighting=values.syntax_highlighting,
        )
        result["success"] = result.get("failed", 0) == 0
        if not result["success"]:
            result["status"] = "partial" if result.get("converted", 0) else "failed"
        return result
    return convert_markdown_to_pdf(
        input_path=values.input_path,
        output_path=values.output_path,
        css_file=values.css_file,
        page_size=values.page_size,
        include_toc=values.include_toc,
        syntax_highlighting=values.syntax_highlighting,
    )


def _run_video(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    from r10n_backend.automations.design.asset_video import create_asset_video

    values = VideoInput.model_validate(inputs)
    emit("log", {"message": "Discovering images and PDFs"})

    def on_progress(event: dict[str, Any]) -> None:
        if event.get("stage") == "slide":
            emit(
                "progress",
                {
                    "current": event.get("current", 0),
                    "total": event.get("total", 1),
                    "message": event.get("message", "Rendering slides"),
                },
            )

    result = create_asset_video(
        input_dir=values.input_directory,
        output_file=values.output_file,
        order=values.order,
        duration=values.duration,
        fps=values.fps,
        aspect=values.aspect,
        size=values.size,
        fit=values.fit,
        background=values.background,
        fade=values.fade,
        crf=values.crf,
        recursive=values.recursive,
        progress_callback=on_progress,
    )
    result["status"] = "complete"
    return result


def _run_sinhala_font(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    from r10n_backend.automations.design.sinhala_font import process_sinhala_font

    values = SinhalaFontInput.model_validate(inputs)

    def progress(current: int, total: int, message: str) -> None:
        emit("progress", {"current": current, "total": total, "message": message})

    return process_sinhala_font(
        values.input_file,
        values.output_directory,
        values.mapping_file,
        values.features_file,
        progress,
    )


AUTOMATIONS = (
    AutomationSpec(
        id="contacts",
        title="Generate contacts",
        description="Create a VCF contact list from phone numbers.",
        category="People",
        roles=("operations", "sales", "events"),
        input_model=ContactsInput,
        executor=_run_contacts,
        artifact_fields=(("output_file",),),
    ),
    AutomationSpec(
        id="fill-pdfs",
        title="Fill PDF templates",
        description="Generate personalized PDFs from structured recipient data.",
        category="Documents",
        roles=("operations", "people", "events"),
        input_model=FillPdfsInput,
        executor=_run_fill_pdfs,
        artifact_fields=(("output_directory",),),
    ),
    AutomationSpec(
        id="images",
        title="Optimize images",
        description="Compress and convert batches of images to WebP.",
        category="Media",
        roles=("marketing", "design", "web"),
        input_model=ImagesInput,
        executor=_run_images,
        artifact_fields=(("files", "*", "output_file"),),
    ),
    AutomationSpec(
        id="website-images",
        title="Download website images",
        description="Crawl a website and save converted image assets by page.",
        category="Media",
        roles=("marketing", "design", "web"),
        input_model=WebsiteImagesInput,
        executor=_run_website_images,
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
        category="Media",
        roles=("marketing", "design", "sales"),
        input_model=LogosInput,
        executor=_run_logos,
        artifact_fields=(("output_directory",), ("logos", "*", "output_file"), ("manifest_file",)),
    ),
    AutomationSpec(
        id="email",
        title="Send personalized email",
        description="Send personalized messages with matching PDF attachments.",
        category="Communication",
        roles=("operations", "people", "events", "sales"),
        input_model=EmailInput,
        executor=_run_email,
        confirmation="This automation sends real email to every valid recipient.",
    ),
    AutomationSpec(
        id="colors",
        title="Convert CSS colors",
        description="Convert legacy CSS color values to OKLCH.",
        category="Web",
        roles=("design", "web"),
        input_model=ColorsInput,
        executor=_run_colors,
        confirmation="Disable dry run only when you are ready to modify CSS files.",
    ),
    AutomationSpec(
        id="rename",
        title="Batch rename files",
        description="Preview or apply consistent filename transformations.",
        category="Files",
        roles=("operations", "marketing", "design"),
        input_model=RenameInput,
        executor=_run_rename,
        confirmation="Disable dry run only when you are ready to rename files.",
    ),
    AutomationSpec(
        id="validate",
        title="Validate CSV data",
        description="Validate CSV rows against an optional reusable schema.",
        category="Data",
        roles=("operations", "finance", "people"),
        input_model=ValidateCsvInput,
        executor=_run_validate,
        artifact_fields=(("report_file",), ("cleaned_file",)),
    ),
    AutomationSpec(
        id="md2pdf",
        title="Convert Markdown to PDF",
        description="Turn Markdown files or directories into styled PDFs.",
        category="Documents",
        roles=("operations", "marketing", "documentation"),
        input_model=MarkdownToPdfInput,
        executor=_run_markdown_to_pdf,
        artifact_fields=(("output_path",), ("files", "*", "output")),
    ),
    AutomationSpec(
        id="video",
        title="Create asset video",
        description="Turn images and PDF pages into a short MP4.",
        category="Media",
        roles=("marketing", "design", "social"),
        input_model=VideoInput,
        executor=_run_video,
        artifact_fields=(("output_file",),),
    ),
    AutomationSpec(
        id="sinhala-font",
        title="Convert legacy Sinhala fonts",
        description="Inspect legacy glyphs and build a Unicode TrueType font and WOFF2 webfont.",
        category="Web",
        roles=("design", "web"),
        input_model=SinhalaFontInput,
        executor=_run_sinhala_font,
        artifact_fields=(("files", "*"),),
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
