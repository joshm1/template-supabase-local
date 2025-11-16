#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "click>=8.1.0",
#     "rich>=13.0.0",
# ]
# ///
"""
Test script for Supabase Copier template.

This script:
1. Generates a test project using Copier in a temporary directory
2. Validates the generated files and configuration
3. Starts Docker Compose services and checks health
4. Cleans up the test environment (containers, volumes, temp files)
"""

import os
import re
import sys
import subprocess
import time
import random
import tempfile
import shutil
from pathlib import Path
from typing import Tuple, List

import click
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.live import Live

console = Console()


def generate_test_project(template_dir: Path, test_dir: Path, project_name: str) -> bool:
    """Generate a test project using Copier."""
    console.print(Panel.fit("Generating Test Project", style="bold magenta"))
    console.print(f"[cyan]Template:[/cyan] {template_dir}")
    console.print(f"[cyan]Project name:[/cyan] {project_name}")
    console.print(f"[cyan]Test directory:[/cyan] {test_dir}\n")

    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("Copying template...", total=None)

            result = subprocess.run(
                [
                    "uv", "tool", "run", "copier", "copy",
                    "--trust", "--defaults",
                    "--data", f"project_name={project_name}",
                    str(template_dir),
                    str(test_dir)
                ],
                capture_output=True,
                text=True,
                timeout=120
            )

            progress.update(task, completed=True)

        if result.returncode == 0:
            console.print("[green]✓[/green] Template copied successfully\n")
            return True
        else:
            console.print("[red]✗[/red] Template copy failed")
            console.print(result.stderr)
            return False
    except subprocess.TimeoutExpired:
        console.print("[red]✗[/red] Template copy timed out")
        return False
    except Exception as e:
        console.print(f"[red]✗[/red] Error copying template: {e}")
        return False


def check_file_exists(file_path: Path, description: str) -> bool:
    """Check if a file exists."""
    if file_path.exists():
        console.print(f"[green]✓[/green] {description}: {file_path}")
        return True
    else:
        console.print(f"[red]✗[/red] {description} not found: {file_path}")
        return False


def check_directory_exists(dir_path: Path, description: str) -> bool:
    """Check if a directory exists."""
    if dir_path.exists() and dir_path.is_dir():
        console.print(f"[green]✓[/green] {description}: {dir_path}")
        return True
    else:
        console.print(f"[red]✗[/red] {description} not found: {dir_path}")
        return False


def check_required_files(test_dir: Path) -> Tuple[bool, List[str]]:
    """Check that all required files exist."""
    console.print(Panel.fit("Checking Required Files", style="bold magenta"))

    supabase_dir = test_dir / "supabase"
    all_good = True
    missing = []

    required_files = {
        supabase_dir / ".env": ".env file",
        supabase_dir / "docker-compose.yml": "Docker Compose file",
        supabase_dir / ".gitignore": ".gitignore file",
        supabase_dir / "reset.sh": "Reset script",
    }

    for file_path, description in required_files.items():
        if not check_file_exists(file_path, description):
            all_good = False
            missing.append(str(file_path))

    # Check optional files
    optional_files = {
        supabase_dir / "justfile": "Justfile (optional)",
        supabase_dir / "docker-compose.s3.yml": "S3 configuration (optional)",
    }

    for file_path, description in optional_files.items():
        if file_path.exists():
            console.print(f"[blue]ℹ[/blue] {description} found")

    console.print()
    return all_good, missing


def check_required_directories(test_dir: Path) -> Tuple[bool, List[str]]:
    """Check that all required directories exist."""
    console.print(Panel.fit("Checking Required Directories", style="bold magenta"))

    supabase_dir = test_dir / "supabase"
    all_good = True
    missing = []

    required_dirs = {
        supabase_dir / "volumes": "Volumes directory",
        supabase_dir / "volumes" / "api": "API config directory",
        supabase_dir / "volumes" / "db": "Database directory",
        supabase_dir / "volumes" / "functions": "Functions directory",
        supabase_dir / "volumes" / "logs": "Logs directory",
        supabase_dir / "volumes" / "pooler": "Pooler directory",
    }

    for dir_path, description in required_dirs.items():
        if not check_directory_exists(dir_path, description):
            all_good = False
            missing.append(str(dir_path))

    console.print()
    return all_good, missing


def check_env_file(test_dir: Path) -> bool:
    """Check that .env file has required variables."""
    console.print(Panel.fit("Checking Environment Variables", style="bold magenta"))

    env_file = test_dir / "supabase" / ".env"
    if not env_file.exists():
        console.print("[red]✗[/red] .env file not found")
        return False

    required_vars = [
        "POSTGRES_PASSWORD",
        "JWT_SECRET",
        "ANON_KEY",
        "SERVICE_ROLE_KEY",
        "DASHBOARD_USERNAME",
        "DASHBOARD_PASSWORD",
        "KONG_HTTP_PORT",
        "POSTGRES_PORT",
    ]

    env_content = env_file.read_text()
    all_good = True

    for var in required_vars:
        if f"{var}=" in env_content:
            console.print(f"[green]✓[/green] {var} is set")
        else:
            console.print(f"[red]✗[/red] {var} is missing")
            all_good = False

    # Check for default insecure values
    warnings = []
    if "your-super-secret-and-long-postgres-password" in env_content:
        warnings.append("POSTGRES_PASSWORD is using default value")
    if "this_password_is_insecure_and_should_be_updated" in env_content:
        warnings.append("DASHBOARD_PASSWORD is using default value")

    for warning in warnings:
        console.print(f"[yellow]⚠[/yellow] {warning}")

    # Check that all external/host ports are in the recommended range (55000-59999)
    console.print("\n[blue]ℹ[/blue] Checking external port configuration...")

    # Only check external ports that are exposed to the host
    # NOTE: POSTGRES_PORT is internal (always 5432) and not checked
    port_vars = ["KONG_HTTP_PORT", "KONG_HTTPS_PORT",
                 "POOLER_SESSION_PORT", "POOLER_TRANSACTION_PORT",
                 "STUDIO_PORT",
                 "INBUCKET_SMTP_PORT", "INBUCKET_WEB_PORT", "INBUCKET_POP3_PORT"]

    for port_var in port_vars:
        match = re.search(f"{port_var}=(\\d+)", env_content)
        if match:
            port = int(match.group(1))
            if 55000 <= port <= 59999:
                console.print(f"[green]✓[/green] {port_var}={port} is in the safe range (55000-59999)")
            else:
                console.print(f"[yellow]⚠[/yellow] {port_var}={port} is NOT in the recommended range (55000-59999)")

    console.print()
    return all_good


def check_docker_compose(test_dir: Path) -> bool:
    """Validate Docker Compose configuration."""
    console.print(Panel.fit("Validating Docker Compose Configuration", style="bold magenta"))

    try:
        result = subprocess.run(
            ["docker", "compose", "config"],
            cwd=test_dir / "supabase",
            capture_output=True,
            text=True,
            timeout=30
        )

        if result.returncode == 0:
            console.print("[green]✓[/green] Docker Compose configuration is valid\n")
            return True
        else:
            console.print("[red]✗[/red] Docker Compose configuration is invalid")
            console.print(result.stderr)
            return False
    except subprocess.TimeoutExpired:
        console.print("[red]✗[/red] Docker Compose validation timed out")
        return False
    except FileNotFoundError:
        console.print("[red]✗[/red] Docker is not installed or not in PATH")
        return False
    except Exception as e:
        console.print(f"[red]✗[/red] Error validating Docker Compose: {e}")
        return False


def check_docker_running() -> bool:
    """Check if Docker daemon is running."""
    try:
        result = subprocess.run(
            ["docker", "info"],
            capture_output=True,
            timeout=10
        )
        return result.returncode == 0
    except:
        return False


def wait_for_service_healthy(test_dir: Path, service_name: str, max_wait: int = 120) -> bool:
    """Wait for a specific service to become healthy."""
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task(f"Waiting for {service_name} (max {max_wait}s)...", total=None)

        start_time = time.time()
        while time.time() - start_time < max_wait:
            try:
                result = subprocess.run(
                    ["docker", "compose", "ps", "--format", "json", service_name],
                    cwd=test_dir / "supabase",
                    capture_output=True,
                    text=True,
                    timeout=5
                )

                if result.returncode == 0 and result.stdout:
                    import json
                    try:
                        for line in result.stdout.strip().split('\n'):
                            if line:
                                service_info = json.loads(line)
                                health = service_info.get("Health", "")
                                state = service_info.get("State", "")

                                if health == "healthy" or (state == "running" and not health):
                                    progress.update(task, completed=True)
                                    console.print(f"[green]✓[/green] {service_name} is healthy")
                                    return True
                    except json.JSONDecodeError:
                        pass
            except:
                pass

            time.sleep(2)

        progress.update(task, completed=True)
        console.print(f"[yellow]⚠[/yellow] {service_name} did not become healthy within {max_wait}s")
        return False


def test_database_connection(test_dir: Path) -> bool:
    """Test database connection and basic functionality."""
    console.print("[blue]ℹ[/blue] Testing PostgreSQL database connection...")

    try:
        result = subprocess.run(
            [
                "docker", "exec", "-i",
                subprocess.run(
                    ["docker", "compose", "ps", "-q", "db"],
                    cwd=test_dir / "supabase",
                    capture_output=True,
                    text=True
                ).stdout.strip(),
                "psql", "-U", "postgres", "-c", "SELECT version();"
            ],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode == 0:
            console.print("[green]✓[/green] Database connection successful")
            version = result.stdout.split('(')[0].strip() if result.stdout else 'unknown'
            console.print(f"[blue]ℹ[/blue] PostgreSQL version: {version}")
            return True
        else:
            console.print("[red]✗[/red] Database connection failed")
            return False
    except Exception as e:
        console.print(f"[red]✗[/red] Error testing database: {e}")
        return False


def test_database_extensions(test_dir: Path) -> bool:
    """Test that required Supabase extensions are available."""
    console.print("[blue]ℹ[/blue] Checking for required PostgreSQL extensions...")

    required_extensions = ["pg_stat_statements", "pgcrypto", "pgjwt", "uuid-ossp"]

    try:
        container_id = subprocess.run(
            ["docker", "compose", "ps", "-q", "db"],
            cwd=test_dir / "supabase",
            capture_output=True,
            text=True,
            timeout=5
        ).stdout.strip()

        if not container_id:
            console.print("[red]✗[/red] Could not find database container")
            return False

        all_good = True
        for ext in required_extensions:
            result = subprocess.run(
                [
                    "docker", "exec", "-i", container_id,
                    "psql", "-U", "postgres", "-t", "-c",
                    f"SELECT 1 FROM pg_available_extensions WHERE name = '{ext}';"
                ],
                capture_output=True,
                text=True,
                timeout=5
            )

            if result.returncode == 0 and result.stdout.strip():
                console.print(f"[green]✓[/green] Extension '{ext}' is available")
            else:
                console.print(f"[yellow]⚠[/yellow] Extension '{ext}' not found")
                all_good = False

        return all_good
    except Exception as e:
        console.print(f"[red]✗[/red] Error checking extensions: {e}")
        return False


def test_database_queries(test_dir: Path) -> bool:
    """Test database queries through direct connection."""
    console.print("[blue]ℹ[/blue] Testing database queries (direct connection)...")

    try:
        container_id = subprocess.run(
            ["docker", "compose", "ps", "-q", "db"],
            cwd=test_dir / "supabase",
            capture_output=True,
            text=True,
            timeout=5
        ).stdout.strip()

        if not container_id:
            console.print("[red]✗[/red] Could not find database container")
            return False

        # Test 1: Create a test table
        result = subprocess.run(
            [
                "docker", "exec", "-i", container_id,
                "psql", "-U", "postgres", "-t", "-c",
                "CREATE TABLE IF NOT EXISTS test_table (id serial PRIMARY KEY, name text);"
            ],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode != 0:
            console.print("[red]✗[/red] Failed to create test table")
            return False

        console.print("[green]✓[/green] Created test table")

        # Test 2: Insert data
        result = subprocess.run(
            [
                "docker", "exec", "-i", container_id,
                "psql", "-U", "postgres", "-t", "-c",
                "INSERT INTO test_table (name) VALUES ('test_row_1'), ('test_row_2') RETURNING id;"
            ],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode != 0:
            console.print("[red]✗[/red] Failed to insert test data")
            return False

        console.print("[green]✓[/green] Inserted test data")

        # Test 3: Query data
        result = subprocess.run(
            [
                "docker", "exec", "-i", container_id,
                "psql", "-U", "postgres", "-t", "-c",
                "SELECT COUNT(*) FROM test_table;"
            ],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode == 0 and result.stdout.strip():
            count = result.stdout.strip()
            console.print(f"[green]✓[/green] Query returned {count} rows")
        else:
            console.print("[red]✗[/red] Failed to query test data")
            return False

        # Test 4: Clean up
        result = subprocess.run(
            [
                "docker", "exec", "-i", container_id,
                "psql", "-U", "postgres", "-t", "-c",
                "DROP TABLE test_table;"
            ],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode == 0:
            console.print("[green]✓[/green] Cleaned up test table")
        else:
            console.print("[yellow]⚠[/yellow] Failed to drop test table (not critical)")

        return True

    except Exception as e:
        console.print(f"[red]✗[/red] Error testing database queries: {e}")
        return False


def test_pooler_connection(test_dir: Path) -> bool:
    """Test database connection through Supavisor pooler."""
    console.print("[blue]ℹ[/blue] Testing database queries through Supavisor pooler...")

    try:
        # Read project name from directory
        project_name = test_dir.name.split('-')[0:4]  # Get test-supabase-project-XXXXX
        project_name = '-'.join(project_name) if len(project_name) == 4 else test_dir.name

        # Read the .env file to get credentials
        env_file = test_dir / "supabase" / ".env"
        if not env_file.exists():
            console.print("[red]✗[/red] .env file not found")
            return False

        env_content = env_file.read_text()
        postgres_password = None

        for line in env_content.split('\n'):
            if line.startswith('POSTGRES_PASSWORD='):
                postgres_password = line.split('=')[1].strip()
                break

        if not postgres_password:
            console.print("[red]✗[/red] Could not find POSTGRES_PASSWORD in .env")
            return False

        # Get the supavisor container to run psql from
        pooler_container_id = subprocess.run(
            ["docker", "compose", "ps", "-q", "supavisor"],
            cwd=test_dir / "supabase",
            capture_output=True,
            text=True,
            timeout=5
        ).stdout.strip()

        if not pooler_container_id:
            console.print("[red]✗[/red] Could not find supavisor container")
            return False

        # Test 1: Simple query through pooler (connecting from pooler container to itself on localhost:5432)
        console.print("[blue]ℹ[/blue] Running SELECT query through pooler...")
        result = subprocess.run(
            [
                "docker", "exec", "-i", pooler_container_id,
                "psql",
                f"postgresql://postgres.{project_name}:{postgres_password}@localhost:5432/postgres",
                "-t", "-c",
                "SELECT 'Pooler connection works!' as test, version();"
            ],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode == 0 and "Pooler connection works!" in result.stdout:
            console.print("[green]✓[/green] Pooler SELECT query successful")
        else:
            console.print("[red]✗[/red] Pooler connection test FAILED")
            if result.stderr:
                console.print(f"[red]✗[/red] Error: {result.stderr[:300]}")
            if result.stdout:
                console.print(f"[blue]ℹ[/blue] Output: {result.stdout[:300]}")
            return False  # This is critical - pooler must work

        # Test 2: Create table through pooler
        console.print("[blue]ℹ[/blue] Creating test table through pooler...")
        result = subprocess.run(
            [
                "docker", "exec", "-i", pooler_container_id,
                "psql",
                f"postgresql://postgres.{project_name}:{postgres_password}@localhost:5432/postgres",
                "-t", "-c",
                "CREATE TABLE IF NOT EXISTS pooler_test (id serial PRIMARY KEY, data text);"
            ],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode == 0:
            console.print("[green]✓[/green] Created table through pooler")
        else:
            console.print("[red]✗[/red] Failed to create table through pooler")
            console.print(f"[red]✗[/red] Error: {result.stderr[:300]}")
            return False

        # Test 3: Insert data through pooler
        console.print("[blue]ℹ[/blue] Inserting data through pooler...")
        result = subprocess.run(
            [
                "docker", "exec", "-i", pooler_container_id,
                "psql",
                f"postgresql://postgres.{project_name}:{postgres_password}@localhost:5432/postgres",
                "-t", "-c",
                "INSERT INTO pooler_test (data) VALUES ('test_data_1'), ('test_data_2') RETURNING id;"
            ],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode == 0:
            console.print("[green]✓[/green] Inserted data through pooler")
        else:
            console.print("[red]✗[/red] Failed to insert through pooler")
            console.print(f"[red]✗[/red] Error: {result.stderr[:300]}")
            return False

        # Test 4: Query data through pooler
        console.print("[blue]ℹ[/blue] Querying data through pooler...")
        result = subprocess.run(
            [
                "docker", "exec", "-i", pooler_container_id,
                "psql",
                f"postgresql://postgres.{project_name}:{postgres_password}@localhost:5432/postgres",
                "-t", "-c",
                "SELECT COUNT(*) FROM pooler_test;"
            ],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode == 0 and result.stdout.strip():
            count = result.stdout.strip()
            console.print(f"[green]✓[/green] Query through pooler returned {count} rows")
        else:
            console.print("[red]✗[/red] Failed to query through pooler")
            console.print(f"[red]✗[/red] Error: {result.stderr[:300]}")
            return False

        # Test 5: Clean up
        result = subprocess.run(
            [
                "docker", "exec", "-i", pooler_container_id,
                "psql",
                f"postgresql://postgres.{project_name}:{postgres_password}@localhost:5432/postgres",
                "-t", "-c",
                "DROP TABLE pooler_test;"
            ],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode == 0:
            console.print("[green]✓[/green] Cleaned up test table through pooler")
        else:
            console.print("[yellow]⚠[/yellow] Failed to drop table (not critical)")

        console.print("[green]✓[/green] All pooler tests passed!\n")
        return True

    except Exception as e:
        console.print(f"[red]✗[/red] Error testing pooler connection: {e}")
        import traceback
        console.print(f"[red]✗[/red] Traceback: {traceback.format_exc()}")
        return False  # Pooler is critical


def check_all_containers_healthy(test_dir: Path) -> bool:
    """Check that all containers are healthy."""
    console.print("[blue]ℹ[/blue] Checking health of all containers...\n")

    try:
        result = subprocess.run(
            ["docker", "compose", "ps", "--format", "json"],
            cwd=test_dir / "supabase",
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode != 0:
            console.print("[red]✗[/red] Failed to get container status")
            return False

        import json
        all_healthy = True
        containers_status = []

        for line in result.stdout.strip().split('\n'):
            if not line:
                continue
            try:
                container = json.loads(line)
                name = container.get("Service", "unknown")
                state = container.get("State", "unknown")
                health = container.get("Health", "")

                # Determine status
                if health == "healthy":
                    status = "[green]healthy[/green]"
                    icon = "[green]✓[/green]"
                elif health == "":
                    # No health check defined
                    if state == "running":
                        status = "[blue]running (no healthcheck)[/blue]"
                        icon = "[blue]ℹ[/blue]"
                    else:
                        status = f"[red]{state}[/red]"
                        icon = "[red]✗[/red]"
                        all_healthy = False
                else:
                    status = f"[yellow]{health}[/yellow]"
                    icon = "[yellow]⚠[/yellow]"
                    if health != "starting":
                        all_healthy = False

                containers_status.append((name, icon, status))
                console.print(f"{icon} {name}: {status}")

            except json.JSONDecodeError:
                continue

        console.print()
        return all_healthy

    except Exception as e:
        console.print(f"[red]✗[/red] Error checking container health: {e}")
        return False


def test_services_start(test_dir: Path) -> bool:
    """Test that services can start and are functioning."""
    console.print(Panel.fit("Testing Service Startup and Health", style="bold magenta"))

    if not check_docker_running():
        console.print("[yellow]⚠[/yellow] Docker is not running, skipping service startup test\n")
        return True

    console.print("[blue]ℹ[/blue] Pulling latest Docker images...")
    console.print("[blue]ℹ[/blue] This may take a few minutes on first run...\n")

    try:
        # Pull images first
        console.print("[blue]ℹ[/blue] Pulling Docker images...\n")

        pull_process = subprocess.Popen(
            ["docker", "compose", "pull"],
            cwd=test_dir / "supabase",
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True
        )

        # Track image pull status
        image_status = {}

        with Live(console=console, refresh_per_second=4) as live:
            for line in iter(pull_process.stdout.readline, ''):
                if line and "Pulled" in line:
                    # Extract service name from "service Pulled"
                    parts = line.strip().split()
                    if len(parts) >= 2:
                        service = parts[0]
                        image_status[service] = "Pulled"

                        # Update table
                        table = Table(title="Pulling Images", show_header=True, title_style="bold blue")
                        table.add_column("Service", style="cyan", no_wrap=True)
                        table.add_column("Status")

                        for svc in sorted(image_status.keys()):
                            table.add_row(svc, "[green]Pulled[/green]")

                        live.update(table)

            pull_process.wait(timeout=180)

        if pull_process.returncode != 0:
            console.print("[yellow]⚠[/yellow] Image pull had issues, continuing anyway...\n")
        else:
            console.print("[green]✓[/green] All images pulled successfully\n")

        # Start services and capture output
        console.print("[blue]ℹ[/blue] Starting services...\n")

        process = subprocess.Popen(
            ["docker", "compose", "up", "-d"],
            cwd=test_dir / "supabase",
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True
        )

        # Track container status
        container_status = {}

        with Live(console=console, refresh_per_second=4) as live:
            for line in iter(process.stdout.readline, ''):
                if line and "Container" in line:
                    parts = line.strip().split()
                    if len(parts) >= 3:
                        # Parse "Container name Status"
                        container_name = parts[1]
                        status = parts[2] if len(parts) > 2 else "Unknown"

                        # Extract service name from container name
                        service = container_name.split('-')[-2] if '-' in container_name else container_name

                        # Color code the status
                        if status in ["Started", "Healthy"]:
                            colored_status = f"[green]{status}[/green]"
                        elif status in ["Starting", "Creating", "Waiting"]:
                            colored_status = f"[yellow]{status}[/yellow]"
                        elif status in ["Created"]:
                            colored_status = f"[blue]{status}[/blue]"
                        else:
                            colored_status = f"[red]{status}[/red]"

                        container_status[service] = colored_status

                        # Update table
                        table = Table(title="Starting Services", show_header=True, title_style="bold blue")
                        table.add_column("Service", style="cyan", no_wrap=True)
                        table.add_column("Status")

                        for svc in sorted(container_status.keys()):
                            table.add_row(svc, container_status[svc])

                        live.update(table)

            process.wait(timeout=30)

        if process.returncode != 0:
            console.print("\n[red]✗[/red] Failed to start services")
            return False

        console.print("\n[green]✓[/green] Docker Compose services started\n")

        # Wait for critical services
        console.print("[blue]ℹ[/blue] Waiting for services to initialize...\n")

        services_healthy = True

        # Wait for all critical services in order
        critical_services = [
            ("vector", 15, "Log aggregation"),
            ("db", 30, "PostgreSQL database"),
            ("supavisor", 30, "Connection pooler (Supavisor)"),
            ("kong", 15, "API gateway"),
            ("auth", 15, "Authentication service"),
            ("rest", 15, "REST API"),
            ("storage", 15, "Storage service"),
        ]

        console.print("[blue]ℹ[/blue] Waiting for critical services to be healthy...\n")

        for service, max_wait, description in critical_services:
            if not wait_for_service_healthy(test_dir, service, max_wait=max_wait):
                console.print(f"[red]✗[/red] {description} ({service}) not healthy - CRITICAL FAILURE")

                # Show logs for unhealthy service
                console.print(f"[blue]ℹ[/blue] Last 20 log lines from {service}:")
                try:
                    logs = subprocess.run(
                        ["docker", "compose", "logs", "--tail=20", service],
                        cwd=test_dir / "supabase",
                        capture_output=True,
                        text=True,
                        timeout=10
                    )
                    if logs.stdout:
                        for line in logs.stdout.split('\n'):
                            console.print(f"  [dim]{line}[/dim]")
                    console.print()
                except Exception as e:
                    console.print(f"[yellow]⚠[/yellow] Could not fetch logs: {e}\n")

                services_healthy = False

        console.print()

        # Check all containers health status
        if not check_all_containers_healthy(test_dir):
            console.print("[yellow]⚠[/yellow] Some containers are not fully healthy")
            services_healthy = False

        # Test database through direct connection
        console.print(Panel.fit("Testing Database (Direct Connection)", style="bold magenta"))
        if not test_database_connection(test_dir):
            services_healthy = False

        if not test_database_extensions(test_dir):
            console.print("[yellow]⚠[/yellow] Some database extensions are missing (this might be OK)\n")

        # Test database through Supavisor pooler (CRITICAL - this is the only way to access the database)
        console.print(Panel.fit("Testing Database (Supavisor Pooler) - CRITICAL", style="bold magenta"))
        if not test_pooler_connection(test_dir):
            console.print("[red]✗[/red] CRITICAL: Pooler tests FAILED - database is not accessible!\n")
            services_healthy = False

        # Show final status
        console.print(Panel.fit("Final Service Status", style="bold magenta"))
        result = subprocess.run(
            ["docker", "compose", "ps"],
            cwd=test_dir / "supabase",
            capture_output=True,
            text=True
        )
        console.print(result.stdout)

        return services_healthy

    except subprocess.TimeoutExpired:
        console.print("[red]✗[/red] Service startup timed out")
        return False
    except Exception as e:
        console.print(f"[red]✗[/red] Error testing services: {e}")
        return False


def cleanup_docker_resources(project_name: str):
    """Clean up Docker containers and volumes for a project."""
    console.print(f"\n[blue]ℹ[/blue] Cleaning up Docker resources for {project_name}...")

    try:
        # Stop and remove containers
        result = subprocess.run(
            ["docker", "ps", "-a", "--filter", f"name={project_name}", "-q"],
            capture_output=True,
            text=True,
            timeout=10
        )

        container_ids = [cid for cid in result.stdout.strip().split('\n') if cid]

        if container_ids:
            subprocess.run(["docker", "stop"] + container_ids, capture_output=True, timeout=60)
            subprocess.run(["docker", "rm"] + container_ids, capture_output=True, timeout=60)
            console.print(f"[green]✓[/green] Removed {len(container_ids)} container(s)")

        # Remove volumes
        result = subprocess.run(
            ["docker", "volume", "ls", "--filter", f"name={project_name}", "-q"],
            capture_output=True,
            text=True,
            timeout=10
        )

        volume_names = [vol for vol in result.stdout.strip().split('\n') if vol]

        if volume_names:
            subprocess.run(["docker", "volume", "rm"] + volume_names, capture_output=True, timeout=30)
            console.print(f"[green]✓[/green] Removed {len(volume_names)} volume(s)")

    except Exception as e:
        console.print(f"[yellow]⚠[/yellow] Error during cleanup: {e}")


@click.group()
def cli():
    """Test and manage Supabase Copier template test environments."""
    pass


@cli.command()
@click.option('--keep', is_flag=True, help='Keep test directory (regardless of test outcome)')
@click.option('--keep-on-failure', is_flag=True, help='Keep test directory only if tests fail')
def test(keep: bool, keep_on_failure: bool):
    """Test the Supabase Copier template."""
    console.print(Panel.fit(
        "[bold]Supabase Copier Template Test[/bold]",
        style="bold blue"
    ))
    console.print()

    # Get template directory (where this script is located)
    template_dir = Path(__file__).parent.resolve()

    # Generate random project name
    project_name = f"test-supabase-project-{random.randint(10000, 99999)}"

    test_dir = None
    tests_failed = []

    try:
        # Create temp directory
        test_dir = Path(tempfile.mkdtemp(prefix=f"{project_name}-"))
        console.print(f"[blue]ℹ[/blue] Created temporary directory: {test_dir}\n")

        # Save test directory path for later teardown
        last_test_file = template_dir / "tmp" / "last_test_dir.txt"
        last_test_file.parent.mkdir(exist_ok=True)
        last_test_file.write_text(str(test_dir))

        tests_passed = []

        # Generate test project (base_port will be randomly generated by Copier)
        if not generate_test_project(template_dir, test_dir, project_name):
            console.print("[red]✗[/red] Failed to generate test project")
            sys.exit(1)

        # Change to test directory for validation
        original_cwd = os.getcwd()
        os.chdir(test_dir)

        try:
            # Run tests
            tests = [
                ("Required Files", lambda: check_required_files(test_dir)),
                ("Required Directories", lambda: check_required_directories(test_dir)),
                ("Environment Variables", lambda: check_env_file(test_dir)),
                ("Docker Compose Config", lambda: check_docker_compose(test_dir)),
            ]

            for test_name, test_func in tests:
                try:
                    result = test_func()
                    if isinstance(result, tuple):
                        result, _ = result

                    if result:
                        tests_passed.append(test_name)
                    else:
                        tests_failed.append(test_name)
                except Exception as e:
                    console.print(f"[red]✗[/red] Test '{test_name}' raised an exception: {e}")
                    tests_failed.append(test_name)

            # Service startup and health test
            if test_services_start(test_dir):
                tests_passed.append("Service Startup and Health")
            else:
                tests_failed.append("Service Startup and Health")

        finally:
            os.chdir(original_cwd)

        # Print summary
        console.print()
        table = Table(title="Test Summary", show_header=False)
        table.add_row("Tests passed", f"[green]{len(tests_passed)}[/green]")
        table.add_row("Tests failed", f"[red]{len(tests_failed)}[/red]")
        console.print(table)
        console.print()

        if tests_failed:
            console.print(Panel(
                "\n".join(f"  • {test}" for test in tests_failed),
                title="[red]Failed Tests[/red]",
                border_style="red"
            ))
            if keep or keep_on_failure:
                console.print(f"\n[blue]ℹ[/blue] Test directory preserved: {test_dir}")
            sys.exit(1)
        else:
            console.print(Panel.fit(
                "[bold green]✓ All tests passed![/bold green]",
                border_style="green"
            ))
            if keep:
                console.print(f"\n[blue]ℹ[/blue] Test directory preserved: {test_dir}")
            sys.exit(0)

    finally:
        # Always cleanup Docker resources
        cleanup_docker_resources(project_name)

        # Clean up temp directory based on flags
        if test_dir and test_dir.exists():
            should_remove = not keep and (not keep_on_failure or not tests_failed)
            if should_remove:
                try:
                    shutil.rmtree(test_dir)
                    console.print(f"[green]✓[/green] Cleaned up temporary directory: {test_dir}")
                except Exception as e:
                    console.print(f"[yellow]⚠[/yellow] Could not remove temp directory: {e}")


@cli.command()
@click.argument('directory', type=click.Path(exists=True, file_okay=False, dir_okay=True, path_type=Path), required=False)
@click.option('-y', '--yes', is_flag=True, help='Skip confirmation prompt')
def teardown(directory: Path, yes: bool):
    """Teardown a test environment by removing Docker resources and the directory.

    DIRECTORY: Path to the test project directory to teardown (optional - uses last test if not provided)
    """
    # If no directory provided, use the last test directory
    if directory is None:
        template_dir = Path(__file__).parent.resolve()
        last_test_file = template_dir / "tmp" / "last_test_dir.txt"

        if not last_test_file.exists():
            console.print("[red]✗[/red] No directory provided and no last test directory found")
            console.print("[blue]ℹ[/blue] Usage: test_template.py teardown <directory>")
            sys.exit(1)

        directory = Path(last_test_file.read_text().strip())

        if not directory.exists():
            console.print(f"[red]✗[/red] Last test directory no longer exists: {directory}")
            console.print("[blue]ℹ[/blue] Try providing a directory explicitly")
            sys.exit(1)

        console.print(f"[blue]ℹ[/blue] Using last test directory: {directory}\n")
    console.print(Panel.fit(
        "[bold]Teardown Test Environment[/bold]",
        style="bold yellow"
    ))
    console.print()

    # Extract project name from directory
    dir_name = directory.name

    # Try to find project name pattern
    if dir_name.startswith("test-supabase-project-"):
        # Extract just the project name part (without the random suffix from mkdtemp)
        parts = dir_name.split("-")
        if len(parts) >= 4:
            # Format: test-supabase-project-{number}-{random}
            project_name = "-".join(parts[:4])  # test-supabase-project-{number}
        else:
            project_name = dir_name
    else:
        # Check if supabase directory exists and try to extract from docker-compose
        supabase_dir = directory / "supabase"
        if supabase_dir.exists():
            compose_file = supabase_dir / "docker-compose.yml"
            if compose_file.exists():
                try:
                    content = compose_file.read_text()
                    # Look for 'name:' in docker-compose.yml
                    import re
                    match = re.search(r'^name:\s*(.+)$', content, re.MULTILINE)
                    if match:
                        project_name = match.group(1).strip()
                    else:
                        console.print("[yellow]⚠[/yellow] Could not determine project name from docker-compose.yml")
                        project_name = None
                except Exception as e:
                    console.print(f"[yellow]⚠[/yellow] Error reading docker-compose.yml: {e}")
                    project_name = None
            else:
                console.print(f"[yellow]⚠[/yellow] No docker-compose.yml found in {supabase_dir}")
                project_name = None
        else:
            console.print(f"[yellow]⚠[/yellow] No supabase directory found in {directory}")
            project_name = None

    console.print(f"[cyan]Directory:[/cyan] {directory}")
    if project_name:
        console.print(f"[cyan]Project name:[/cyan] {project_name}\n")

        # Cleanup Docker resources
        cleanup_docker_resources(project_name)
    else:
        console.print("[yellow]⚠[/yellow] Skipping Docker cleanup (project name not found)\n")

    # Remove directory
    if yes or click.confirm(f"\nRemove directory {directory}?", default=False):
        try:
            shutil.rmtree(directory)
            console.print(f"[green]✓[/green] Removed directory: {directory}")
        except Exception as e:
            console.print(f"[red]✗[/red] Could not remove directory: {e}")
            sys.exit(1)
    else:
        console.print("[yellow]⚠[/yellow] Directory removal cancelled")


if __name__ == "__main__":
    cli()
