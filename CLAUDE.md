# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a **Copier template** for adding a self-hosted Supabase instance to projects. It generates a complete Docker Compose setup with all Supabase services (Studio, PostgreSQL, Auth, Storage, Realtime, Edge Functions, Analytics, and Connection Pooler).

**Important**: This is a template repository that uses Copier to generate project files. The actual application files are in the `template/` directory and use Jinja2 templating (`.jinja` suffix).

## Template Architecture

### Key Components

1. **`copier.yml`**: Template configuration defining all user-configurable variables
   - Security credentials (auto-generated SHA256 hashes)
   - Port configuration (base_port + offset system)
   - Feature flags (email/phone auth, anonymous users, etc.)
   - Default values and secret handling

2. **`template/supabase/`**: Generated files directory
   - `.env.jinja`: Environment variables template
   - `docker-compose.yml.jinja`: Main Docker Compose configuration
   - `justfile.jinja`: Optional command shortcuts
   - `volumes/`: Service configuration and initialization scripts
     - `volumes/db/`: PostgreSQL initialization scripts (roles, schemas, extensions)
     - `volumes/api/kong.yml`: Kong API gateway routing
     - `volumes/pooler/pooler.exs`: Supavisor connection pooler config
     - `volumes/logs/vector.yml`: Vector log aggregation config

3. **`template/supabase/scripts/test-supabase.py`**: Comprehensive validation script
   - Checks file structure, environment variables, Docker configuration
   - Validates service health and database connectivity
   - Used by `test-template.sh` for CI/testing

### Port Assignment Strategy

All ports are derived from a single `base_port` (default: 59000):
- Kong HTTP: `base_port + 0` (59000)
- Kong HTTPS: `base_port + 1` (59001)
- Inbucket SMTP: `base_port + 2` (59002)
- Inbucket Web: `base_port + 3` (59003)
- Inbucket POP3: `base_port + 4` (59004)
- Studio/Analytics: `base_port + 5` (59005)
- PostgreSQL (session): `base_port + 6` (59006)
- PostgreSQL (pooler): `base_port + 7` (59007)

This design prevents port conflicts when running multiple instances.

## Development Workflow

### Testing Template Changes

```bash
# Test the template with default values
./test-template.sh

# This will:
# 1. Generate a test project in tmp/test-supabase-project-*
# 2. Run the Python validation script
# 3. Verify Docker service health
# 4. Clean up services (but preserve test directory for inspection)
```

### Manual Template Generation

```bash
# Generate from local template
copier copy . /path/to/target-project

# Or use defaults for testing
uv tool run copier copy --defaults . /tmp/test-output
```

### Validation Script

The `test-supabase.py` script performs comprehensive validation:
- File and directory structure checks
- Environment variable validation (non-empty, proper format)
- Docker Compose syntax validation
- Justfile command verification
- Service health checks (Kong, Auth, REST API, Storage)
- PostgreSQL connectivity and extension availability

## Important Implementation Details

### Jinja2 Templating

Template files use Jinja2 syntax:
- Variables: `{{ variable_name }}`
- Conditionals: `{{ 'true' if condition else 'false' }}`
- Filters: `{{ project_name|lower|replace(' ', '-') }}`

When editing `.jinja` files, ensure proper escaping for content that should remain literal in the generated output (e.g., `{{ '{{service}}' }}` for justfile variables).

### Docker Compose Structure

The generated `docker-compose.yml` includes:
- **Service dependencies**: Explicit `depends_on` with health checks
- **Health checks**: Each service has custom health check commands
- **Volume mounts**: Both bind mounts (for configs) and named volumes (for data)
- **Environment variable substitution**: Uses `${VAR}` syntax from `.env`
- **Network isolation**: All services on default Docker network

### Database Initialization

SQL scripts in `volumes/db/` run during first database initialization:
- `_supabase.sql`: Core Supabase schema setup
- `roles.sql`: PostgreSQL role creation
- `jwt.sql`: JWT token handling functions
- `webhooks.sql`: Database webhook system
- `realtime.sql`, `logs.sql`, `pooler.sql`: Service-specific schemas
- `init/data.sql`: Initial data (runs once)
- `seed/data.sql`: Seed data (optional, can be commented out)

### Security Defaults

Template generates secure defaults:
- 64-character SHA256 hashes for all secrets
- Copier marks secrets with `secret: true` (hidden in prompts)
- Default JWT keys are **development-only placeholders** that must be regenerated for production
- Users must generate proper `ANON_KEY` and `SERVICE_ROLE_KEY` using their `JWT_SECRET`

## Common Tasks

### Adding New Configuration Variables

1. Add variable to `copier.yml` with type, help text, and default
2. Update `.env.jinja` to include the variable
3. If needed, update `docker-compose.yml.jinja` to use the variable
4. Update README.md to document the new option
5. Test with `./test-template.sh`

### Updating Supabase Service Versions

1. Update image tags in `docker-compose.yml.jinja`
2. Document changes in `template/supabase/CHANGELOG.md`
3. Update `template/supabase/versions.md` with version history
4. Test with validation script to ensure compatibility

### Modifying Port Assignments

All ports should use the `base_port + offset` pattern:
1. Add variable to `copier.yml` with formula: `default: "{{ base_port + N }}"`
2. Update `.env.jinja` to export the variable
3. Update `docker-compose.yml.jinja` port mappings
4. Update README.md port documentation

## Files to Avoid Modifying

- `tmp/`: Generated test outputs (git-ignored)
- Files in `template/` without `.jinja` suffix are usually static configs that don't need templating
- `versions.md` and `CHANGELOG.md` follow specific formats from upstream Supabase

## Testing Guidelines

When making changes:
1. Run `./test-template.sh` to validate template generation
2. Verify the Python validation script passes all checks
3. Manually inspect generated files in `tmp/test-supabase-project-*`
4. Test Docker Compose startup: `cd tmp/test-supabase-project-*/supabase && docker compose up -d`
5. Verify services are healthy: `docker compose ps`
6. Clean up: Use `uv run test_template.py teardown <path>` to properly clean up Docker resources and remove test directories
