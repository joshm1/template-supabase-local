# Supabase Local Development Template

A [Copier](https://copier.readthedocs.io/) template for adding a self-hosted Supabase instance to your project.

## Features

- 🐳 Complete Docker Compose setup for Supabase
- 🔐 Secure secret generation
- ⚙️ Customizable ports and configuration
- 📧 Built-in email testing with Inbucket
- 🛠️ Optional justfile for common commands
- 📦 All Supabase services included:
  - Studio (Dashboard)
  - PostgreSQL Database
  - Auth (GoTrue)
  - Storage
  - Realtime
  - Edge Functions
  - Analytics
  - Connection Pooler (Supavisor)

## Prerequisites

- [Copier](https://copier.readthedocs.io/) installed (`pip install copier` or `pipx install copier`)
- [Docker](https://www.docker.com/) and Docker Compose
- [Git](https://git-scm.com/)

## Usage

To add Supabase to your existing project:

```bash
cd your-project
copier copy gh:joshm1/template-supabase-local .
```

Or use the local path:

```bash
cd your-project
copier copy /path/to/template-supabase-local .
```

The template will ask you to configure:

- **Project name and slug** - Used for Docker naming
- **Security credentials** - Auto-generated secure passwords and secrets
- **Network ports** - Single base port (default: 59000), all other ports auto-assigned as base_port + offset:
  - Kong HTTP: base_port + 0 (59000)
  - Kong HTTPS: base_port + 1 (59001)
  - Inbucket SMTP: base_port + 2 (59002)
  - Inbucket Web: base_port + 3 (59003)
  - Inbucket POP3: base_port + 4 (59004)
  - Studio/Analytics: base_port + 5 (59005)
  - PostgreSQL (session): base_port + 6 (59006)
  - PostgreSQL (pooler): base_port + 7 (59007)
- **Email/Phone authentication** - Enable/disable signup methods
- **Optional features** - WebP support, anonymous users, etc.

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

## Testing the Template

For template developers, a comprehensive test script is available at the repository root:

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

## Getting Started

2. **Generate JWT Keys**

   Before starting, you need to generate `ANON_KEY` and `SERVICE_ROLE_KEY` using your `JWT_SECRET`:

   Visit: https://supabase.com/docs/guides/self-hosting/docker#api-keys

   Update these values in `supabase/.env`

3. **Start Supabase**

   ```bash
   cd supabase
   docker compose up -d
   ```

   Or if you included the justfile:
   ```bash
   just up
   ```

3. **Access Supabase Studio**

   Open http://localhost:50888 (or your configured port)

   Login with the username and password you set during template generation

4. **Connect to PostgreSQL**

   - **Session mode**: `postgresql://postgres:your-password@localhost:51734/postgres`
   - **Pooled mode**: `postgresql://postgres:your-password@localhost:51735/postgres`

5. **View Outgoing Emails**

   Development emails are captured by Inbucket:
   http://localhost:50886 (or `kong_http_port - 2`)

## Common Commands

If you included the justfile:

```bash
just up        # Start all services
just down      # Stop all services
just restart   # Restart all services
just logs      # View logs
just status    # Check service status
just psql      # Connect to PostgreSQL
just studio    # Open Studio in browser
just info      # Show connection information
just destroy   # Remove everything (CAUTION!)
```

Without justfile:

```bash
cd supabase
docker compose up -d      # Start
docker compose down       # Stop
docker compose logs -f    # Logs
docker compose ps         # Status
```

## Updating

To update your Supabase instance:

1. Check `CHANGELOG.md` for breaking changes
2. Review `versions.md` for new image versions
3. Pull latest images: `docker compose pull`
4. Restart services: `docker compose down && docker compose up -d`

**Always backup your database before updating!**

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

## Production Deployment

⚠️ **The default configuration is for development only!**

Before deploying to production:

1. Update all passwords and secrets in `.env`
2. Generate new JWT keys
3. Configure proper SMTP for email
4. Review CORS settings
5. Set up SSL/TLS termination
6. Configure backups
7. Review security documentation: https://supabase.com/docs/guides/self-hosting/docker#securing-your-services

## Support

- [Supabase Documentation](https://supabase.com/docs/guides/self-hosting/docker)
- [Supabase GitHub Issues](https://github.com/supabase/supabase/issues)
- [Supabase Discord](https://discord.supabase.com)
- [Supabase Discussions](https://github.com/orgs/supabase/discussions)

## License

This template is based on the official Supabase Docker setup, licensed under Apache 2.0.
