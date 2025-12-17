from __future__ import annotations

from typing import Any, Dict, Optional

import boto3
# from boto3.dynamodb.conditions import Key


class DynamoRepository:
    def __init__(self, table_name: str, dynamodb_resource: Optional[Any] = None):
        if not table_name:
            raise ValueError("table_name is required")
        self._resource = dynamodb_resource or boto3.resource("dynamodb")
        self._table = self._resource.Table(table_name)

    @property
    def table(self):
        return self._table

    def put_item(
        self, item: Dict[str, Any], condition_expression: Optional[Any] = None
    ) -> None:
        params: Dict[str, Any] = {"Item": item}
        if condition_expression is not None:
            params["ConditionExpression"] = condition_expression
        self._table.put_item(**params)

    def get_item(self, key: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        response = self._table.get_item(Key=key)
        return response.get("Item")

    def delete_item(self, key: Dict[str, Any]) -> None:
        self._table.delete_item(Key=key)

    def update_item(
        self,
        key: Dict[str, Any],
        update_expression: str,
        expression_attribute_values: Dict[str, Any],
        expression_attribute_names: Optional[Dict[str, str]] = None,
        return_values: str = "ALL_NEW",
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "Key": key,
            "UpdateExpression": update_expression,
            "ExpressionAttributeValues": expression_attribute_values,
            "ReturnValues": return_values,
        }
        if expression_attribute_names:
            params["ExpressionAttributeNames"] = expression_attribute_names
        response = self._table.update_item(**params)
        return response.get("Attributes", {})

    def query(
        self, key_condition_expression, index_name: Optional[str] = None
    ) -> list[Dict[str, Any]]:
        params: Dict[str, Any] = {"KeyConditionExpression": key_condition_expression}
        if index_name:
            params["IndexName"] = index_name
        response = self._table.query(**params)
        return response.get("Items", [])

    def scan(self, filter_expression=None) -> list[Dict[str, Any]]:
        params: Dict[str, Any] = {}
        if filter_expression is not None:
            params["FilterExpression"] = filter_expression
        response = self._table.scan(**params)
        return response.get("Items", [])
