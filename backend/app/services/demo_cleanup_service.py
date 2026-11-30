from __future__ import annotations

from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.app_setting import AppSetting
from app.models.file_asset import FileAsset
from app.models.product import (
    BomItem,
    BomItemQuote,
    Decision,
    DecisionVersionLink,
    DevelopmentIssue,
    ExperienceFlow,
    ExperienceStep,
    ExperienceStepBomLink,
    ProductAsset,
    ProductConcept,
    ProductDefinition,
    ProductPersona,
    ProductRequirement,
    ProductRisk,
    ProductVariant,
    QualityStandard,
    VariantVersion,
)
from app.models.project import Project, ProjectModuleState
from app.services.backup_service import create_backup


AQUAPURE_PROJECT_NAME = "AquaPure S1"


class DemoCleanupError(RuntimeError):
    pass


def _count(db: Session, model: Any, *criteria: Any) -> int:
    value = db.scalar(select(func.count()).select_from(model).where(*criteria))
    return int(value or 0)


def _project_counts(db: Session, project_id: str) -> dict[str, int]:
    concept_ids = select(ProductConcept.id).where(ProductConcept.project_id == project_id)
    variant_ids = select(ProductVariant.id).where(ProductVariant.concept_id.in_(concept_ids))
    version_ids = select(VariantVersion.id).where(VariantVersion.variant_id.in_(variant_ids))
    flow_ids = select(ExperienceFlow.id).where(ExperienceFlow.version_id.in_(version_ids))
    decision_ids = select(Decision.id).where(Decision.project_id == project_id)

    return {
        "concepts": _count(db, ProductConcept, ProductConcept.project_id == project_id),
        "variants": _count(db, ProductVariant, ProductVariant.concept_id.in_(concept_ids)),
        "versions": _count(db, VariantVersion, VariantVersion.variant_id.in_(variant_ids)),
        "definitions": _count(db, ProductDefinition, ProductDefinition.version_id.in_(version_ids)),
        "personas": _count(db, ProductPersona, ProductPersona.version_id.in_(version_ids)),
        "requirements": _count(db, ProductRequirement, ProductRequirement.version_id.in_(version_ids)),
        "development_issues": _count(db, DevelopmentIssue, DevelopmentIssue.version_id.in_(version_ids)),
        "experience_flows": _count(db, ExperienceFlow, ExperienceFlow.version_id.in_(version_ids)),
        "experience_steps": _count(db, ExperienceStep, ExperienceStep.flow_id.in_(flow_ids)),
        "experience_bom_links": _count(db, ExperienceStepBomLink, ExperienceStepBomLink.version_id.in_(version_ids)),
        "bom_items": _count(db, BomItem, BomItem.version_id.in_(version_ids)),
        "supplier_quotes": _count(db, BomItemQuote, BomItemQuote.version_id.in_(version_ids)),
        "quality_standards": _count(db, QualityStandard, QualityStandard.version_id.in_(version_ids)),
        "risks": _count(db, ProductRisk, ProductRisk.version_id.in_(version_ids)),
        "product_assets": _count(db, ProductAsset, ProductAsset.version_id.in_(version_ids)),
        "decisions": _count(db, Decision, Decision.project_id == project_id),
        "decision_version_links": _count(db, DecisionVersionLink, DecisionVersionLink.decision_id.in_(decision_ids)),
        "module_states": _count(db, ProjectModuleState, ProjectModuleState.project_id == project_id),
        "files": _count(db, FileAsset, FileAsset.project_id == project_id),
    }


def _matching_app_settings(db: Session) -> list[AppSetting]:
    rows = db.scalars(select(AppSetting)).all()
    return [
        row
        for row in rows
        if "aquapure" in row.setting_key.casefold()
        or "aquapure s1" in row.value_json.casefold()
        or "宠物饮水机" in row.value_json
    ]


def inspect_local_data() -> dict[str, Any]:
    if not settings.database_path.is_file():
        return {
            "database_exists": False,
            "database_path": str(settings.database_path),
            "projects": [],
            "matching_app_settings": [],
        }

    with SessionLocal() as db:
        projects = list(db.scalars(select(Project).order_by(Project.created_at.asc())).all())
        project_rows = [
            {
                "id": project.id,
                "name": project.name,
                "status": project.status,
                "counts": _project_counts(db, project.id),
            }
            for project in projects
        ]

        matching_settings = [row.setting_key for row in _matching_app_settings(db)]

    return {
        "database_exists": True,
        "database_path": str(settings.database_path),
        "projects": project_rows,
        "matching_app_settings": matching_settings,
    }


def _external_file_references(
    db: Session,
    project_id: str,
    file_ids: list[str],
) -> set[str]:
    if not file_ids:
        return set()

    asset_refs = db.scalars(
        select(ProductAsset.file_id)
        .join(VariantVersion, ProductAsset.version_id == VariantVersion.id)
        .join(ProductVariant, VariantVersion.variant_id == ProductVariant.id)
        .join(ProductConcept, ProductVariant.concept_id == ProductConcept.id)
        .where(
            ProductAsset.file_id.in_(file_ids),
            ProductConcept.project_id != project_id,
        )
    ).all()

    quote_refs = db.scalars(
        select(BomItemQuote.source_file_id)
        .join(VariantVersion, BomItemQuote.version_id == VariantVersion.id)
        .join(ProductVariant, VariantVersion.variant_id == ProductVariant.id)
        .join(ProductConcept, ProductVariant.concept_id == ProductConcept.id)
        .where(
            BomItemQuote.source_file_id.in_(file_ids),
            ProductConcept.project_id != project_id,
        )
    ).all()

    return {file_id for file_id in [*asset_refs, *quote_refs] if file_id}


def _safe_storage_file(relative_path: str) -> Path | None:
    relative = Path(relative_path)
    if relative.is_absolute():
        return None

    candidate = settings.storage_dir / relative
    try:
        if candidate.is_symlink():
            return None
        storage_root = settings.storage_dir.resolve()
        resolved = candidate.resolve()
        resolved.relative_to(storage_root)
    except (OSError, RuntimeError, ValueError):
        return None

    return candidate


def clean_aquapure_project(
    *,
    apply: bool = False,
    confirm_project_name: str | None = None,
) -> dict[str, Any]:
    if not settings.database_path.is_file():
        raise DemoCleanupError(f"Nextly database not found: {settings.database_path}")

    with SessionLocal() as db:
        matches = list(
            db.scalars(
                select(Project).where(
                    func.lower(func.trim(Project.name)) == AQUAPURE_PROJECT_NAME.casefold()
                )
            ).all()
        )
        matching_settings = _matching_app_settings(db)

        if len(matches) > 1:
            return {
                "status": "ambiguous",
                "project_name": AQUAPURE_PROJECT_NAME,
                "project_ids": [project.id for project in matches],
                "matching_app_settings": [row.setting_key for row in matching_settings],
                "message": "Multiple projects share the exact name. No data was changed; inspect and resolve the duplicates manually.",
            }

        project_id = matches[0].id if matches else None
        project_name = matches[0].name if matches else None
        counts = _project_counts(db, project_id) if project_id else {}

        if not project_id and not matching_settings:
            return {
                "status": "not_found",
                "project_name": AQUAPURE_PROJECT_NAME,
                "message": "No exact AquaPure S1 project or AquaPure-specific app setting was found. No database rows were changed.",
            }

        if not apply:
            return {
                "status": "dry_run",
                "project_id": project_id,
                "project_name": project_name or AQUAPURE_PROJECT_NAME,
                "counts": counts,
                "app_settings_to_remove": [row.setting_key for row in matching_settings],
                "message": "Dry run only. No database rows or files were changed.",
            }

        if confirm_project_name != AQUAPURE_PROJECT_NAME:
            raise DemoCleanupError(
                'Deletion requires --confirm-project-name "AquaPure S1".'
            )

    # The safety backup is completed before opening the write transaction.
    backup = create_backup()

    file_records: list[FileAsset] = []
    deletable_files: list[FileAsset] = []
    paths_to_remove: list[str] = []
    retained_shared_files = 0

    with SessionLocal() as db:
        project = db.get(Project, project_id) if project_id else None
        if project_id and (
            project is None
            or project.name.strip().casefold() != AQUAPURE_PROJECT_NAME.casefold()
        ):
            raise DemoCleanupError("The target project changed after inspection. No data was deleted.")

        matching_settings = _matching_app_settings(db)
        if project:
            file_records = list(
                db.scalars(select(FileAsset).where(FileAsset.project_id == project_id)).all()
            )
            file_ids = [record.id for record in file_records]
            externally_referenced = _external_file_references(db, project_id, file_ids)
            deletable_files = [
                record for record in file_records if record.id not in externally_referenced
            ]
            retained_shared_files = len(file_records) - len(deletable_files)
            paths_to_remove = [record.stored_rel_path for record in deletable_files]

        try:
            if project:
                db.delete(project)
                db.flush()

            # FileAsset.project_id uses ON DELETE SET NULL. Delete only files
            # that are not referenced by product assets or quotes in other projects.
            for record in deletable_files:
                db.delete(record)

            for setting in matching_settings:
                db.delete(setting)

            db.commit()
        except Exception:
            db.rollback()
            raise

    removed_files = 0
    retained_paths = []
    for relative_path in paths_to_remove:
        path = _safe_storage_file(relative_path)
        if path is None:
            retained_paths.append(relative_path)
            continue
        try:
            if path.is_file():
                path.unlink()
                removed_files += 1
        except OSError:
            retained_paths.append(relative_path)

    return {
        "status": "deleted",
        "project_id": project_id,
        "project_name": project_name or AQUAPURE_PROJECT_NAME,
        "deleted_record_counts": counts,
        "deleted_app_settings": [row.setting_key for row in matching_settings],
        "backup": backup,
        "deleted_file_records": len(deletable_files),
        "retained_shared_file_records": retained_shared_files,
        "deleted_physical_files": removed_files,
        "files_requiring_manual_review": retained_paths,
        "message": "AquaPure-specific local business data was deleted. Database schema and migrations were not changed.",
    }
