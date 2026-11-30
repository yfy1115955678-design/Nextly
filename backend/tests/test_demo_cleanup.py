from datetime import datetime, timezone
from uuid import uuid4

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.app_setting import AppSetting
from app.models.file_asset import FileAsset
from app.models.product import ProductAsset, ProductConcept, ProductVariant, VariantVersion
from app.models.project import Project
from app.services import demo_cleanup_service as cleanup


def _project(name: str) -> Project:
    now = datetime.now(timezone.utc)
    return Project(
        id=str(uuid4()),
        name=name,
        category=None,
        target_market=None,
        description="",
        status="active",
        created_at=now,
        updated_at=now,
    )


def _file(project_id: str, relative_path: str) -> FileAsset:
    return FileAsset(
        id=str(uuid4()),
        project_id=project_id,
        original_name="demo.csv",
        stored_rel_path=relative_path,
        mime_type="text/csv",
        extension=".csv",
        size_bytes=12,
        sha256=None,
        file_kind="research_data",
        created_at=datetime.now(timezone.utc),
    )


def _add_version(db, project_id: str) -> VariantVersion:
    concept = ProductConcept(
        id=str(uuid4()),
        project_id=project_id,
        name="Demo concept",
    )
    variant = ProductVariant(
        id=str(uuid4()),
        concept_id=concept.id,
        name="Variant A",
    )
    version = VariantVersion(
        id=str(uuid4()),
        variant_id=variant.id,
        version_number=1,
        status="draft",
        change_summary="Initial",
    )
    db.add_all([concept, variant, version])
    db.flush()
    return version


def test_cleanup_defaults_to_dry_run_and_preserves_schema_and_data():
    with SessionLocal() as db:
        target = _project("AquaPure S1")
        other = _project("WATERELF 2027")
        db.add_all([target, other])
        db.flush()
        _add_version(db, target.id)
        db.commit()
        target_id = target.id
        other_id = other.id

    result = cleanup.clean_aquapure_project()

    assert result["status"] == "dry_run"
    assert result["counts"]["concepts"] == 1
    assert result["counts"]["variants"] == 1
    assert result["counts"]["versions"] == 1

    with SessionLocal() as db:
        assert db.get(Project, target_id) is not None
        assert db.get(Project, other_id) is not None


def test_cleanup_deletes_only_exact_aquapure_project_and_its_files(monkeypatch):
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    with SessionLocal() as db:
        target = _project("AquaPure S1")
        other = _project("WATERELF 2027")
        db.add_all([target, other])
        db.flush()
        _add_version(db, target.id)
        relative_path = f"projects/{target.id}/inbox/demo.csv"
        physical_file = settings.storage_dir / relative_path
        physical_file.parent.mkdir(parents=True, exist_ok=True)
        physical_file.write_text("source,value", encoding="utf-8")
        file_record = _file(target.id, relative_path)
        db.add(file_record)
        db.commit()
        target_id = target.id
        other_id = other.id
        file_id = file_record.id

    monkeypatch.setattr(cleanup, "create_backup", lambda: {"file_name": "safety-backup.zip"})

    result = cleanup.clean_aquapure_project(
        apply=True,
        confirm_project_name="AquaPure S1",
    )

    assert result["status"] == "deleted"
    assert result["backup"]["file_name"] == "safety-backup.zip"
    assert result["deleted_record_counts"]["concepts"] == 1
    assert result["deleted_file_records"] == 1
    assert result["deleted_physical_files"] == 1
    assert not physical_file.exists()

    with SessionLocal() as db:
        assert db.get(Project, target_id) is None
        assert db.get(Project, other_id) is not None
        assert db.get(FileAsset, file_id) is None


def test_cleanup_retains_file_referenced_by_another_project(monkeypatch):
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    with SessionLocal() as db:
        target = _project("AquaPure S1")
        other = _project("WATERELF 2027")
        db.add_all([target, other])
        db.flush()
        other_version = _add_version(db, other.id)
        relative_path = f"projects/{target.id}/inbox/shared.png"
        physical_file = settings.storage_dir / relative_path
        physical_file.parent.mkdir(parents=True, exist_ok=True)
        physical_file.write_bytes(b"shared asset")
        file_record = _file(target.id, relative_path)
        db.add(file_record)
        db.flush()
        asset = ProductAsset(
            id=str(uuid4()),
            version_id=other_version.id,
            file_id=file_record.id,
            asset_role="reference",
            caption="Shared by another project",
            sort_order=0,
        )
        db.add(asset)
        db.commit()
        target_id = target.id
        other_id = other.id
        file_id = file_record.id
        asset_id = asset.id

    monkeypatch.setattr(cleanup, "create_backup", lambda: {"file_name": "safety-backup.zip"})

    result = cleanup.clean_aquapure_project(
        apply=True,
        confirm_project_name="AquaPure S1",
    )

    assert result["status"] == "deleted"
    assert result["retained_shared_file_records"] == 1
    assert result["deleted_physical_files"] == 0
    assert physical_file.exists()

    with SessionLocal() as db:
        assert db.get(Project, target_id) is None
        assert db.get(Project, other_id) is not None
        retained_file = db.get(FileAsset, file_id)
        assert retained_file is not None
        assert retained_file.project_id is None
        assert db.get(ProductAsset, asset_id) is not None


def test_cleanup_requires_explicit_confirmation():
    with SessionLocal() as db:
        target = _project("AquaPure S1")
        db.add(target)
        db.commit()
        target_id = target.id

    try:
        cleanup.clean_aquapure_project(apply=True, confirm_project_name=None)
        assert False, "Expected explicit confirmation to be required"
    except cleanup.DemoCleanupError as exc:
        assert "confirm-project-name" in str(exc)

    with SessionLocal() as db:
        assert db.get(Project, target_id) is not None


def test_cleanup_does_not_delete_when_exact_project_is_missing():
    result = cleanup.clean_aquapure_project(apply=True, confirm_project_name="AquaPure S1")
    assert result["status"] == "not_found"

def test_cleanup_removes_only_aquapure_specific_app_settings_when_project_is_absent(monkeypatch):
    setting = AppSetting(
        setting_key="aquapure.demo",
        value_json='{"scenario":"AquaPure S1"}',
        updated_at=datetime.now(timezone.utc),
    )
    with SessionLocal() as db:
        db.add(setting)
        db.commit()

    monkeypatch.setattr(cleanup, "create_backup", lambda: {"file_name": "safety-backup.zip"})

    result = cleanup.clean_aquapure_project(
        apply=True,
        confirm_project_name="AquaPure S1",
    )

    assert result["status"] == "deleted"
    assert result["deleted_app_settings"] == ["aquapure.demo"]

    with SessionLocal() as db:
        assert db.get(AppSetting, "aquapure.demo") is None
