# Supabase Local Development Template

A [Copier](https://copier.readthedocs.io/) template for quickly adding a **local, self-hosted Supabase instance** to any project. This template generates a complete Docker Compose setup with all Supabase services running on your machine.

**What is this?** This is a project template for running Supabase **locally on your development machine**. Instead of using Supabase's cloud service or manually configuring Docker Compose files, this template does it all for you with smart defaults and automatic secret generation.

**⚠️ Important:** This template is designed for **local development only**. No effort has been made to support migration to Supabase's cloud service or production deployment on remote servers. For production use, consider using [Supabase Cloud](https://supabase.com) or follow the [official self-hosting guide](https://supabase.com/docs/guides/self-hosting/docker).

## Why Use This Template?

Setting up a local Supabase instance manually requires:
- Writing complex Docker Compose files
- Configuring 8+ services with proper networking
- Generating secure secrets and JWT tokens
- Managing port assignments to avoid conflicts
- Setting up database initialization scripts

**This template does all of that in under 2 minutes.** Just run one command, answer a few questions (or accept defaults), and you'll have a complete, locally-running Supabase instance for development.

## Features

- 🐳 **Complete Docker Compose setup** - All Supabase services pre-configured
- 🔐 **Automatic secret generation** - Secure 64-character SHA256 hashes for all credentials
- 🔑 **JWT token generation** - ANON_KEY and SERVICE_ROLE_KEY created automatically
- ⚙️ **Smart port management** - Random base port (55000-59999) + offset system prevents conflicts
- 📧 **Email testing built-in** - Inbucket captures all emails (no real emails sent)
- 🛠️ **Optional justfile** - Convenient commands (just up, just logs, etc.)
- 🧪 **Comprehensive test suite** - Validates everything works before you start coding

**Included Supabase services:**
- Studio (Dashboard UI)
- PostgreSQL Database (with extensions)
- Auth (GoTrue) - User authentication
- Storage - File uploads and management
- Realtime - WebSocket connections
- Analytics - Usage tracking
- Connection Pooler (Supavisor) - Database connection pooling
- Edge Functions - Serverless functions (disabled by default, uncomment to enable)

## 5-Minute Setup

```bash
# 1. Install uv (if you don't have it)
curl -LsSf https://astral.sh/uv/install.sh | sh

# 2. Generate Supabase setup in your project
cd your-project
uv tool run copier copy gh:joshm1/template-supabase-local .

# 3. Start Supabase
cd supabase
docker compose up -d

# 4. Open Supabase Studio
# Check your .env file for KONG_HTTP_PORT and login credentials
open http://localhost:YOUR_PORT
```

That's it! You now have a fully functional Supabase instance running locally.

## Quick Start

### Prerequisites

- [uv](https://docs.astral.sh/uv/) - Fast Python package installer (recommended) or [Copier](https://copier.readthedocs.io/)
- [Docker](https://www.docker.com/) and Docker Compose
- [Git](https://git-scm.com/)

### Install uv (recommended)

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### Generate Supabase Setup

Navigate to your project directory and run:

```bash
# Using uv (recommended - no installation needed)
cd your-project
uv tool run copier copy gh:joshm1/template-supabase-local .

# Or using copier directly
copier copy gh:joshm1/template-supabase-local .

# Or from a local clone
copier copy /path/to/template-supabase-local .
```

The template will interactively prompt you to configure your Supabase instance. Most settings have smart defaults - just press Enter to accept them.

**Key configuration options:**
- **Project name** - Used for Docker container naming
- **Base port** (default: random 55000-59999) - All services use offsets from this port
- **Security credentials** - Auto-generated 64-character SHA256 hashes
- **Authentication options** - Email/phone signup, auto-confirm settings
- **Feature flags** - Anonymous users, WebP support, etc.

**Automatic setup includes:**
- ✅ Secure password and JWT secret generation
- ✅ JWT token generation (ANON_KEY and SERVICE_ROLE_KEY)
- ✅ Port conflict prevention (random base port in safe range)
- ✅ Database initialization scripts
- ✅ Docker volume configuration

## What Gets Created

After running the template, you'll have a `supabase/` directory in your project:

```
your-project/
├── supabase/
│   ├── .env                    # Environment configuration
│   ├── docker-compose.yml      # Main Docker Compose file
│   ├── docker-compose.s3.yml   # Optional S3 storage config
│   ├── justfile                # Common commands (optional)
│   ├── reset.sh                # Reset script
│   ├── .gitignore
│   ├── CHANGELOG.md
│   ├── versions.md
│   └── volumes/
│       ├── api/                # Kong API gateway config
│       ├── db/                 # Database initialization scripts
│       ├── functions/          # Edge functions
│       ├── logs/               # Vector log configuration
│       ├── pooler/             # Connection pooler config
│       └── storage/            # File storage (created on first run)
```

## For Template Developers

### Testing the Template

If you're developing or modifying this template, a comprehensive test script is available:

```bash
# Run the full test suite
uv run test_template.py test

# Keep test directory on failure for debugging
uv run test_template.py test --keep-on-failure

# Keep test directory always (regardless of outcome)
uv run test_template.py test --keep

# Teardown a test environment manually
uv run test_template.py teardown /path/to/test-directory
```

The test script:
- ✅ Generates a test project with random ports
- ✅ Validates all required files and directories
- ✅ Checks environment variables and configuration
- ✅ Validates Docker Compose configuration
- ✅ Starts all Docker services and checks health
- ✅ Tests database connectivity and extensions
- ✅ Verifies critical services (Kong, Auth, REST, Storage)
- ✅ Automatically cleans up containers, volumes, and temp files

**Note:** The test script uses PEP 723 inline dependencies (click, rich) and automatically handles cleanup via `uv run`.

### Template Structure

- **`copier.yml`** - Template configuration with all user-configurable variables
- **`template/`** - Source files for generation (uses Jinja2 templating)
  - Files ending in `.jinja` are processed as templates
  - Other files are copied as-is
- **`test_template.py`** - Comprehensive test suite with health checks
- **`CLAUDE.md`** - Developer guidance for Claude Code

### How It Works

1. **Template Generation**: Copier processes `copier.yml` and prompts for configuration
2. **File Processing**: Jinja2 templates in `template/` are rendered with user values
3. **Secret Generation**: SHA256 hashes auto-generated for all security credentials
4. **JWT Token Generation**: Post-generation task creates ANON_KEY and SERVICE_ROLE_KEY
5. **Port Assignment**: Single base_port + offset system prevents conflicts

## Getting Started

1. **Verify JWT Keys**

   The template automatically generates `ANON_KEY` and `SERVICE_ROLE_KEY` during setup using your `JWT_SECRET`. These keys are valid for 2 years from generation time.

   You can verify they were generated in `supabase/.env` - they should be long JWT tokens, not placeholders.

2. **Start Supabase**

   ```bash
   cd supabase
   docker compose up -d
   ```

   Or if you included the justfile:
   ```bash
   just up
   ```

3. **Access Supabase Studio**

   Open http://localhost:{base_port} (check your `.env` for `KONG_HTTP_PORT`)

   Login with the credentials from template generation (default: admin / auto-generated password)

4. **Apply Database Migrations** (if you have any)

   Unlike the Supabase CLI, this self-hosted setup does not automatically apply migrations. You have three options:

   **Option 1: Using Supabase Studio SQL Editor**
   - Open Studio (http://localhost:{base_port})
   - Go to SQL Editor
   - Paste and run your migration SQL files

   **Option 2: Using psql directly**
   ```bash
   # Place your migrations in supabase/volumes/db/migrations/
   # Then run each migration file:
   cd supabase
   docker compose exec db sh -c 'PGPASSWORD=$POSTGRES_PASSWORD psql -U supabase_admin -d postgres -f /docker-entrypoint-initdb.d/migrations/YOUR_MIGRATION.sql'
   ```

   **Option 3: Using justfile helper** (if included)
   ```bash
   # Apply all migrations in volumes/db/migrations/ directory
   just migrate

   # Or apply a specific migration file
   just migrate-file volumes/db/migrations/20240101_my_migration.sql
   ```

   **Note:** The database superuser is `supabase_admin`, not `postgres`. Use this when connecting or running commands.

5. **Connect to PostgreSQL**

   Connection details are in `supabase/.env`:
   - **Session mode**: Port `POSTGRES_PORT` (typically base_port + 6)
   - **Pooled mode**: Port `POOLER_PROXY_PORT_TRANSACTION` (typically base_port + 7)
   - **Password**: `POSTGRES_PASSWORD` from `.env`

5. **View Development Emails**

   All emails are captured by Inbucket (no real emails sent):
   - Web UI: http://localhost:{base_port + 3}
   - Check `INBUCKET_WEB_PORT` in `.env`

## Common Commands

If you included the justfile:

```bash
just up              # Start all services
just down            # Stop all services
just restart         # Restart all services
just logs            # View logs
just status          # Check service status
just psql            # Connect to PostgreSQL (as supabase_admin)
just migrate         # Apply all migrations from volumes/db/migrations/
just migrate-file F  # Apply a specific migration file
just studio          # Open Studio in browser
just info            # Show connection information
just destroy         # Remove everything (CAUTION!)
```

Without justfile:

```bash
cd supabase
docker compose up -d      # Start
docker compose down       # Stop
docker compose logs -f    # Logs
docker compose ps         # Status
```

## Troubleshooting

### Database Permission Error (pgsodium_root.key)

If you see this error when starting the database:
```
cat: /etc/postgresql-custom/pgsodium_root.key: Permission denied
FATAL: invalid secret key
```

**Solution:** Remove the corrupted `db-config` volume and restart:

```bash
cd supabase
docker compose down
docker volume rm {project-name}_db-config
docker compose up -d
```

The volume will be recreated with correct permissions on next startup.

**Note:** This issue can occur after Supabase version updates or Docker restarts. The pgsodium encryption key will be regenerated (safe for local development).

### Container Won't Start

Check the logs:
```bash
docker compose logs db
docker compose logs kong
```

Common issues:
- **Port already in use**: Another service is using one of your configured ports
- **Permission errors**: Try `sudo chown -R $USER:$USER volumes/`
- **Disk space**: Check with `df -h`

### "role postgres does not exist" Error

If you see errors about the `postgres` role not existing, this is expected. The Supabase postgres image uses `supabase_admin` as the superuser, not `postgres`.

**Solution:** Use `supabase_admin` instead:
```bash
# Wrong
psql -U postgres

# Correct
docker compose exec db sh -c 'PGPASSWORD=$POSTGRES_PASSWORD psql -U supabase_admin -d postgres'

# Or use the justfile
just psql
```

## Updating

To update your Supabase instance:

1. **Backup your database first!**
   ```bash
   docker compose exec db sh -c 'PGPASSWORD=$POSTGRES_PASSWORD pg_dump -U supabase_admin postgres' > backup.sql
   ```

2. Check `CHANGELOG.md` for breaking changes
3. Review `versions.md` for new image versions
4. Pull latest images: `docker compose pull`
5. Restart services: `docker compose down && docker compose up -d`

**Important:** Always backup your database before updating!

## Template Updates

To update your project with template changes:

```bash
copier update
```

This will apply any template updates while preserving your local customizations.

## Configuration

All configuration is in `supabase/.env`. Key settings:

- **Ports**: `KONG_HTTP_PORT`, `POSTGRES_PORT`, `POOLER_PROXY_PORT_TRANSACTION`
- **Auth**: `ENABLE_EMAIL_SIGNUP`, `ENABLE_PHONE_SIGNUP`, `DISABLE_SIGNUP`
- **Security**: `POSTGRES_PASSWORD`, `JWT_SECRET`, `DASHBOARD_PASSWORD`
- **Frontend**: `SITE_URL`, `API_EXTERNAL_URL`

## Moving Beyond Local Development

⚠️ **This template is optimized for local development only!**

When you're ready to deploy to production, you have two main options:

### Option 1: Supabase Cloud (Recommended)
- Migrate to [Supabase Cloud](https://supabase.com) for managed hosting
- Export your database schema and data
- Update your application's Supabase URL and keys
- No infrastructure management needed

### Option 2: Self-Host in Production
Follow the [official Supabase self-hosting guide](https://supabase.com/docs/guides/self-hosting/docker) and ensure:
1. ✅ Update all passwords and secrets
2. ✅ Configure proper SMTP (not Inbucket)
3. ✅ Set up SSL/TLS termination
4. ✅ Configure automated PostgreSQL backups
5. ✅ Review security and CORS settings
6. ✅ Set up monitoring and log aggregation
7. ✅ Use environment-specific secrets (never commit production `.env`)

**Note:** This template does not provide tooling or guidance for migration between local and cloud/production environments.

## Support

- [Supabase Documentation](https://supabase.com/docs/guides/self-hosting/docker)
- [Supabase GitHub Issues](https://github.com/supabase/supabase/issues)
- [Supabase Discord](https://discord.supabase.com)
- [Supabase Discussions](https://github.com/orgs/supabase/discussions)

## License

This template is based on the official Supabase Docker setup, licensed under Apache 2.0.
