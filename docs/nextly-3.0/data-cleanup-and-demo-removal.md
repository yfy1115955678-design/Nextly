# Nextly 3.0 · AquaPure Demo Removal and Data Cleanup

## Scope

This change removes the AquaPure S1 pet water fountain demo from the running Nextly application and provides a guarded, local-only cleanup command for a manually created SQLite project with the exact name **AquaPure S1**.

It does not remove or recreate database tables, migrations, indexes, constraints, generic product-development APIs, or unrelated user projects.

## Frontend removal

Removed demo-only modules:
- \`webapp/frontend/src/pages/OverviewPage.tsx\`
- \`OpportunityPage.tsx\`
- \`ResearchPage.tsx\`
- \`ProductPage.tsx\`
- \`FeasibilityPage.tsx\`
- \`ReviewPage.tsx\`
- \`TracePage.tsx\`
- \`webapp/frontend/src/components/AssistantPanel.tsx\`
- \`webapp/frontend/src/lib/projectState.tsx\`

The real application now:
- Starts at \`/projects\`.
- Redirects unknown and legacy demo routes to \`/projects\`.
- Uses a local workspace shell with only Project Library and Data & Backups navigation.
- Does not render simulated development-stage dots, Demo reset, AquaPure project context, or a mock AI assistant.
- Removes only the legacy \`nextly-demo-project-state-v1\` localStorage key on startup.
- Uses generic new-project placeholders.

\`PagePrimitives.tsx\` no longer depends on the deleted demo ProjectProvider or exports the demo-only WorkflowStrip / openAssistant helpers.

## Database finding

The audited repository contains Alembic migrations for schema creation and no SQLite seed routine that automatically inserts an AquaPure project. The former AquaPure workflow was hardcoded into frontend pages and the browser localStorage demo state.

A user may still have manually created a project with that name in their own local SQLite database. The repository cannot inspect that machine's data remotely; the local inspection command is the source of truth.

## Local inspection

Stop the Nextly backend before running maintenance commands. The CLI acquires the application's cross-platform instance lock to prevent concurrent database access.

Run:

\`\`\`powershell
npm run db:inspect-data
\`\`\`

This is read-only. It prints:
- The active SQLite database path;
- Every local project name, ID, status and dependent-record counts;
- App-setting keys whose key/value explicitly contains AquaPure-specific content.

Then preview the exact AquaPure project:

\`\`\`powershell
npm run db:clean-aquapure
\`\`\`

This is also read-only.

## Guarded cleanup

Only the exact normalized project name **AquaPure S1** is eligible. The operation requires both:

\`\`\`powershell
npm run db:clean-aquapure -- --apply --confirm-project-name "AquaPure S1"
\`\`\`

Before mutation:
1. The CLI holds the local instance lock.
2. A full backup of SQLite and the storage directory is created.
3. The target project is re-read and its name is checked again.

Within one database transaction:
- The exact AquaPure project is deleted.
- Project-owned concepts, variants, versions, definitions, personas, requirements, issues, experience flows and steps, BOM rows and quotes, quality standards, risks, decisions, decision-version links, product assets and module states are removed through existing foreign-key cascades.
- Project file metadata is removed only when no other project's ProductAsset or supplier quote references that file.
- Files referenced by another project are retained and detached from the deleted project.
- AquaPure-specific AppSetting rows are deleted.
- No schema or migration is changed.

After commit, only safe, project-owned stored file paths are removed. Symlinks, paths outside the storage root and paths that cannot be safely resolved are retained and reported for manual review.

If there are duplicate exact-name projects, the command refuses to delete and reports their IDs. If no matching project or AquaPure-specific setting exists, no data is deleted. A dry run is the default; \`--apply\` and the exact confirmation phrase are required.

## Verification

Automated tests cover:
- Default dry-run leaves all records untouched;
- Exact AquaPure project deletion preserves unrelated projects;
- Owned physical files are removed after backup;
- A file referenced by another project is retained and detached;
- Explicit confirmation is required;
- Missing AquaPure project is a no-op;
- AquaPure-specific app settings can be removed without a project row.

CI run:
https://github.com/yfy1115955678-design/Nextly/actions/runs/46392275241

Both backend tests and frontend production build passed.

## Remaining local acceptance

The user's Windows database has not been accessed by GitHub. After downloading this branch and installing the backend package, run \`db:inspect-data\` and share its output before applying deletion. This confirms the actual database path and whether any AquaPure project record exists.
