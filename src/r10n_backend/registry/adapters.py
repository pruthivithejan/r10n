"""Lazy execution adapters connecting validated registry inputs to automations."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from r10n_backend.registry.inputs import (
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

EventCallback = Callable[[str, dict[str, Any]], None]
Executor = Callable[[BaseModel, EventCallback], Any]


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


def resolve_profile_name(requested: str, active: str | None) -> str:
    """Resolve the effective profile name when ``default`` aliases an active profile."""
    return active if requested == "default" and active else requested


def run_images(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    """Execute batch image optimization."""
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


def run_website_images(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    """Execute website image crawling and conversion."""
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


def run_logos(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    """Execute brand logo downloads from SVGL."""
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


def run_colors(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    """Execute CSS color conversion to OKLCH."""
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


def run_video(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    """Execute image and PDF slide-to-MP4 video creation."""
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


def run_sinhala_font(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    """Execute legacy Sinhala font inspection or Unicode conversion."""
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


def run_fill_pdfs(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    """Execute personalized PDF template generation."""
    from r10n_backend.automations.documents.fill_pdfs import fill_certificates_from_config

    values = FillPdfsInput.model_validate(inputs)
    preferences = load_settings()
    profile_name = resolve_profile_name(values.config_profile, preferences.active_pdf_profile)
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


def run_markdown_to_pdf(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    """Execute Markdown-to-PDF conversion for a single file or directory."""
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


def run_email(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    """Execute personalized SMTP email delivery."""
    from r10n_backend.automations.network.send_same_email import send_from_profile
    from r10n_backend.secrets import get_secret

    values = EmailInput.model_validate(inputs)
    preferences = load_settings()
    profile_name = resolve_profile_name(values.smtp_profile, preferences.active_smtp_profile)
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


def run_contacts(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    """Execute VCF contact-card generation."""
    from r10n_backend.automations.utilities.generate_contacts import generate_vcf_from_file

    values = ContactsInput.model_validate(inputs)
    emit("progress", {"current": 0, "total": 1, "message": "Generating VCF contacts"})
    result = generate_vcf_from_file(values.input_file, values.output_file, values.prefix)
    emit("progress", {"current": 1, "total": 1, "message": "Contacts generated"})
    result["success"] = result.get("invalid", 0) == 0
    if not result["success"]:
        result["status"] = "partial"
    return result


def run_rename(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    """Execute batch file renaming."""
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


def run_validate(inputs: BaseModel, emit: EventCallback) -> dict[str, Any]:
    """Execute CSV schema validation and optional cleaning/reporting."""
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
