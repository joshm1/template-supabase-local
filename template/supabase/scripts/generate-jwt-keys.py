#!/usr/bin/env python3
# /// script
# requires-python = ">=3.8"
# dependencies = [
#     "pyjwt>=2.0.0",
# ]
# ///
"""
Generate Supabase JWT keys (ANON_KEY and SERVICE_ROLE_KEY) from JWT_SECRET.

This script reads the JWT_SECRET from .env and generates the required JWT tokens.
It then updates the .env file with the generated keys.
"""

import sys
import os
import re
import time
from pathlib import Path

try:
    import jwt
except ImportError:
    print("Error: PyJWT library not found. Installing...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pyjwt"])
    import jwt


def read_jwt_secret(env_file: Path) -> str:
    """Read JWT_SECRET from .env file."""
    if not env_file.exists():
        raise FileNotFoundError(f".env file not found at {env_file}")

    with open(env_file, 'r') as f:
        for line in f:
            if line.startswith('JWT_SECRET='):
                secret = line.split('=', 1)[1].strip()
                if not secret:
                    raise ValueError("JWT_SECRET is empty in .env")
                return secret

    raise ValueError("JWT_SECRET not found in .env")


def generate_jwt_token(role: str, jwt_secret: str) -> str:
    """Generate a JWT token for the given role."""
    # Use current time for iat and 2 years from now for exp
    # JWT timestamps are in seconds (not milliseconds)
    iat = int(time.time())
    exp = iat + (2 * 365 * 24 * 60 * 60)  # 2 years in seconds

    payload = {
        "role": role,
        "iss": "supabase",
        "iat": iat,
        "exp": exp
    }

    return jwt.encode(payload, jwt_secret, algorithm="HS256")


def update_env_file(env_file: Path, anon_key: str, service_key: str):
    """Update .env file with generated JWT keys."""
    with open(env_file, 'r') as f:
        content = f.read()

    # Replace ANON_KEY
    content = re.sub(
        r'ANON_KEY=.*',
        f'ANON_KEY={anon_key}',
        content
    )

    # Replace SERVICE_ROLE_KEY
    content = re.sub(
        r'SERVICE_ROLE_KEY=.*',
        f'SERVICE_ROLE_KEY={service_key}',
        content
    )

    with open(env_file, 'w') as f:
        f.write(content)


def main():
    """Main function to generate and update JWT keys."""
    # Determine the .env file path (script is in supabase/scripts/)
    script_dir = Path(__file__).parent
    env_file = script_dir.parent / '.env'

    try:
        # Read JWT_SECRET
        jwt_secret = read_jwt_secret(env_file)

        # Generate keys
        anon_key = generate_jwt_token("anon", jwt_secret)
        service_key = generate_jwt_token("service_role", jwt_secret)

        # Update .env file
        update_env_file(env_file, anon_key, service_key)

        print("✓ JWT keys generated successfully!")
        print(f"  ANON_KEY: {anon_key[:50]}...")
        print(f"  SERVICE_ROLE_KEY: {service_key[:50]}...")

        return 0

    except Exception as e:
        print(f"Error generating JWT keys: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
