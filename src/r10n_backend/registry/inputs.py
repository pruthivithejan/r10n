"""Validated Pydantic input models for every registered r10n automation."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AutomationInput(BaseModel):
    """Base model for automation inputs."""

    model_config = ConfigDict(extra="forbid")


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
