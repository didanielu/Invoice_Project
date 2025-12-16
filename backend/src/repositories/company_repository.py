from typing import Any, Dict, List, Optional

from boto3.dynamodb.conditions import Attr

from .base import DynamoRepository


class CompanyRepository(DynamoRepository):
    def create(self, item: Dict[str, Any]) -> None:
        self.put_item(item, condition_expression="attribute_not_exists(CompanyId)")

    def get(self, company_id: str) -> Optional[Dict[str, Any]]:
        return self.get_item({"CompanyId": company_id})

    def delete(self, company_id: str) -> None:
        self.delete_item({"CompanyId": company_id})

    def update(self, company_id: str, attrs: Dict[str, Any]) -> Dict[str, Any]:
        expressions = []
        names: Dict[str, str] = {}
        values: Dict[str, Any] = {}
        for idx, (key, value) in enumerate(attrs.items(), start=1):
            placeholder = f":val{idx}"
            name_placeholder = f"#attr{idx}"
            expressions.append(f"{name_placeholder} = {placeholder}")
            names[name_placeholder] = key
            values[placeholder] = value
        update_expression = "SET " + ", ".join(expressions)
        return self.update_item(
            {"CompanyId": company_id},
            update_expression,
            values,
            names,
        )

    def list(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        if status:
            return self.scan(Attr("status").eq(status))
        return self.scan()
