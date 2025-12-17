#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from copy import deepcopy
from importlib import import_module
from pathlib import Path
from typing import Any, Dict

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_SRC = PROJECT_ROOT / "backend" / "src"
DOCS_SPEC = PROJECT_ROOT / "docs" / "openapi.json"
API_SPEC_DIR = BACKEND_SRC / "api_spec"

sys.path.insert(0, str(BACKEND_SRC))

auth_models = import_module("models.auth")
common_models = import_module("models.common")
company_models = import_module("models.company")
user_models = import_module("models.user")

LoginRequest = auth_models.LoginRequest
LogoutRequest = auth_models.LogoutRequest
CompanyStatus = common_models.CompanyStatus
UserStatus = common_models.UserStatus
CompanyCreate = company_models.CompanyCreate
CompanyResponse = company_models.CompanyResponse
CompanyUpdate = company_models.CompanyUpdate
UserCreate = user_models.UserCreate
UserResponse = user_models.UserResponse
UserUpdate = user_models.UserUpdate


def register_model(model, components: Dict[str, Any]) -> Dict[str, str]:
    schema = model.model_json_schema(
        by_alias=True, ref_template="#/components/schemas/{model}"
    )
    definitions = schema.pop("$defs", {})
    for name, definition in definitions.items():
        components.setdefault(name, definition)
    name = model.__name__
    components[name] = schema
    return {"$ref": f"#/components/schemas/{name}"}


def envelope_schema(data_schema: Dict[str, Any], status: str = "ok") -> Dict[str, Any]:
    return {
        "type": "object",
        "required": ["status", "data", "timestamp", "requestid"],
        "properties": {
            "status": {"type": "string", "enum": [status]},
            "data": data_schema,
            "timestamp": {"type": "string", "format": "date-time"},
            "requestid": {"type": "string"},
        },
    }


def error_schema() -> Dict[str, Any]:
    return envelope_schema(
        {
            "type": "object",
            "required": ["message"],
            "properties": {
                "message": {"type": "string"},
                "details": {"type": "object"},
            },
            "additionalProperties": False,
        },
        status="error",
    )


IDEMPOTENCY_HEADER = {
    "name": "x-idempotency-key",
    "in": "header",
    "description": "Required for POST/PUT/DELETE requests to ensure idempotency",
    "required": True,
    "schema": {"type": "string", "minLength": 8},
}


def standard_responses(
    data_schema: Dict[str, Any], description: str, status_code: int = 200
) -> Dict[str, Any]:
    return {
        str(status_code): {
            "description": description,
            "content": {
                "application/json": {
                    "schema": envelope_schema(data_schema),
                }
            },
        },
        "default": {
            "description": "Error response",
            "content": {"application/json": {"schema": error_schema()}},
        },
    }


def write_spec(spec: Dict[str, Any]) -> None:
    API_SPEC_DIR.mkdir(parents=True, exist_ok=True)
    spec_path = API_SPEC_DIR / "openapi.json"
    spec_json = json.dumps(spec, indent=2)
    spec_path.write_text(spec_json + "\n", encoding="utf-8")
    DOCS_SPEC.write_text(spec_json + "\n", encoding="utf-8")
    print(f"OpenAPI spec written to {spec_path} and {DOCS_SPEC}")


def build_spec() -> Dict[str, Any]:
    components: Dict[str, Any] = {}

    company_create_ref = register_model(CompanyCreate, components)
    company_update_ref = register_model(CompanyUpdate, components)
    company_response_ref = register_model(CompanyResponse, components)
    user_create_ref = register_model(UserCreate, components)
    user_update_ref = register_model(UserUpdate, components)
    user_response_ref = register_model(UserResponse, components)
    login_request_ref = register_model(LoginRequest, components)
    logout_request_ref = register_model(LogoutRequest, components)

    list_companies_schema = {"type": "array", "items": company_response_ref}
    list_users_schema = {"type": "array", "items": user_response_ref}

    def status_query_param(enum):
        return {
            "name": "status",
            "in": "query",
            "schema": {"type": "string", "enum": [item.value for item in enum]},
            "required": False,
            "description": "Filter by status",
        }

    def idempotency_header_param():
        return deepcopy(IDEMPOTENCY_HEADER)

    spec: Dict[str, Any] = {
        "openapi": "3.0.3",
        "info": {
            "title": "InvoiceCodex API",
            "version": "1.0.0",
            "description": "Serverless CRUD API for companies and users.",
        },
        "paths": {
            "/health": {
                "get": {
                    "summary": "Health check",
                    "responses": standard_responses(
                        {
                            "type": "object",
                            "properties": {"status": {"type": "string"}},
                        },
                        "Service is healthy",
                    ),
                }
            },
            "/auth/login": {
                "post": {
                    "summary": "Login via Cognito",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": login_request_ref,
                            }
                        },
                    },
                    "responses": standard_responses(
                        {
                            "type": "object",
                            "properties": {
                                "tokens": {
                                    "type": "object",
                                    "description": "Cognito authentication result",
                                }
                            },
                        },
                        "Authentication tokens",
                    ),
                }
            },
            "/auth/logout": {
                "post": {
                    "summary": "Logout user",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": logout_request_ref,
                            }
                        },
                    },
                    "responses": standard_responses(
                        {
                            "type": "object",
                            "properties": {"message": {"type": "string"}},
                        },
                        "Logout confirmation",
                    ),
                }
            },
            "/companies": {
                "get": {
                    "summary": "List companies",
                    "parameters": [status_query_param(CompanyStatus)],
                    "responses": standard_responses(
                        list_companies_schema, "Company list"
                    ),
                },
                "post": {
                    "summary": "Create company",
                    "parameters": [idempotency_header_param()],
                    "requestBody": {
                        "required": True,
                        "content": {"application/json": {"schema": company_create_ref}},
                    },
                    "responses": standard_responses(
                        company_response_ref, "Company created", status_code=201
                    ),
                },
            },
            "/companies/{companyId}": {
                "parameters": [
                    {
                        "name": "companyId",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "string"},
                    }
                ],
                "get": {
                    "summary": "Get company",
                    "responses": standard_responses(
                        company_response_ref, "Company detail"
                    ),
                },
                "put": {
                    "summary": "Update company",
                    "parameters": [idempotency_header_param()],
                    "requestBody": {
                        "required": True,
                        "content": {"application/json": {"schema": company_update_ref}},
                    },
                    "responses": standard_responses(
                        company_response_ref, "Company updated"
                    ),
                },
                "delete": {
                    "summary": "Delete company",
                    "parameters": [idempotency_header_param()],
                    "responses": standard_responses(
                        {
                            "type": "object",
                            "properties": {"message": {"type": "string"}},
                        },
                        "Company deleted",
                    ),
                },
            },
            "/companies/{companyId}/users": {
                "parameters": [
                    {
                        "name": "companyId",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "string"},
                    }
                ],
                "post": {
                    "summary": "Link user to company",
                    "parameters": [idempotency_header_param()],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "required": ["user_id"],
                                    "properties": {"user_id": {"type": "string"}},
                                }
                            }
                        },
                    },
                    "responses": standard_responses(
                        {
                            "type": "object",
                            "properties": {"message": {"type": "string"}},
                        },
                        "Link confirmation",
                        status_code=201,
                    ),
                },
                "get": {
                    "summary": "List users for company",
                    "responses": standard_responses(list_users_schema, "Company users"),
                },
            },
            "/users": {
                "get": {
                    "summary": "List users",
                    "parameters": [status_query_param(UserStatus)],
                    "responses": standard_responses(list_users_schema, "User list"),
                },
                "post": {
                    "summary": "Create user",
                    "parameters": [idempotency_header_param()],
                    "requestBody": {
                        "required": True,
                        "content": {"application/json": {"schema": user_create_ref}},
                    },
                    "responses": standard_responses(
                        user_response_ref, "User created", status_code=201
                    ),
                },
            },
            "/users/{userId}": {
                "parameters": [
                    {
                        "name": "userId",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "string"},
                    }
                ],
                "get": {
                    "summary": "Get user",
                    "responses": standard_responses(user_response_ref, "User detail"),
                },
                "put": {
                    "summary": "Update user",
                    "parameters": [idempotency_header_param()],
                    "requestBody": {
                        "required": True,
                        "content": {"application/json": {"schema": user_update_ref}},
                    },
                    "responses": standard_responses(user_response_ref, "User updated"),
                },
                "delete": {
                    "summary": "Delete user",
                    "parameters": [idempotency_header_param()],
                    "responses": standard_responses(
                        {
                            "type": "object",
                            "properties": {"message": {"type": "string"}},
                        },
                        "User deletion",
                    ),
                },
            },
            "/users/{userId}/companies": {
                "parameters": [
                    {
                        "name": "userId",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "string"},
                    }
                ],
                "get": {
                    "summary": "List companies for user",
                    "responses": standard_responses(
                        list_companies_schema, "User companies"
                    ),
                },
            },
            "/docs/openapi.json": {
                "get": {
                    "summary": "Download OpenAPI spec",
                    "responses": {
                        "200": {
                            "description": "OpenAPI document",
                            "content": {
                                "application/json": {"schema": {"type": "object"}}
                            },
                        }
                    },
                }
            },
        },
        "components": {"schemas": components},
    }
    return spec


if __name__ == "__main__":
    SPEC = build_spec()
    write_spec(SPEC)
