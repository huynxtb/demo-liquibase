# Demo DB Migration (Liquibase)

Liquibase migrations for the demo Order Service database on SQL Server 2022.
GitHub Actions deploys from hosted runners, so each target SQL Server must be
reachable from GitHub-hosted runners or the workflow must use a self-hosted
runner inside its network.

**Branch = environment.** Pushing to `dev`, `uat`, or `main` deploys to that
branch's database. Promotion remains `dev -> uat -> main`.

| Branch | GitHub Environment | SQL Server database |
|---|---|---|
| `dev` | `dev` | `demoDev` |
| `uat` | `uat` | `demoUat` |
| `main` | `prd` | `demoProd` |

## Repository layout

```text
.
├── schema-changes/                 # release SQL for tables, columns, indexes, FKs, data
│   └── release-1.0.0/
├── schema-changelogs/              # one YAML changelog per schema release
├── database-objects/               # canonical procedure/function/view SQL
├── database-object-changelogs/     # runOnChange YAML per object
├── changelog.yaml                  # master; includes schema releases before objects
├── docker-compose.yml              # local SQL Server 2022
└── .github/workflows/
```

`schema-changes/` holds append-only SQL migrations for schema and data changes.
Its matching Liquibase YAML lives in `schema-changelogs/`; the root
`changelog.yaml` is the sole entry point and explicitly lists release YAML files
in dependency order. Keep procedure, function, and view definitions canonical
under `database-objects/`. Their YAML changelogs are included after all schema
releases.

Each SQL Server environment is a separate database selected by the JDBC URL.
Create the databases and migration logins through infrastructure. This repo
does not create production databases or configure SQL Server.

## SQL Server connection and JDBC driver

The workflows use Liquibase 4.33.0, Java 17, and SQL Server 2022 for PR checks.
Liquibase 4.33 includes the Microsoft SQL Server JDBC driver.

Set these GitHub Environment values for `dev`, `uat`, and `prd`:

| Kind | Name | Example |
|---|---|---|
| variable | `LIQUIBASE_COMMAND_URL` | `jdbc:sqlserver://db.example.com:1433;databaseName=demoDev;encrypt=true;trustServerCertificate=false;` |
| variable | `LIQUIBASE_COMMAND_USERNAME` | migration login |
| secret | `LIQUIBASE_COMMAND_PASSWORD` | migration password |

Use `databaseName=demoUat` or `databaseName=demoProd` in the other environments.
The migration login needs permission to create/alter schema objects, procedures,
functions, and views. Keep TLS certificate validation enabled for shared and
production databases.

`changelog.yaml` remains the configured Liquibase master file. Credentials are
read from `LIQUIBASE_COMMAND_*` environment variables; no shared credentials
belong in this repository.

## Local development

Set a strong local password that satisfies SQL Server's password policy, then
start SQL Server 2022 and create the local `demo` database:

```powershell
$env:MSSQL_SA_PASSWORD = 'Local_StrongPass1!'
docker compose up -d --wait
docker exec demo-liquibase-sqlserver /opt/mssql-tools18/bin/sqlcmd `
  -S localhost -U sa -P $env:MSSQL_SA_PASSWORD -C -Q 'CREATE DATABASE demo'
$env:LIQUIBASE_COMMAND_URL = 'jdbc:sqlserver://localhost:1433;databaseName=demo;encrypt=true;trustServerCertificate=true;'
$env:LIQUIBASE_COMMAND_USERNAME = 'sa'
$env:LIQUIBASE_COMMAND_PASSWORD = $env:MSSQL_SA_PASSWORD
liquibase validate
liquibase status --verbose
liquibase update
liquibase history
```

Local `trustServerCertificate=true` is for the container's self-signed
certificate only. Do not copy it into production environment URLs.

## Add a schema release

1. Add immutable SQL under `schema-changes/release-1.1.0/`, for example
   `0001_add_customer_email_index.sql` and `rollback.sql`.
2. Add `schema-changelogs/release-1.1.0.yaml`:

   ```yaml
   databaseChangeLog:
     - changeSet:
         id: release-1.1.0
         author: demo
         changes:
           - tagDatabase:
               tag: release-1.1.0
           - sqlFile:
               path: ../schema-changes/release-1.1.0/0001_add_customer_email_index.sql
               relativeToChangelogFile: true
               dbms: mssql
               splitStatements: true
         rollback:
           - sqlFile:
               path: ../schema-changes/release-1.1.0/rollback.sql
               relativeToChangelogFile: true
               dbms: mssql
               splitStatements: true
   ```

3. Add an explicit include for that YAML in `changelog.yaml` after its
   prerequisite releases and before object changelogs.
4. Do not edit a changeset after it has been applied to a shared environment;
   add a new release and coordinate dependent object changes in the same PR.

Schema, index, and foreign key changes belong in release-based changelogs.
Use SQL Server T-SQL in `.sql` files. Never put SQLCMD `GO` batch separators
inside Liquibase SQL files.

## Add or update database objects

The sample procedure lists customers from the migration-created table:
`database-objects/procedures/sp_get_customers.sql`, managed by
`database-object-changelogs/procedures/sp_get_customers.yaml`.

Use one canonical definition and one `runOnChange` changeset per database
object. SQL Server supports `CREATE OR ALTER` for procedures, functions, and
views. Send each definition as one statement with `splitStatements: false`; do
not add `GO`.

To change an object, edit only its canonical `.sql` file. Liquibase
`runOnChange` reruns that object's changeset when the checksum changes and leaves
unchanged objects alone. To recover, restore the prior SQL from Git and deploy
normally; this is a forward deployment, not historical object rollback.

## CI/CD and rollback

PR checks use a disposable SQL Server 2022 container and run Liquibase
`validate`, `update`, rollback to the baseline, and `update` again. Deployment
remains branch mapped: `dev -> dev`, `uat -> uat`, and `main -> prd`. One update
runs at a time per branch. Configure required reviewers on the `prd` GitHub
Environment as before.

Before a requested rollback, the deployment workflow exports the target database
to a `.bacpac` with SqlPackage and uploads it as a 30-day artifact. Restore is a
separate import operation (for example with SqlPackage Import) and should be
performed against an explicitly chosen database after review. Schema rollback
can drop data; prefer fixing forward in production.

The master changelog and SQL dialect have changed from MySQL to SQL Server.
Changing the GitHub URLs does not migrate existing MySQL data or Liquibase
history. Provision the SQL Server databases and plan any required data transfer
and application connection-string cutover separately before enabling branch
deployments against them.
