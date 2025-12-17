#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _relative(path: Path) -> str:
    return str(path.relative_to(PROJECT_ROOT))


def main() -> None:
    errors: list[str] = []

    required_paths = [
        "backend/src/app.py",
        "backend/src/config.py",
        "backend/src/observability.py",
        "backend/src/utils/responses.py",
        "cdk/src/invoice_stack.py",
        "docs/scaffolding.md",
        "scripts/scaffold_entity.py",
    ]
    for rel in required_paths:
        path = PROJECT_ROOT / rel
        if not path.exists():
            errors.append(f"Missing required file: {rel}")

    expected_lambdas = {
        "auth_lambda.py",
        "company_lambda.py",
        "user_lambda.py",
        "health_lambda.py",
    }
    lambda_dir = PROJECT_ROOT / "backend" / "src"
    lambda_files = {path.name: path for path in lambda_dir.glob("*_lambda.py")}
    missing = sorted(expected_lambdas - lambda_files.keys())
    if missing:
        errors.append(f"Missing Lambda entrypoints: {', '.join(missing)}")

    for name in expected_lambdas & lambda_files.keys():
        file_path = lambda_files[name]
        content = file_path.read_text(encoding="utf-8")
        if "create_app(" not in content:
            errors.append(
                f"{_relative(file_path)} must call create_app() to register routes"
            )
        if "app.resolve" not in content:
            errors.append(
                f"{_relative(file_path)} must resolve requests via app.resolve(...)"
            )

    scaffolding_doc = (PROJECT_ROOT / "docs" / "scaffolding.md").read_text(
        encoding="utf-8"
    )
    if "scaffold_entity.py" not in scaffolding_doc:
        errors.append(
            "docs/scaffolding.md must mention scaffold_entity.py to guide onboarding"
        )

    if errors:
        print("❌ Structural validation failed:")
        for error in errors:
            print(f" - {error}")
        sys.exit(1)
    print("✅ Repository structure validated successfully.")


if __name__ == "__main__":
    main()
